import db


async def test_create_session_returns_empty_session(client):
    resp = await client.post("/sessions")
    assert resp.status_code == 201
    body = resp.json()
    assert isinstance(body["id"], str) and body["id"]
    assert body["title"] is None
    assert body["message_count"] == 0
    assert body["created_at"] and body["updated_at"]


async def test_list_sessions_newest_first(client):
    first = (await client.post("/sessions")).json()["id"]
    second = (await client.post("/sessions")).json()["id"]

    # Activity on `first` makes it the most-recently-updated session.
    await client.post("/chat/message", json={"session_id": first, "content": "oi"})

    resp = await client.get("/sessions")
    assert resp.status_code == 200
    ids = [s["id"] for s in resp.json()["sessions"]]
    assert ids[0] == first
    assert second in ids


async def test_message_sets_title_and_counts(client):
    sid = (await client.post("/sessions")).json()["id"]

    await client.post("/chat/message", json={"session_id": sid, "content": "A Terra é redonda?"})
    await client.post("/chat/message", json={"session_id": sid, "content": "tem certeza?"})

    session = next(s for s in (await client.get("/sessions")).json()["sessions"] if s["id"] == sid)
    # Title comes from the FIRST user message and is not overwritten by later turns.
    assert session["title"] == "A Terra é redonda?"
    # 2 user + 2 ai messages.
    assert session["message_count"] == 4


async def test_session_is_autocreated_on_message(client):
    # A message to an id that was never POSTed still produces a structured session.
    await client.post("/chat/message", json={"session_id": "adhoc", "content": "oi"})
    ids = [s["id"] for s in (await client.get("/sessions")).json()["sessions"]]
    assert "adhoc" in ids


async def test_delete_session_removes_session_and_messages(client):
    sid = (await client.post("/sessions")).json()["id"]
    await client.post("/chat/message", json={"session_id": sid, "content": "oi"})

    resp = await client.delete(f"/sessions/{sid}")
    assert resp.status_code == 204

    # Gone from the listing and its messages are purged.
    ids = [s["id"] for s in (await client.get("/sessions")).json()["sessions"]]
    assert sid not in ids
    assert (await client.get("/chat/history", params={"session_id": sid})).json()["messages"] == []
    assert client.fake_db[db.MESSAGES].docs == []
