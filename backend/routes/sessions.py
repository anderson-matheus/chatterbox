"""REST routes: create, list and delete chat sessions.

A session is the structured record of one conversation. Messages stay in the flat
``messages`` collection keyed by ``session_id``; this router manages the metadata
(title, timestamps, message count) and the session lifecycle.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pymongo.asynchronous.collection import AsyncCollection

import db
import repository
from models import CreateSessionRequest, SessionListResponse, SessionOut

router = APIRouter(prefix="/sessions", tags=["sessions"])

SessionsColl = Annotated[AsyncCollection, Depends(db.get_sessions)]
MessagesColl = Annotated[AsyncCollection, Depends(db.get_messages)]


@router.post("", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    coll: SessionsColl,
    request: CreateSessionRequest | None = None,
) -> SessionOut:
    doc = await repository.create_session(coll, title=(request.title if request else None))
    return SessionOut.from_doc(doc)


@router.get("", response_model=SessionListResponse)
async def list_sessions(
    coll: SessionsColl,
) -> SessionListResponse:
    docs = await repository.list_sessions(coll)
    return SessionListResponse(sessions=[SessionOut.from_doc(d) for d in docs])


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    sessions: SessionsColl,
    messages: MessagesColl,
) -> Response:
    await repository.delete_session(sessions, messages, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
