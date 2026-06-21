"""WebSocket streaming tests using Starlette's TestClient."""

from fastapi.testclient import TestClient

from conftest import DEFAULT_STREAM_TOKENS, install_fakes


def test_ws_streams_chunks_then_done(monkeypatch):
    install_fakes(monkeypatch)
    from main import app

    with TestClient(app) as client, client.websocket_connect("/ws/chat?session_id=ws1") as ws:
        ws.send_json({"content": "a terra é redonda?"})

        frames = []
        for _ in range(50):
            frame = ws.receive_json()
            frames.append(frame)
            if frame["type"] == "done":
                break

    types = [f["type"] for f in frames]
    chunks = [f["delta"] for f in frames if f["type"] == "chunk"]

    assert types[-1] == "done"
    assert types.count("chunk") == len(DEFAULT_STREAM_TOKENS)
    # reassembled stream equals the saved message content
    assert "".join(chunks) == frames[-1]["message"]["content"]
    assert frames[-1]["message"]["role"] == "ai"


def test_ws_persists_user_and_ai_turns(monkeypatch):
    fake_db = install_fakes(monkeypatch)
    from main import app

    with TestClient(app) as client, client.websocket_connect("/ws/chat?session_id=ws2") as ws:
        ws.send_json({"content": "oi"})
        while ws.receive_json()["type"] != "done":
            pass

    stored = fake_db["messages"].docs
    roles = [d["role"] for d in stored if d["session_id"] == "ws2"]
    assert roles == ["user", "ai"]


def test_ws_ignores_blank_messages(monkeypatch):
    install_fakes(monkeypatch)
    from main import app

    with TestClient(app) as client, client.websocket_connect("/ws/chat?session_id=ws3") as ws:
        ws.send_json({"content": "   "})  # ignored, no response
        ws.send_json({"content": "vale"})
        saw_done = any(ws.receive_json()["type"] == "done" for _ in range(50))

    assert saw_done
