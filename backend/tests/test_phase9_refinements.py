from __future__ import annotations

import pytest

from backend.conversational_graph import process_travel_message
from backend.planner.solver import solve_itinerary
from backend.schemas.conversation import ConversationTurnInput, IntentType, ParsedIntent
from backend.schemas.memory import TripMemory, WeatherData, WeatherDailyDay
from backend.schemas.trip import CandidateCategory, TripRequest, TripVariant


@pytest.mark.asyncio
async def test_cheaper_hotel_preserved_across_relax_day_3_even_if_llm_misclassifies_intent(monkeypatch):
    """Verify cheaper accommodation stays preserved when relaxing day 3, and EditSummary is accurate."""
    import backend.conversational_graph as cg

    # Turn 1+2: initial 5-day Kerala family plan (deterministic)
    t1 = await process_travel_message(
        ConversationTurnInput(
            message="Plan a 5-day family trip to Kerala under ₹50,000 for 2 adults and 2 children aged 8 and 11 starting and finishing in Kochi within Kerala.",
            memory=TripMemory(),
            llm_mode="deterministic",
            travel_data_mode="fixture",
        )
    )
    assert t1.validated_itinerary is not None
    v1 = t1.validated_itinerary

    # Turn 3: Cheaper hotel
    t2 = await process_travel_message(
        ConversationTurnInput(
            message="Find a cheaper hotel.",
            memory=t1.updated_memory,
            current_itinerary=v1,
            llm_mode="deterministic",
            travel_data_mode="fixture",
        )
    )
    assert t2.validated_itinerary is not None
    v2 = t2.validated_itinerary
    assert v2.total_estimated_inr <= v1.total_estimated_inr
    v2_stays = {
        (d.day_number, i.candidate_id)
        for d in v2.days
        for i in d.items
        if i.category == CandidateCategory.ACCOMMODATION
    }

    # Turn 4: Simulate an LLM misclassifying "Make day 3 more relaxed." as UPDATE_PREFERENCES
    async def fake_invoke_structured(self, schema, messages, **kwargs):
        if schema is ParsedIntent:
            return (
                ParsedIntent(intent=IntentType.UPDATE_PREFERENCES, pace="relaxed", target_day=3),
                "mock",
                "mock-model",
                False,
                None,
            )
        return None, "mock", "mock-model", True, "skipped"

    monkeypatch.setattr(cg.ProviderController, "invoke_structured", fake_invoke_structured)
    t3 = await process_travel_message(
        ConversationTurnInput(
            message="Make day 3 more relaxed.",
            memory=t2.updated_memory,
            current_itinerary=v2,
            llm_mode="groq",
            travel_data_mode="fixture",
        )
    )
    assert t3.validated_itinerary is not None
    v3 = t3.validated_itinerary
    v3_stays = {
        (d.day_number, i.candidate_id)
        for d in v3.days
        for i in d.items
        if i.category == CandidateCategory.ACCOMMODATION
    }

    # Accepted cheaper stays from v2 MUST be preserved in v3
    assert v3_stays == v2_stays
    assert v3.category_totals.accommodation_inr == v2.category_totals.accommodation_inr
    assert t3.edit_summary is not None
    assert t3.edit_summary.previous_version == v2.version
    assert t3.edit_summary.updated_version == v3.version
    assert t3.edit_summary.category_deltas_inr["accommodation_inr"] == 0
    assert "Accepted accommodation selections preserved" in t3.edit_summary.preserved_decisions


def test_weather_adaptive_solver_prioritizes_indoor_when_rain_high():
    req = TripRequest(
        destination="Kerala",
        departure_city="Kochi",
        duration_days=3,
        adults=2,
        children=0,
        budget_inr=35000,
    )
    dry_weather = {
        "Kochi": WeatherData(
            available=True,
            source="fixture",
            within_forecast_horizon=True,
            daily=[WeatherDailyDay(date="2026-12-06", precipitation_probability_max=10)],
        )
    }
    rainy_weather = {
        "Kochi": WeatherData(
            available=True,
            source="fixture",
            within_forecast_horizon=True,
            daily=[WeatherDailyDay(date="2026-12-06", precipitation_probability_max=85)],
        )
    }

    dry_itin, _ = solve_itinerary(req, variant=TripVariant.BALANCED, weather_by_dest=dry_weather)
    rainy_itin, _ = solve_itinerary(req, variant=TripVariant.BALANCED, weather_by_dest=rainy_weather)
    assert dry_itin is not None and rainy_itin is not None

    from backend.data.kerala_catalog import load_kerala_catalog
    by_id = {c.candidate_id: c for c in load_kerala_catalog()}

    rainy_kochi_acts = [
        by_id[i.candidate_id]
        for d in rainy_itin.days
        if d.primary_destination == "Kochi"
        for i in d.items
        if i.category == CandidateCategory.ACTIVITY
    ]
    # At least one indoor/non-weather-sensitive activity prioritized on rainy Kochi day
    assert any(not a.weather_sensitive for a in rainy_kochi_acts)


def test_companion_aware_seniors_vs_solo_differences():
    solo_req = TripRequest(
        destination="Kerala",
        departure_city="Kochi",
        duration_days=3,
        adults=1,
        children=0,
        seniors=0,
        budget_inr=30000,
    )
    senior_req = TripRequest(
        destination="Kerala",
        departure_city="Kochi",
        duration_days=3,
        adults=1,
        children=0,
        seniors=1,
        mobility_requirements=["low_walking"],
        budget_inr=45000,
    )
    solo_itin, _ = solve_itinerary(solo_req, variant=TripVariant.BALANCED)
    senior_itin, _ = solve_itinerary(senior_req, variant=TripVariant.BALANCED)
    assert solo_itin is not None and senior_itin is not None

    from backend.data.kerala_catalog import load_kerala_catalog
    by_id = {c.candidate_id: c for c in load_kerala_catalog()}

    for d in senior_itin.days:
        for i in d.items:
            if i.category == CandidateCategory.ACTIVITY:
                assert by_id[i.candidate_id].walking_intensity.value != "high"
