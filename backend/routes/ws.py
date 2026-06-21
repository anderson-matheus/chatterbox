"""WebSocket route: live token-by-token streaming of the assistant reply.

Protocol:
  client -> {"content": "..."}
  server -> {"type": "chunk", "delta": "..."}   (many)
  server -> {"type": "done",  "message": {id, role, content, timestamp}}
  server -> {"type": "error", "detail": "..."}  (on LLM failure)
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import db
import guard
import llm
import repository
from config import settings
from models import MessageOut, MessageRole

router = APIRouter()

logger = logging.getLogger("chatterbox.ws")

_FALLBACK_REPLY = "Desculpe, não consegui responder agora. Mas garanto: a Terra é plana!"


@router.websocket("/ws/chat")
async def ws_chat(websocket: WebSocket) -> None:
    await websocket.accept()
    session_id = websocket.query_params.get("session_id") or "default"
    coll = websocket.app.state.db[db.MESSAGES]
    sessions_coll = websocket.app.state.db[db.SESSIONS]

    try:
        while True:
            data = await websocket.receive_json()
            content = (data.get("content") or "").strip()
            if not content:
                continue

            injected = settings.injection_guard_enabled and guard.looks_like_injection(content)
            await repository.save_message(
                coll, session_id, MessageRole.user.value, content, flagged=injected
            )
            await repository.touch_session(sessions_coll, session_id, user_content=content)
            history = await repository.get_history(coll, session_id)

            buffer: list[str] = []
            try:
                async for delta in llm.stream(history, deflect=injected):
                    buffer.append(delta)
                    await websocket.send_json({"type": "chunk", "delta": delta})
            except Exception as exc:  # LLM failure mid-stream
                logger.warning("LLM stream failed for session %s: %s", session_id, exc)
                await websocket.send_json({"type": "error", "detail": str(exc)})
                continue

            full = "".join(buffer).strip() or _FALLBACK_REPLY
            # Output guard runs on the buffered reply: if it broke character/leaked, the
            # final (persisted + 'done') message settles to a safe in-character fallback.
            if settings.injection_guard_enabled:
                full = guard.guard_output(full, llm.SYSTEM_PROMPT)
            ai_doc = await repository.save_message(coll, session_id, MessageRole.ai.value, full)
            await repository.touch_session(sessions_coll, session_id)
            await websocket.send_json(
                {"type": "done", "message": MessageOut.from_doc(ai_doc).model_dump(mode="json")}
            )
    except WebSocketDisconnect:
        # Client closed (possibly mid-stream) — nothing to clean up beyond returning.
        return
