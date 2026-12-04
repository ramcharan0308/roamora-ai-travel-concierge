import socket
import threading
import time
import pytest
import uvicorn

from backend.conversational_graph import parse_indian_budget_inr, process_travel_message
from backend.mcp_server.server import http_app
from backend.schemas.conversation import ConversationTurnInput, IntentType
from backend.schemas.trip import TripVariant


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def conv_mcp_url():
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


@pytest.mark.parametrize(
    "text,expected",
    [
        ("under ₹50,000", 50000),
        ("budget 50k", 50000),
        ("50 thousand", 50000),
        ("0.5 lakh", 50000),
        ("1 lakh", 100000),
    ],
)
def test_indian_currency_parsing(text, expected):
    assert parse_indian_budget_inr(text) == expected


@pytest.mark.asyncio
async def test_clarification_and_mcp_grounded_planning_and_isolation(conv_mcp_url):
    # Turn 1: Missing family size & budget scope -> Clarification
    r1 = await process_travel_message(
        ConversationTurnInput(
            message="Plan a 5-day family trip to Kerala under ₹50,000.",
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url=conv_mcp_url,
        )
    )
    assert r1.clarification is not None
    assert r1.validated_itinerary is None
    assert "party_size" in r1.updated_memory.open_questions

    # Turn 2: Provide details -> MCP retrieval + validated itinerary
    r2 = await process_travel_message(
        ConversationTurnInput(
            message="Two adults and two children aged 8 and 11. Start and finish in Kochi. The budget covers expenses within Kerala.",
            memory=r1.updated_memory,
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url=conv_mcp_url,
        )
    )
    assert r2.clarification is None
    assert r2.validated_itinerary is not None
    assert r2.validated_itinerary.within_budget is True
    assert r2.validated_itinerary.total_estimated_inr <= 50000
    assert r2.metadata.mcp_tool_calls >= 10
    assert any(t["tool_name"] == "search_stays" for t in r2.mcp_trace)

    # Independent second session stays isolated
    other = await process_travel_message(
        ConversationTurnInput(
            message="Plan a 3-day solo trip to Kochi under 18k within Kerala.",
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url=conv_mcp_url,
        )
    )
    assert other.validated_itinerary is not None
    assert other.validated_itinerary.trip_request.adults == 1
    assert r2.updated_memory.trip_request.children == 2


@pytest.mark.asyncio
async def test_mcp_unavailable_degrades_with_explicit_reason():
    r = await process_travel_message(
        ConversationTurnInput(
            message="Plan a 4-day couple trip to Kerala under 45k within Kerala.",
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url="http://127.0.0.1:59998/mcp",
        )
    )
    assert r.validated_itinerary is not None
    assert r.metadata.degraded_reason is not None
    assert "MCP unavailable" in r.metadata.degraded_reason


@pytest.mark.asyncio
async def test_question_does_not_regenerate_and_variant_switch(conv_mcp_url):
    r_plan = await process_travel_message(
        ConversationTurnInput(
            message="Plan a 5-day family trip to Kerala under ₹50,000 with 2 adults and 2 children within Kerala.",
            llm_mode="deterministic",
            travel_data_mode="fixture",
            mcp_server_url=conv_mcp_url,
        )
    )
    assert r_plan.validated_itinerary is not None
    itin_id = r_plan.validated_itinerary.itinerary_id

    # Question uses existing itinerary without MCP calls
    r_q = await process_travel_message(
        ConversationTurnInput(
            message="How much are we spending on transport?",
            memory=r_plan.updated_memory,
            current_itinerary=r_plan.validated_itinerary,
            llm_mode="deterministic",
            mcp_server_url=conv_mcp_url,
        )
    )
    assert r_q.intent == IntentType.ASK_ITINERARY_QUESTION
    assert r_q.metadata.mcp_tool_calls == 0
    assert r_q.validated_itinerary.itinerary_id == itin_id
    assert f"₹{r_plan.validated_itinerary.category_totals.transport_inr:,}" in r_q.assistant_response
