from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List
import uuid

import httpx

from backend.db.models import ChatMessage
from backend.schemas.memory import TripMemory
from backend.schemas.trip import TripRequest
from backend.services.context_manager import prepare_context_and_summarize


async def _send_sse_turn(
    client: httpx.AsyncClient,
    base_url: str,
    session_id: str,
    content: str,
    llm_mode: str = "deterministic",
    travel_data_mode: str = "fixture",
) -> List[Dict[str, Any]]:
    req_id = f"demo-{uuid.uuid4().hex[:12]}"
    events: List[Dict[str, Any]] = []
    async with client.stream(
        "POST",
        f"{base_url}/api/chat/sessions/{session_id}/messages",
        json={"content": content, "client_request_id": req_id, "llm_mode": llm_mode, "travel_data_mode": travel_data_mode},
        headers={"Accept": "text/event-stream"},
        timeout=60.0,
    ) as resp:
        resp.raise_for_status()
        event_type = "message"
        data_lines: List[str] = []
        async for line in resp.aiter_lines():
            if line == "":
                if data_lines:
                    events.append({"event": event_type, "data": json.loads("\n".join(data_lines))})
                event_type = "message"
                data_lines = []
            elif line.startswith("event:"):
                event_type = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
    return events


async def run_persistence_demo(base_url: str = "http://127.0.0.1:3000", llm_mode: str = "deterministic") -> Dict[str, Any]:
    async with httpx.AsyncClient() as client_a, httpx.AsyncClient() as client_b:
        # 1. Create Session A
        r_a = await client_a.post(f"{base_url}/api/chat/sessions", json={})
        r_a.raise_for_status()
        sess_a = r_a.json()["session_id"]

        turns_a = [
            "Plan a 5-day family trip to Kerala under ₹50,000.",
            "Two adults and two children aged 8 and 11. Start and finish in Kochi. The budget covers expenses within Kerala.",
            "Find a cheaper hotel.",
            "Make day 3 more relaxed.",
            "Do not include the houseboat.",
        ]
        sse_summary_a: List[Dict[str, Any]] = []
        for t in turns_a:
            evs = await _send_sse_turn(client_a, base_url, sess_a, t, llm_mode=llm_mode)
            sse_summary_a.append({"user": t, "events": [e["event"] for e in evs]})

        detail_a = (await client_a.get(f"{base_url}/api/chat/sessions/{sess_a}")).json()

        # 2. Independent Session B (different owner cookie)
        r_b = await client_b.post(f"{base_url}/api/chat/sessions", json={"title": "Solo Kochi"})
        r_b.raise_for_status()
        sess_b = r_b.json()["session_id"]
        await _send_sse_turn(client_b, base_url, sess_b, "Plan a 3-day solo trip to Kochi under 18k within Kerala.", llm_mode="deterministic")

        # Verify Session B cannot access Session A
        iso_status = (await client_b.get(f"{base_url}/api/chat/sessions/{sess_a}")).status_code

    # 3. Long-conversation summarization demo
    mem = TripMemory(
        trip_request=TripRequest(
            destination="Kerala",
            duration_days=5,
            adults=2,
            children=2,
            budget_inr=50000,
            dietary_restrictions=["vegetarian"],
            mobility_requirements=["low_walking"],
        ),
        rejected_candidates=["houseboat"],
    )
    fake_msgs = [
        ChatMessage(
            id=f"m-{i}",
            session_id="demo-sum",
            role="user" if i % 2 == 0 else "assistant",
            content=f"Turn {i}: discussing Kerala family trip details, vegetarian meals, low walking, and ₹50,000 budget. " * 4,
            sequence_no=i + 1,
            token_estimate=120,
            is_summarized=False,
        )
        for i in range(12)
    ]
    ctx = await prepare_context_and_summarize(
        fake_msgs, mem, None, "Please adjust Day 2.", llm_mode="deterministic", soft_limit_override=500, recent_count_override=4
    )

    return {
        "session_a_id": sess_a,
        "session_a_title": detail_a["title"],
        "session_a_versions": detail_a["itinerary_versions"],
        "session_a_rejected": detail_a["memory"]["rejected_candidates"],
        "sse_turns": sse_summary_a,
        "session_b_id": sess_b,
        "cross_owner_status": iso_status,
        "summarization": {
            "tokens_before": ctx.estimated_tokens_before,
            "tokens_after": ctx.estimated_tokens_after,
            "summarized_count": len(ctx.summarized_message_ids),
            "recent_retained": len(ctx.recent_messages),
            "summary_version": ctx.updated_memory.version,
            "preserved_budget_inr": ctx.updated_memory.trip_request.budget_inr if ctx.updated_memory.trip_request else None,
            "preserved_rejected": ctx.updated_memory.rejected_candidates,
            "did_summarize": ctx.did_summarize,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3000")
    parser.add_argument("--llm-mode", default="deterministic")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    res = asyncio.run(run_persistence_demo(args.base_url, args.llm_mode))
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
