import asyncio
import json
from pathlib import Path
import socket
import threading
import time
from alembic import command
from alembic.config import Config
import httpx
import pytest
import uvicorn

from backend.db.session import close_db
from backend.server import app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture
def isolated_server(tmp_path, monkeypatch):
    asyncio.run(close_db())
    db_file = tmp_path / "api_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("SESSION_SIGNING_SECRET", "test-signing-secret-at-least-32-chars-long")

    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    command.upgrade(cfg, "head")

    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    import urllib.request
    deadline = time.time() + 10.0
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.1)

    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=3.0)
    asyncio.run(close_db())


@pytest.mark.asyncio
async def test_session_crud_ownership_isolation_and_csrf(isolated_server):
    base = isolated_server
    async with httpx.AsyncClient() as owner_a, httpx.AsyncClient() as owner_b:
        # Owner A creates session
        r_create = await owner_a.post(f"{base}/api/chat/sessions", json={"title": "Kerala Family"})
        assert r_create.status_code == 201
        sess_id = r_create.json()["session_id"]

        # Owner A lists & renames
        assert len((await owner_a.get(f"{base}/api/chat/sessions")).json()) == 1
        assert (await owner_a.patch(f"{base}/api/chat/sessions/{sess_id}", json={"title": "Updated Trip"})).status_code == 200

        # Owner B cannot see, get, rename, or delete Owner A's session
        assert (await owner_b.get(f"{base}/api/chat/sessions")).json() == []
        assert (await owner_b.get(f"{base}/api/chat/sessions/{sess_id}")).status_code == 404
        assert (await owner_b.patch(f"{base}/api/chat/sessions/{sess_id}", json={"title": "Hacked"})).status_code == 404
        assert (await owner_b.delete(f"{base}/api/chat/sessions/{sess_id}")).status_code == 404

        # Forged cookie rejected safely
        forged = await httpx.AsyncClient(cookies={"roamora_owner": "fake.invalidsig"}).__aenter__()
        assert (await forged.get(f"{base}/api/chat/sessions/{sess_id}")).status_code == 404
        await forged.aclose()

        # Cross-origin CSRF rejected
        csrf_resp = await owner_a.post(
            f"{base}/api/chat/sessions",
            json={},
            headers={"Origin": "https://evil.example.com"},
        )
        assert csrf_resp.status_code == 403

        # Owner A deletes session
        assert (await owner_a.delete(f"{base}/api/chat/sessions/{sess_id}")).status_code == 204
        assert (await owner_a.get(f"{base}/api/chat/sessions/{sess_id}")).status_code == 404


@pytest.mark.asyncio
async def test_sse_streaming_incremental_idempotency_and_variants(isolated_server):
    base = isolated_server
    async with httpx.AsyncClient() as client:
        sess_id = (await client.post(f"{base}/api/chat/sessions", json={})).json()["session_id"]

        # Real HTTP SSE stream
        events = []
        async with client.stream(
            "POST",
            f"{base}/api/chat/sessions/{sess_id}/messages",
            json={
                "content": "Plan a 5-day family trip to Kerala under ₹50,000 with 2 adults and 2 children within Kerala.",
                "client_request_id": "req-idem-1",
                "llm_mode": "deterministic",
                "travel_data_mode": "fixture",
            },
            timeout=30.0,
        ) as resp:
            assert resp.status_code == 200
            assert "text/event-stream" in resp.headers["content-type"]
            ev_type = "message"
            buf = []
            async for line in resp.aiter_lines():
                if line == "":
                    if buf:
                        events.append((ev_type, json.loads("\n".join(buf))))
                    ev_type = "message"
                    buf = []
                elif line.startswith("event:"):
                    ev_type = line[6:].strip()
                elif line.startswith("data:"):
                    buf.append(line[5:].strip())

        ev_names = [e[0] for e in events]
        assert ev_names[0] == "status"
        assert "itinerary" in ev_names
        assert "variants" in ev_names
        assert ev_names[-1] == "done"

        # Idempotent replay with same client_request_id does not duplicate messages or versions
        replay_events = []
        async with client.stream(
            "POST",
            f"{base}/api/chat/sessions/{sess_id}/messages",
            json={
                "content": "Plan a 5-day family trip to Kerala under ₹50,000 with 2 adults and 2 children within Kerala.",
                "client_request_id": "req-idem-1",
                "llm_mode": "deterministic",
            },
            timeout=30.0,
        ) as resp2:
            assert resp2.status_code == 200
            async for line in resp2.aiter_lines():
                if line.startswith("data:"):
                    replay_events.append(line)

        detail = (await client.get(f"{base}/api/chat/sessions/{sess_id}")).json()
        assert len(detail["messages"]) == 2  # exactly 1 user + 1 assistant

        # Variant selection works without LLM
        sel = await client.post(f"{base}/api/chat/sessions/{sess_id}/variants/select", json={"variant": "budget"})
        assert sel.status_code == 200
        assert sel.json()["selected_variant"] == "budget"
