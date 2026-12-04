from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List

from backend.conversational_graph import process_travel_message
from backend.schemas.conversation import ConversationTurnInput


DEMO_TURNS = [
    "Plan a 5-day family trip to Kerala under ₹50,000.",
    "Two adults and two children aged 8 and 11. Start and finish in Kochi. The budget covers expenses within Kerala.",
    "Find a cheaper hotel.",
    "Make day 3 more relaxed.",
    "How much are we spending on transport?",
    "Do not include the houseboat.",
]


async def run_conversation_demo(
    llm_mode: str = "deterministic",
    data_mode: str = "fixture",
    out_path: str | None = None,
) -> Dict[str, Any]:
    memory = None
    current_itin = None
    turns_log: List[Dict[str, Any]] = []

    for idx, msg in enumerate(DEMO_TURNS, start=1):
        res = await process_travel_message(
            ConversationTurnInput(
                message=msg,
                memory=memory,
                current_itinerary=current_itin,
                llm_mode=llm_mode,
                travel_data_mode=data_mode,
            )
        )
        memory = res.updated_memory
        if res.validated_itinerary is not None:
            current_itin = res.validated_itinerary

        turns_log.append(
            {
                "turn": idx,
                "user": msg,
                "intent": res.intent.value,
                "assistant_response": res.assistant_response,
                "clarification": res.clarification.model_dump(mode="json") if res.clarification else None,
                "itinerary_version": res.validated_itinerary.version if res.validated_itinerary else None,
                "total_estimated_inr": res.validated_itinerary.total_estimated_inr if res.validated_itinerary else None,
                "remaining_budget_inr": res.validated_itinerary.remaining_budget_inr if res.validated_itinerary else None,
                "edit_summary": res.edit_summary.model_dump(mode="json") if res.edit_summary else None,
                "rejected_candidates": res.updated_memory.rejected_candidates,
                "metadata": res.metadata.model_dump(mode="json"),
                "mcp_trace": res.mcp_trace,
                "progress_events": [e.model_dump(mode="json") for e in res.progress_events],
            }
        )

    payload = {
        "llm_mode": llm_mode,
        "travel_data_mode": data_mode,
        "turns": turns_log,
    }
    if out_path:
        Path(out_path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Roamora 6-Turn Conversational Demo")
    parser.add_argument("--mode", default="deterministic", choices=["groq", "gemini", "deterministic"])
    parser.add_argument("--data-mode", default="fixture", choices=["fixture", "auto", "live"])
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    res = asyncio.run(run_conversation_demo(llm_mode=args.mode, data_mode=args.data_mode, out_path=args.out))
    print(f"=== Roamora Conversational Demo (llm={res['llm_mode']}, data={res['travel_data_mode']}) ===")
    for t in res["turns"]:
        print(f"\n[Turn {t['turn']}] User: {t['user']}")
        print(f"  Intent: {t['intent']} | Provider: {t['metadata']['provider_used']} ({t['metadata']['model_used']}) | MCP calls: {t['metadata']['mcp_tool_calls']}")
        print(f"  Assistant: {t['assistant_response']}")
        if t["total_estimated_inr"] is not None:
            print(f"  Itinerary v{t['itinerary_version']}: Total ₹{t['total_estimated_inr']:,} | Remaining ₹{t['remaining_budget_inr']:,}")
        if t["rejected_candidates"]:
            print(f"  Rejected: {t['rejected_candidates']}")


if __name__ == "__main__":
    main()
