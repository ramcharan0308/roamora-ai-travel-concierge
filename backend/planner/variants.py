from __future__ import annotations

from typing import Dict, Optional, Tuple

from backend.schemas.memory import StructuredPlanningFailure, WeatherData
from backend.schemas.trip import Itinerary, ItineraryVariantSummary, TripRequest, TripVariant

from .solver import solve_itinerary


def generate_variants(
    req: TripRequest,
    *,
    weather_by_dest: Optional[Dict[str, WeatherData]] = None,
    contingency_pct: float = 0.15,
    session_id: Optional[str] = None,
) -> Dict[TripVariant, Tuple[Optional[Itinerary], ItineraryVariantSummary, Optional[StructuredPlanningFailure]]]:
    """Independently solve and validate Budget, Balanced, and Comfort variants."""
    results: Dict[TripVariant, Tuple[Optional[Itinerary], ItineraryVariantSummary, Optional[StructuredPlanningFailure]]] = {}

    for variant in (TripVariant.BUDGET, TripVariant.BALANCED, TripVariant.COMFORT):
        itin, failure = solve_itinerary(
            req,
            variant=variant,
            weather_by_dest=weather_by_dest,
            contingency_pct=contingency_pct,
            session_id=session_id,
        )
        if itin is not None:
            stays = sorted(
                {
                    item.title
                    for day in itin.days
                    for item in day.items
                    if item.category.value == "accommodation"
                }
            )
            summary = ItineraryVariantSummary(
                variant=variant,
                available=True,
                total_estimated_inr=itin.total_estimated_inr,
                remaining_budget_inr=itin.remaining_budget_inr,
                highlights=stays[:3],
            )
            results[variant] = (itin, summary, None)
        else:
            summary = ItineraryVariantSummary(
                variant=variant,
                available=False,
                unavailable_reason=failure.summary if failure else "Unavailable within constraints.",
            )
            results[variant] = (None, summary, failure)

    return results
