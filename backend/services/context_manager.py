from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from backend.db.models import ChatMessage
from backend.llm_factory import ProviderController
from backend.schemas.memory import TripMemory
from backend.schemas.trip import Itinerary


class StructuredSummary(BaseModel):
    summary_notes: str = Field(..., min_length=1, max_length=1500)


class ContextPreparationResult(BaseModel):
    recent_messages: List[Dict[str, str]]
    updated_memory: TripMemory
    summarized_message_ids: List[str] = Field(default_factory=list)
    estimated_tokens_before: int
    estimated_tokens_after: int
    did_summarize: bool = False
    summary_degraded: bool = False


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def _compute_prompt_tokens(
    messages: List[ChatMessage],
    memory: TripMemory,
    current_itinerary: Optional[Itinerary],
    current_user_message: str,
) -> int:
    base_overhead = 1200  # system instructions + schema + reserved output
    mem_tokens = estimate_tokens(memory.model_dump_json())
    itin_tokens = estimate_tokens(current_itinerary.model_dump_json()) if current_itinerary else 0
    msg_tokens = sum(m.token_estimate or estimate_tokens(m.content) for m in messages)
    return base_overhead + mem_tokens + itin_tokens + msg_tokens + estimate_tokens(current_user_message)


async def prepare_context_and_summarize(
    messages: List[ChatMessage],
    memory: TripMemory,
    current_itinerary: Optional[Itinerary],
    current_user_message: str,
    *,
    llm_mode: Optional[str] = None,
    soft_limit_override: Optional[int] = None,
    hard_limit_override: Optional[int] = None,
    recent_count_override: Optional[int] = None,
) -> ContextPreparationResult:
    """
    Manage prompt context budget and perform structured summarization of older messages
    when CONTEXT_SOFT_LIMIT_TOKENS is exceeded, without ever mutating hard constraints.
    """
    soft_limit = soft_limit_override or int(os.getenv("CONTEXT_SOFT_LIMIT_TOKENS", "6000"))
    hard_limit = hard_limit_override or int(os.getenv("CONTEXT_HARD_LIMIT_TOKENS", "12000"))
    recent_k = recent_count_override or int(os.getenv("CONTEXT_RECENT_MESSAGES", "8"))

    unsummarized = [m for m in messages if not m.is_summarized]
    tokens_before = _compute_prompt_tokens(unsummarized, memory, current_itinerary, current_user_message)

    did_summarize = False
    summary_degraded = False
    summarized_ids: List[str] = []
    working_memory = memory.model_copy(deep=True)
    kept_messages = list(unsummarized)

    if tokens_before > soft_limit and len(unsummarized) > recent_k:
        older = unsummarized[:-recent_k]
        recent = unsummarized[-recent_k:]

        transcript = "\n".join(f"{m.role}: {m.content[:400]}" for m in older)
        ctrl = ProviderController(primary_override=llm_mode)
        summary_text: Optional[str] = None

        if ctrl.primary != "deterministic":
            sys_prompt = (
                "Summarize the older travel conversation notes concisely. "
                "Do NOT invent new budgets, dates, or override user constraints."
            )
            parsed, _, _, _, _ = await ctrl.invoke_structured(
                StructuredSummary,
                [
                    SystemMessage(content=sys_prompt),
                    HumanMessage(content=f"Previous summary: {working_memory.summary_notes}\n\nOlder turns:\n{transcript}"),
                ],
            )
            if parsed is not None:
                summary_text = parsed.summary_notes
            else:
                summary_degraded = True
        else:
            # Deterministic offline summary
            snippets = [f"{m.role}: {m.content[:120]}" for m in older[-4:]]
            summary_text = " | ".join(snippets)

        if summary_text:
            merged_notes = f"{working_memory.summary_notes}\n{summary_text}".strip()
            max_summary_chars = int(os.getenv("CONTEXT_SUMMARY_MAX_TOKENS", "600")) * 4
            if len(merged_notes) > max_summary_chars:
                merged_notes = merged_notes[-max_summary_chars:]
            # Deterministic merge: ONLY summary_notes and version change; hard constraints stay untouched!
            working_memory = working_memory.model_copy(
                update={"summary_notes": merged_notes, "version": working_memory.version + 1}
            )
            summarized_ids = [m.id for m in older]
            kept_messages = recent
            did_summarize = True

    # Enforce hard limit by truncating oldest kept messages from prompt window (never from DB)
    while len(kept_messages) > 1 and _compute_prompt_tokens(kept_messages, working_memory, current_itinerary, current_user_message) > hard_limit:
        kept_messages = kept_messages[1:]

    tokens_after = _compute_prompt_tokens(kept_messages, working_memory, current_itinerary, current_user_message)
    recent_dicts = [{"role": m.role, "content": m.content} for m in kept_messages]

    return ContextPreparationResult(
        recent_messages=recent_dicts,
        updated_memory=working_memory,
        summarized_message_ids=summarized_ids,
        estimated_tokens_before=tokens_before,
        estimated_tokens_after=tokens_after,
        did_summarize=did_summarize,
        summary_degraded=summary_degraded,
    )
