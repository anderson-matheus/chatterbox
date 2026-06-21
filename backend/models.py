"""Pydantic models defining the API contract.

The Mongo document shape is ``{_id, session_id, role, content, timestamp}``.
``MessageOut`` is the boundary that converts ``_id`` (a bson ObjectId) into a
plain string ``id`` so FastAPI can serialize it — never hand a raw BSON doc to
the response layer.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class MessageRole(str, Enum):
    user = "user"
    ai = "ai"


# A single message is bounded so unbounded text can't inflate LLM token cost or
# blow the context window. 8000 chars comfortably covers normal chat turns.
MAX_CONTENT_LEN = 8000
MAX_SESSION_ID_LEN = 128


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=MAX_SESSION_ID_LEN)
    content: str = Field(min_length=1, max_length=MAX_CONTENT_LEN)

    @field_validator("content")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("content must not be empty")
        return value


class MessageOut(BaseModel):
    id: str
    session_id: str
    role: MessageRole
    content: str
    timestamp: datetime

    @classmethod
    def from_doc(cls, doc: dict[str, Any]) -> MessageOut:
        """Build a response model from a raw Mongo document (ObjectId -> str)."""
        return cls(
            id=str(doc["_id"]),
            session_id=doc["session_id"],
            role=doc["role"],
            content=doc["content"],
            timestamp=doc["timestamp"],
        )


class HistoryResponse(BaseModel):
    messages: list[MessageOut]


class CreateSessionRequest(BaseModel):
    title: str | None = None


class SessionOut(BaseModel):
    id: str
    title: str | None = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    @classmethod
    def from_doc(cls, doc: dict[str, Any]) -> SessionOut:
        """Build a response model from a raw session document (``_id`` -> ``id``)."""
        return cls(
            id=str(doc["_id"]),
            title=doc.get("title"),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            message_count=doc.get("message_count", 0),
        )


class SessionListResponse(BaseModel):
    sessions: list[SessionOut]
