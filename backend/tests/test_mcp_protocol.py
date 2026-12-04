import asyncio
import socket
import threading
import time
import pytest
import uvicorn

from backend.data.scenarios import get_scenario
from backend.graph import cost_node, geocode_node, places_node, route_node, weather_node
from backend.mcp_client import MCPClientError, RoamoraMCPClient
from backend.mcp_server.server import http_app
from backend.planner.solver import solve_itinerary
from backend.schemas.trip import TripVariant


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def live_mcp_url():
    """Start an independent uvicorn Streamable HTTP MCP server for protocol-level tests."""
    port = _free_port()
    config = uvicorn.Config(http_app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server readiness
    import urllib.request
    deadline = time.time() + 10.0
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.1)
    else:
        raise RuntimeError("Independent MCP server failed to start in time")

    yield f"http://127.0.0.1:{port}/mcp"
    server.should_exit = True
    thread.join(timeout=3.0)


@pytest.mark.asyncio
async def test_mcp_streamable_http_discovery_and_tools(live_mcp_url, monkeypatch):
    monkeypatch.setenv("TRAVEL_DATA_MODE", "fixture")
    client = RoamoraMCPClient(server_url=live_mcp_url, timeout_seconds=10.0)

    tools = await client.list_travel_tools()
    for expected in (
        "geocode",
        "search_places",
        "search_stays",
        "search_restaurants",
        "search_transport",
        "get_weather",
        "calculate_route",
        "estimate_cost",
        "check_budget",
        "validate_itinerary",
    ):
        assert expected in tools

    geo = await client.geocode("Kochi")
    assert geo["ok"] is True and geo["lat"] == pytest.approx(9.9658, rel=1e-3)

    stays = await client.search_stays("Munnar", travelers=4, limit=5)
    assert stays["ok"] is True and len(stays["candidates"]) >= 3

    places = await client.search_places("Alleppey", limit=5)
    assert places["ok"] is True and len(places["candidates"]) >= 3

    rests = await client.search_restaurants("Kochi", dietary_restrictions=["vegetarian"], limit=5)
    assert rests["ok"] is True and len(rests["candidates"]) >= 2

    trans = await client.search_transport("Kochi", "Munnar", travelers=4)
    assert trans["ok"] is True and len(trans["candidates"]) >= 2

    weather = await client.get_weather(destination="Kochi")
    assert weather["available"] is False  # fixture mode never fabricates live weather

    route = await client.calculate_route(origin_lat=9.9658, origin_lon=76.2421, dest_lat=10.0889, dest_lon=77.0595)
    assert route["ok"] is True and route["method"] == "estimated_geographic" and route["fallback_used"] is True

    cost = await client.estimate_cost("stay-mun-03", adults=2, children=2, nights=2)
    assert cost["ok"] is True and cost["subtotal_inr"] == 2900 * 2


@pytest.mark.asyncio
async def test_langgraph_nodes_cross_mcp_protocol_boundary(live_mcp_url, monkeypatch):
    monkeypatch.setenv("TRAVEL_DATA_MODE", "fixture")
    monkeypatch.setenv("MCP_SERVER_URL", live_mcp_url)

    state = {"destination": "Kochi", "mcp_trace": []}
    s1 = await geocode_node(state)
    state.update(s1)
    s2 = await weather_node(state)
    state.update(s2)
    s3 = await places_node(state)
    state.update(s3)
    s4 = await route_node(state)
    state.update(s4)
    s5 = await cost_node(state)
    state.update(s5)

    trace_tools = [t["tool_name"] for t in state["mcp_trace"]]
    assert trace_tools == [
        "geocode",
        "get_weather",
        "search_places",
        "search_restaurants",
        "calculate_route",
        "estimate_route_matrix",
    ]
    assert len(state["places"]) >= 3
    assert len(state["restaurants"]) >= 3


@pytest.mark.asyncio
async def test_mcp_budget_integrity_rejects_tampered_and_invented_ids(live_mcp_url, monkeypatch):
    monkeypatch.setenv("TRAVEL_DATA_MODE", "fixture")
    client = RoamoraMCPClient(server_url=live_mcp_url)

    req = get_scenario("family_kerala_50k")
    itin, fail = solve_itinerary(req, variant=TripVariant.BALANCED)
    assert fail is None and itin is not None

    # 1. Valid itinerary passes MCP check_budget & validate_itinerary
    val_ok = await client.validate_itinerary(itin.model_dump(mode="json"), req.model_dump(mode="json"))
    assert val_ok["valid"] is True

    # 2. Tampered unit price in payload is ignored; authoritative catalog price is recalculated
    tampered = itin.model_copy(deep=True)
    for c in tampered.itemized_costs:
        c.unit_price_inr = 1
        c.subtotal_inr = 1
    rechecked = await client.check_budget(tampered.model_dump(mode="json"), req.model_dump(mode="json"))
    assert rechecked["total_estimated_inr"] == itin.total_estimated_inr

    # 3. Invented candidate_id is rejected
    invented = itin.model_copy(deep=True)
    invented.itemized_costs[0].candidate_id = "fake-hallucinated-hotel"
    rejected = await client.check_budget(invented.model_dump(mode="json"), req.model_dump(mode="json"))
    assert rejected["ok"] is False and rejected["within_budget"] is False


@pytest.mark.asyncio
async def test_mcp_failure_modes_and_concurrency(live_mcp_url, monkeypatch):
    monkeypatch.setenv("TRAVEL_DATA_MODE", "fixture")
    client = RoamoraMCPClient(server_url=live_mcp_url)

    # Disallowed / unknown tool rejected by allowlist
    with pytest.raises(MCPClientError):
        await client.call_travel_tool("shell_exec", {"cmd": "ls"})

    # Unknown candidate_id returns structured error
    bad_cost = await client.estimate_cost("nonexistent-id-999")
    assert bad_cost["ok"] is False

    # Unsupported destination in fixture mode returns structured error
    bad_geo = await client.geocode("Atlantis")
    assert bad_geo["ok"] is False

    # Unavailable MCP server raises sanitized MCPClientError
    dead_client = RoamoraMCPClient(server_url="http://127.0.0.1:59999/mcp", timeout_seconds=1.0)
    with pytest.raises(MCPClientError):
        await dead_client.geocode("Kochi")

    # Concurrent independent calls do not leak across requests
    queries = ["Kochi", "Munnar", "Alleppey", "Kochi", "Munnar"]
    results = await asyncio.gather(*(client.geocode(q) for q in queries))
    for q, r in zip(queries, results):
        assert r["ok"] is True
        assert q.lower() in r["normalized_location"].lower()
