from unittest.mock import AsyncMock, patch
import pytest

from backend.db.models import ChatMessage
from backend.schemas.memory import TripMemory
from backend.schemas.trip import TripRequest
from backend.services.context_manager import prepare_context_and_summarize


def _msgs(count: int):
    return [
        ChatMessage(
            id=f"m-{i}",
            session_id="s-1",
            role="user" if i % 2 == 0 else "assistant",
            content=f"Message {i}: discussing Kerala family trip, ₹50,000 budget, vegetarian food. " * 3,
            sequence_no=i + 1,
            token_estimate=90,
            is_summarized=False,
        )
        for i in range(count)
    ]


@pytest.mark.asyncio
async def test_soft_limit_triggers_summarization_and_preserves_constraints():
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
        accepted_decisions=["Stay in Munnar"],
        rejected_candidates=["houseboat"],
    )
    res = await prepare_context_and_summarize(
        _msgs(12),
        mem,
        None,
        "Next edit",
        llm_mode="deterministic",
        soft_limit_override=400,
        recent_count_override=4,
    )
    assert res.did_summarize is True
    assert len(res.summarized_message_ids) == 8
    assert len(res.recent_messages) == 4
    assert res.estimated_tokens_after < res.estimated_tokens_before
    # Hard constraints & vetoes remain untouched
    assert res.updated_memory.trip_request.budget_inr == 50000
    assert res.updated_memory.trip_request.dietary_restrictions == ["vegetarian"]
    assert res.updated_memory.rejected_candidates == ["houseboat"]
    assert res.updated_memory.accepted_decisions == ["Stay in Munnar"]


@pytest.mark.asyncio
async def test_failed_summarization_preserves_memory_and_enforces_hard_limit():
    mem = TripMemory(
        trip_request=TripRequest(destination="Kerala", duration_days=5, adults=2, budget_inr=50000),
        summary_notes="Original verified notes.",
        version=3,
    )
    with patch(
        "backend.services.context_manager.ProviderController.invoke_structured",
        new=AsyncMock(return_value=(None, "deterministic", "deterministic", True, "Provider failed")),
    ):
        res = await prepare_context_and_summarize(
            _msgs(12),
            mem,
            None,
            "Next edit",
            llm_mode="groq",
            soft_limit_override=400,
            hard_limit_override=1700,
            recent_count_override=4,
        )
    assert res.did_summarize is False
    assert res.summary_degraded is True
    assert res.summarized_message_ids == []
    assert res.updated_memory.summary_notes == "Original verified notes."
    assert res.updated_memory.version == 3
    assert res.estimated_tokens_after <= 1700
