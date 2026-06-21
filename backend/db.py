"""MongoDB connection lifecycle and access helpers.

The Mongo client is created INSIDE the FastAPI lifespan (see ``main.py``), never
at import time: an async client binds to the running asyncio event loop, so a
module-level client would attach to the wrong loop and raise "event loop is
closed" errors.

``connect`` also retries with backoff because ``depends_on`` in docker-compose
only waits for the mongo container to *start*, not to become query-ready.

Uses PyMongo's native async driver (``AsyncMongoClient``). Motor — the previous
async driver — reached end-of-life on 2026-05-14; PyMongo's built-in async API
is its supported successor and a near drop-in replacement.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import FastAPI, Request
from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection

from config import settings

logger = logging.getLogger("chatterbox.db")

MESSAGES = "messages"
SESSIONS = "sessions"

_CONNECT_ATTEMPTS = 10


async def connect(app: FastAPI) -> None:
    """Open the Mongo client, wait until it is ready, and ensure indexes."""
    client: AsyncMongoClient = AsyncMongoClient(settings.mongo_url, serverSelectionTimeoutMS=5000)

    last_error: Exception | None = None
    for attempt in range(1, _CONNECT_ATTEMPTS + 1):
        try:
            await client.admin.command("ping")
            last_error = None
            break
        except Exception as exc:  # pragma: no cover - exercised only against real mongo
            last_error = exc
            logger.warning("Mongo not ready (attempt %d/%d): %s", attempt, _CONNECT_ATTEMPTS, exc)
            await asyncio.sleep(min(attempt, 5))
    if last_error is not None:
        raise last_error

    db = client[settings.mongo_db]
    app.state.mongo_client = client
    app.state.db = db
    # Compound index keeps ordered per-session history reads fast as data grows.
    await db[MESSAGES].create_index([("session_id", 1), ("timestamp", 1)])
    # Sessions are listed most-recently-active first.
    await db[SESSIONS].create_index([("updated_at", -1)])
    logger.info("Connected to MongoDB at %s (db=%s)", settings.mongo_url, settings.mongo_db)


async def close(app: FastAPI) -> None:
    client = getattr(app.state, "mongo_client", None)
    if client is not None:
        # AsyncMongoClient.close() is a coroutine (unlike Motor's sync close()).
        await client.close()


def get_messages(request: Request) -> AsyncCollection:
    """FastAPI dependency returning the ``messages`` collection (HTTP routes)."""
    return request.app.state.db[MESSAGES]


def get_sessions(request: Request) -> AsyncCollection:
    """FastAPI dependency returning the ``sessions`` collection (HTTP routes)."""
    return request.app.state.db[SESSIONS]
