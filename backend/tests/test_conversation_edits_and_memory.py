import socket
import threading
import time
import pytest
import uvicorn

from backend.conversation_demo import run_conversation_demo
from backend.conversational_graph import process_travel_message
from backend.mcp_server.server import http_app
from backend.schemas.conversation import ConversationTurnInput


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def edit_mcp_url():
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(http_app, host="127.0.0.1", port=port, log_level="warning"))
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
    yield f"http://127.0.0.1:{port}/mcp"
    server.should_exit = True
    thread.join(timeout=3.0)


@pytest.mark.asyncio
async def test_six_turn_kerala_edits_and_rejected_candidate_retention(edit_mcp_url, monkeypatch):
    monkeypatch.setenv("MCP_SERVER_URL", edit_mcp_url)
    res = await run_conversation_demo(llm_mode="deterministic", data_mode="fixture")
    turns = res["turns"]
    assert len(turns) == 6

    # Turn 1: Clarification
    assert turns[0]["clarification"] is not None
    # Turn 2: Validated 5-day Kerala itinerary <= 50,000
    assert turns[1]["total_estimated_inr"] <= 50000
    v1_cost = turns[1]["total_estimated_inr"]
    # Turn 3: Cheaper hotel -> version increments & cost <= v1_cost
    assert turns[2]["itinerary_version"] == 2
    assert turns[2]["total_estimated_inr"] <= v1_cost
    assert turns[2]["edit_summary"] is not None
    # Turn 4: Relax day 3 -> version increments
    assert turns[3]["itinerary_version"] == 3
    # Turn 5: Transport question -> does not regenerate
    assert turns[4]["metadata"]["mcp_tool_calls"] == 0
    assert "₹" in turns[4]["assistant_response"]
    # Turn 6: Reject houseboat -> stored in rejected_candidates
    assert any("houseboat" in r.lower() for r in turns[5]["rejected_candidates"])


@pytest.mark.asyncio
async def test_dietary_and_budget_increase_edits(edit_mcp_url):
    r1 = await process_travel_message(
        ConversationTurnInput(
            message="Plan a 4-day couple trip to Kerala under ₹35,000 within Kerala.",
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url=edit_mcp_url,
        )
    )
    assert r1.validated_itinerary is not None

    r2 = await process_travel_message(
        ConversationTurnInput(
            message="Increase my budget to ₹60,000 and we are vegetarian.",
            memory=r1.updated_memory,
            current_itinerary=r1.validated_itinerary,
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url=edit_mcp_url,
        )
    )
    assert r2.validated_itinerary is not None
    assert r2.validated_itinerary.max_budget_inr == 60000
    assert "vegetarian" in r2.updated_trip_request.dietary_restrictions
