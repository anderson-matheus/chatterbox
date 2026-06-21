"""Thin data-access layer over the ``messages`` and ``sessions`` collections.

Shared by both the REST routes and the WebSocket route so message persistence,
history reads and session bookkeeping live in exactly one place.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from pymongo.asynchronous.collection import AsyncCollection

from config import settings

_TITLE_MAX_LEN = 60


async def save_message(
    coll: AsyncCollection,
    session_id: str,
    role: str,
    content: str,
    *,
    flagged: bool = False,
) -> dict[str, Any]:
    """Insert a message and return the stored document (with its new _id).

    ``flagged`` marks a user turn the injection tripwire suspects; it's persisted so
    the turn can be sanitized when replayed as history (stored-injection mitigation).
    """
    doc: dict[str, Any] = {
        "session_id": session_id,
        "role": role,
        "content": content,
        "flagged": flagged,
        # Timestamp is generated server-side; never trust a client-supplied one.
        "timestamp": datetime.now(timezone.utc),
    }
    result = await coll.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_history(coll: AsyncCollection, session_id: str) -> list[dict[str, Any]]:
    """Return this session's messages ordered oldest-first, capped at the limit."""
    cursor = coll.find({"session_id": session_id}).sort("timestamp", 1)
    return await cursor.to_list(length=settings.history_limit)


# --------------------------------------------------------------------------- #
# Sessions: structured metadata over the flat ``messages`` collection.
# --------------------------------------------------------------------------- #
async def create_session(
    coll: AsyncCollection, session_id: str | None = None, title: str | None = None
) -> dict[str, Any]:
    """Insert a new (empty) session document and return it."""
    now = datetime.now(timezone.utc)
    doc: dict[str, Any] = {
        "_id": session_id or str(uuid.uuid4()),
        "title": title,
        "created_at": now,
        "updated_at": now,
        "message_count": 0,
    }
    await coll.insert_one(doc)
    return doc


async def list_sessions(coll: AsyncCollection) -> list[dict[str, Any]]:
    """Return all sessions, most-recently-active first, capped at the limit."""
    cursor = coll.find({}).sort("updated_at", -1)
    return await cursor.to_list(length=settings.history_limit)


async def touch_session(
    coll: AsyncCollection, session_id: str, *, user_content: str | None = None
) -> None:
    """Record activity on a session: bump ``updated_at``/``message_count`` (upsert),
    and set ``title`` from the first user message if it has none yet."""
    now = datetime.now(timezone.utc)
    await coll.update_one(
        {"_id": session_id},
        {
            "$set": {"updated_at": now},
            "$setOnInsert": {"created_at": now, "title": None},
            "$inc": {"message_count": 1},
        },
        upsert=True,
    )
    if user_content:
        title = user_content.strip()[:_TITLE_MAX_LEN]
        # Only the first user message wins — later turns never overwrite the title.
        await coll.update_one(
            {"_id": session_id, "title": {"$in": [None, ""]}},
            {"$set": {"title": title}},
        )


async def delete_session(
    sessions_coll: AsyncCollection, messages_coll: AsyncCollection, session_id: str
) -> int:
    """Delete a session and all of its messages. Returns the messages removed."""
    await sessions_coll.delete_one({"_id": session_id})
    result = await messages_coll.delete_many({"session_id": session_id})
    return getattr(result, "deleted_count", 0)
