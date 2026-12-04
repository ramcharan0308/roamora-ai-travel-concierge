from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List
import uuid

from backend.data.scenarios import get_scenario
from backend.mcp_client import RoamoraMCPClient
from backend.planner.solver import solve_itinerary
from backend.schemas.trip import TripVariant


async def run_mcp_demo(mode: str = "fixture", out_path: str | None = None) -> Dict[str, Any]:
    os.environ["TRAVEL_DATA_MODE"] = mode
    client = RoamoraMCPClient()
    cid = f"demo-{uuid.uuid4().hex[:8]}"
    trace: List[Dict[str, Any]] = []

    tools = await client.list_travel_tools()
    stays = await client.search_stays("Kerala", travelers=4, limit=10, correlation_id=cid, trace_sink=trace)
    places = await client.search_places("Kerala", limit=10, correlation_id=cid, trace_sink=trace)
    restaurants = await client.search_restaurants("Kerala", limit=10, correlation_id=cid, trace_sink=trace)
    transport = await client.search_transport("Kochi", "Munnar", travelers=4, limit=5, correlation_id=cid, trace_sink=trace)
    weather = await client.get_weather(destination="Kochi", correlation_id=cid, trace_sink=trace)

    req = get_scenario("family_kerala_50k")
    itin, fail = solve_itinerary(req, variant=TripVariant.BALANCED)
    assert fail is None and itin is not None, f"Solver failed: {fail}"

    val_res = await client.validate_itinerary(
        itin.model_dump(mode="json"),
        req.model_dump(mode="json"),
        correlation_id=cid,
        trace_sink=trace,
    )
    budget_res = await client.check_budget(
        itin.model_dump(mode="json"),
        req.model_dump(mode="json"),
        correlation_id=cid,
        trace_sink=trace,
    )

    summary = {
        "mode": mode,
        "mcp_server_url": client.server_url,
        "discovered_tools": tools,
        "retrieved_counts": {
            "stays": len(stays.get("candidates") or []),
            "places": len(places.get("candidates") or []),
            "restaurants": len(restaurants.get("candidates") or []),
            "transport": len(transport.get("candidates") or []),
            "weather_available": weather.get("available"),
        },
        "itinerary_id": itin.itinerary_id,
        "total_estimated_inr": budget_res.get("total_estimated_inr"),
        "remaining_budget_inr": budget_res.get("remaining_budget_inr"),
        "within_budget": budget_res.get("within_budget"),
        "mcp_validation_valid": val_res.get("valid"),
        "trace": trace,
    }
    if out_path:
        Path(out_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Roamora E2E MCP Protocol Demo")
    parser.add_argument("--mode", default="fixture", choices=["fixture", "auto", "live"])
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    res = asyncio.run(run_mcp_demo(mode=args.mode, out_path=args.out))
    print(f"=== Roamora MCP Demo (mode={res['mode']}) ===")
    print(f"MCP URL: {res['mcp_server_url']} | Tools ({len(res['discovered_tools'])}): {res['discovered_tools']}")
    print(f"Retrieved: {res['retrieved_counts']}")
    print(
        f"MCP Validated Budget: Total ₹{res['total_estimated_inr']:,} | "
        f"Remaining ₹{res['remaining_budget_inr']:,} | Valid: {res['mcp_validation_valid']}"
    )
    print("\n--- Sanitized MCP Execution Trace ---")
    for entry in res["trace"]:
        print(
            f"  [{entry['correlation_id']}] {entry['tool_name']:20s} | "
            f"{entry['duration_ms']:4d}ms | {entry['status']} | src={entry['source']} | fallback={entry['fallback_used']}"
        )


if __name__ == "__main__":
    main()
