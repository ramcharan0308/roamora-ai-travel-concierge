from __future__ import annotations

import math
from typing import Dict, List

from backend.schemas.memory import BudgetValidationResult
from backend.schemas.trip import Itinerary, TripRequest

from .pricing import calculate_itinerary_cost


def allocate_budget(req: TripRequest, *, contingency_pct: float = 0.15) -> Dict[str, int]:
    """
    Compute initial soft category allocation targets in integer INR.
    The contingency reserve is a planning target only; authoritative totals
    apply contingency_pct once via calculate_itinerary_cost().
    """
    budget = req.budget_inr
    if budget is None:
        return {}

    # Reserve contingency target first so spendable target fits within cap
    spendable = math.floor(budget / (1.0 + contingency_pct))
    contingency_target = budget - spendable

    if req.children > 0 or req.seniors > 0:
        # Family / senior default: prioritize comfortable stays & transport
        weights = {"accommodation": 0.40, "transport": 0.28, "dining": 0.22, "activities": 0.10}
    elif (req.adults or 1) == 1:
        # Solo traveler: more room for activities, lean transit
        weights = {"accommodation": 0.35, "transport": 0.22, "dining": 0.23, "activities": 0.20}
    else:
        weights = {"accommodation": 0.38, "transport": 0.25, "dining": 0.22, "activities": 0.15}

    alloc = {k: math.floor(spendable * w) for k, w in weights.items()}
    alloc["spendable_target"] = spendable
    alloc["contingency_reserve"] = contingency_target
    return alloc


def validate_budget(
    itinerary: Itinerary,
    *,
    contingency_pct: float = 0.15,
) -> BudgetValidationResult:
    """Independently recalculate and validate an Itinerary against its budget."""
    totals, contingency_inr, total_inr, remaining_inr, unknown_ids = calculate_itinerary_cost(
        itinerary.itemized_costs,
        itinerary.max_budget_inr,
        contingency_pct=contingency_pct,
    )

    violations: List[str] = []
    if unknown_ids:
        violations.append(
            f"Unpriced mandatory/included items cannot be budget-validated: {sorted(set(unknown_ids))}"
        )

    if itinerary.max_budget_inr is not None and total_inr > itinerary.max_budget_inr:
        shortfall = total_inr - itinerary.max_budget_inr
        violations.append(
            f"Total estimated cost ₹{total_inr:,} (incl. ₹{contingency_inr:,} contingency) "
            f"exceeds budget ₹{itinerary.max_budget_inr:,} by ₹{shortfall:,}."
        )

    # Verify totals reconcile with itinerary fields if already populated
    expected_sum = (
        totals.accommodation_inr
        + totals.transport_inr
        + totals.dining_inr
        + totals.activities_inr
        + contingency_inr
    )
    if expected_sum != total_inr:
        violations.append("Internal category reconciliation mismatch.")

    within_budget = len(violations) == 0 and (
        itinerary.max_budget_inr is None or total_inr <= itinerary.max_budget_inr
    )

    return BudgetValidationResult(
        within_budget=within_budget,
        total_estimated_inr=total_inr,
        contingency_inr=contingency_inr,
        max_budget_inr=itinerary.max_budget_inr,
        remaining_budget_inr=remaining_inr,
        unknown_price_candidate_ids=unknown_ids,
        violations=violations,
    )
