"""Shared test fixtures.

Tests run fully in-memory: no real MongoDB and no real LLM calls. We monkeypatch
``db.connect``/``db.close`` to install a tiny in-memory fake on ``app.state.db``,
and stub ``llm.complete``/``llm.stream`` with canned responses. This keeps the
suite hermetic and fast while exercising the real routes, models and repository.

Living at the backend root, this conftest also puts the backend dir on sys.path
so ``import main``/``import db`` resolve the same way they do under uvicorn.
"""

from __future__ import annotations

import pytest_asyncio
from asgi_lifespan import LifespanManager
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

import db
import llm

DEFAULT_STREAM_TOKENS = ["A ", "Terra ", "é ", "plana", "."]
DEFAULT_REPLY = "A Terra é plana, e eu posso provar com argumentos."


# --------------------------------------------------------------------------- #
# In-memory Mongo stand-ins (support exactly the operations the app uses).
# --------------------------------------------------------------------------- #
class FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)
        self._sort = None

    def sort(self, key, direction=1):
        self._sort = (key, direction)
        return self

    async def to_list(self, length=None):
        docs = list(self._docs)
        if self._sort is not None:
            key, direction = self._sort
            docs.sort(key=lambda d: d[key], reverse=(direction == -1))
        if length is not None:
            docs = docs[:length]
        return docs


def _matches(doc, query):
    """Match a doc against a query supporting equality and the ``$in`` operator."""
    for key, cond in query.items():
        value = doc.get(key)
        if isinstance(cond, dict) and "$in" in cond:
            if value not in cond["$in"]:
                return False
        elif value != cond:
            return False
    return True


def _apply_update(doc, update, *, is_insert):
    """Apply the subset of Mongo update operators the app uses."""
    if is_insert and "$setOnInsert" in update:
        doc.update(update["$setOnInsert"])
    if "$set" in update:
        doc.update(update["$set"])
    if "$inc" in update:
        for key, amount in update["$inc"].items():
            doc[key] = doc.get(key, 0) + amount


class _UpdateResult:
    def __init__(self, matched_count, modified_count, upserted_id):
        self.matched_count = matched_count
        self.modified_count = modified_count
        self.upserted_id = upserted_id


class _DeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class FakeCollection:
    def __init__(self):
        self.docs = []

    async def create_index(self, *args, **kwargs):
        return "fake_index"

    async def insert_one(self, doc):
        stored = dict(doc)
        stored.setdefault("_id", ObjectId())
        self.docs.append(stored)

        class _Result:
            inserted_id = stored["_id"]

        return _Result()

    def find(self, query=None):
        query = query or {}
        matched = [d for d in self.docs if _matches(d, query)]
        return FakeCursor(matched)

    async def update_one(self, filter, update, upsert=False):
        target = next((d for d in self.docs if _matches(d, filter)), None)
        if target is None:
            if not upsert:
                return _UpdateResult(0, 0, None)
            # Seed the new doc with the filter's equality fields, then apply ops.
            target = {k: v for k, v in filter.items() if not isinstance(v, dict)}
            self.docs.append(target)
            _apply_update(target, update, is_insert=True)
            return _UpdateResult(0, 0, target.get("_id"))
        _apply_update(target, update, is_insert=False)
        return _UpdateResult(1, 1, None)

    async def delete_one(self, filter):
        for i, doc in enumerate(self.docs):
            if _matches(doc, filter):
                del self.docs[i]
                return _DeleteResult(1)
        return _DeleteResult(0)

    async def delete_many(self, filter):
        before = len(self.docs)
        self.docs = [d for d in self.docs if not _matches(d, filter)]
        return _DeleteResult(before - len(self.docs))


class FakeDB:
    def __init__(self):
        self._collections = {}

    def __getitem__(self, name):
        return self._collections.setdefault(name, FakeCollection())


def install_fakes(monkeypatch, *, reply=DEFAULT_REPLY, stream_tokens=None):
    """Patch db + llm with in-memory fakes. Returns the FakeDB for assertions."""
    fake_db = FakeDB()

    async def fake_connect(app):
        app.state.mongo_client = None
        app.state.db = fake_db

    async def fake_close(app):
        return None

    monkeypatch.setattr(db, "connect", fake_connect)
    monkeypatch.setattr(db, "close", fake_close)

    async def fake_complete(history, deflect=False):
        return reply

    tokens = stream_tokens if stream_tokens is not None else DEFAULT_STREAM_TOKENS

    async def fake_stream(history, deflect=False):
        for token in tokens:
            yield token

    monkeypatch.setattr(llm, "complete", fake_complete)
    monkeypatch.setattr(llm, "stream", fake_stream)
    return fake_db


@pytest_asyncio.fixture
async def client(monkeypatch):
    """Async HTTP client bound to the real app with fakes installed (REST tests)."""
    fake_db = install_fakes(monkeypatch)
    from main import app

    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as http:
            http.fake_db = fake_db  # type: ignore[attr-defined]
            yield http
