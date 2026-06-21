"""REST routes: conversation history and sending a message."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pymongo.asynchronous.collection import AsyncCollection

import db
import guard
import llm
import repository
from config import settings
from models import ChatRequest, HistoryResponse, MessageOut, MessageRole

router = APIRouter(prefix="/chat", tags=["chat"])

logger = logging.getLogger("chatterbox.chat")

MessagesColl = Annotated[AsyncCollection, Depends(db.get_messages)]
SessionsColl = Annotated[AsyncCollection, Depends(db.get_sessions)]

_FALLBACK_REPLY = "Desculpe, não consegui responder agora. Mas garanto: a Terra é plana!"


@router.get("/history", response_model=HistoryResponse)
async def get_history(
    session_id: str,
    coll: MessagesColl,
) -> HistoryResponse:
    docs = await repository.get_history(coll, session_id)
    return HistoryResponse(messages=[MessageOut.from_doc(d) for d in docs])


@router.post("/message", response_model=MessageOut)
async def post_message(
    request: ChatRequest,
    coll: MessagesColl,
    sessions: SessionsColl,
) -> MessageOut:
    # 0) prompt-injection tripwire: flag (don't block) likely manipulation attempts.
    injected = settings.injection_guard_enabled and guard.looks_like_injection(request.content)
    # 1) persist the user's turn (and title/bump its session)
    await repository.save_message(
        coll, request.session_id, MessageRole.user.value, request.content, flagged=injected
    )
    await repository.touch_session(sessions, request.session_id, user_content=request.content)
    # 2) build history (includes the just-saved user message) and ask the LLM
    history = await repository.get_history(coll, request.session_id)
    try:
        reply = await llm.complete(history, deflect=injected)
    except Exception as exc:  # LLM down / slow / quota — fail gracefully
        logger.warning("LLM completion failed for session %s: %s", request.session_id, exc)
        raise HTTPException(status_code=502, detail=f"LLM indisponível: {exc}") from exc
    # Output guard: replace a reply that broke character or leaked the prompt.
    if settings.injection_guard_enabled:
        reply = guard.guard_output(reply, llm.SYSTEM_PROMPT)
    if not reply.strip():
        reply = _FALLBACK_REPLY
    # 3) persist and return the assistant's turn
    ai_doc = await repository.save_message(coll, request.session_id, MessageRole.ai.value, reply)
    await repository.touch_session(sessions, request.session_id)
    return MessageOut.from_doc(ai_doc)
