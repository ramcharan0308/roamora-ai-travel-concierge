from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from backend.schemas.trip import (
    CandidateCategory,
    CategoryTotals,
    CostItem,
    PriceConfidence,
    PricingUnit,
    TravelCandidate,
    TripRequest,
)


def party_headcount(req: TripRequest) -> int:
    """Total travelers in party (adults + children + seniors)."""
    adults = req.adults if req.adults is not None else 0
    return max(1, adults + req.children + req.seniors)


def rooms_required(req: TripRequest, max_occupancy: Optional[int]) -> int:
    """Compute rooms needed using conservative integer ceiling division."""
    occ = max_occupancy if (max_occupancy is not None and max_occupancy >= 1) else 2
    return math.ceil(party_headcount(req) / occ)


def vehicles_required(req: TripRequest, passenger_capacity: Optional[int]) -> int:
    """Compute vehicles needed based on party headcount and vehicle capacity."""
    cap = passenger_capacity if (passenger_capacity is not None and passenger_capacity >= 1) else 4
    return math.ceil(party_headcount(req) / cap)


def calculate_item_cost(
    candidate: TravelCandidate,
    req: TripRequest,
    *,
    nights: int = 1,
    quantity_override: Optional[int] = None,
) -> CostItem:
    """Calculate deterministic integer INR CostItem for a single candidate."""
    unit = candidate.pricing_unit
    unit_price = candidate.estimated_price_inr
    headcount = party_headcount(req)
    assumptions: List[str] = []

    if unit == PricingUnit.FREE:
        return CostItem(
            candidate_id=candidate.candidate_id,
            label=candidate.name,
            category=candidate.category,
            pricing_unit=unit,
            unit_price_inr=0,
            quantity=1,
            subtotal_inr=0,
            price_confidence=candidate.price_confidence,
            assumptions=["Free entry / public access."],
        )

    if unit == PricingUnit.UNKNOWN or unit_price is None:
        return CostItem(
            candidate_id=candidate.candidate_id,
            label=candidate.name,
            category=candidate.category,
            pricing_unit=PricingUnit.UNKNOWN,
            unit_price_inr=None,
            quantity=1,
            subtotal_inr=None,
            price_confidence=PriceConfidence.UNKNOWN,
            assumptions=["Price unavailable; never treated as zero."],
        )

    if unit == PricingUnit.PER_PERSON:
        qty = quantity_override if quantity_override is not None else headcount
        assumptions.append(f"Charged per person × {qty} travelers (children not assumed free).")
    elif unit == PricingUnit.PER_ROOM:
        qty = quantity_override if quantity_override is not None else rooms_required(req, candidate.max_occupancy)
        assumptions.append(f"Charged per room × {qty} room(s) (max_occupancy={candidate.max_occupancy or 2}).")
    elif unit == PricingUnit.PER_ROOM_PER_NIGHT:
        rooms = rooms_required(req, candidate.max_occupancy)
        qty = quantity_override if quantity_override is not None else (rooms * max(1, nights))
        assumptions.append(
            f"{rooms} room(s) × {nights} night(s) (max_occupancy={candidate.max_occupancy or 2})."
        )
    elif unit == PricingUnit.PER_VEHICLE:
        veh = vehicles_required(req, candidate.passenger_capacity)
        qty = quantity_override if quantity_override is not None else veh
        assumptions.append(
            f"{qty} vehicle(s) for {headcount} travelers (capacity={candidate.passenger_capacity or 4})."
        )
    elif unit in (PricingUnit.PER_GROUP, PricingUnit.PER_TRIP):
        qty = quantity_override if quantity_override is not None else 1
        assumptions.append(f"Flat {unit.value} rate × {qty}.")
    else:
        raise ValueError(f"Unsupported pricing unit: {unit}")

    subtotal = int(unit_price) * int(qty)
    return CostItem(
        candidate_id=candidate.candidate_id,
        label=candidate.name,
        category=candidate.category,
        pricing_unit=unit,
        unit_price_inr=int(unit_price),
        quantity=int(qty),
        subtotal_inr=subtotal,
        price_confidence=candidate.price_confidence,
        assumptions=assumptions,
    )


def calculate_itinerary_cost(
    items: List[CostItem],
    max_budget_inr: Optional[int],
    *,
    contingency_pct: float = 0.15,
    contingency_bps: Optional[int] = None,
) -> Tuple[CategoryTotals, int, int, Optional[int], List[str]]:
    """
    Independently recalculate category totals, single integer-bps contingency,
    grand total, remaining budget, and any unknown-price candidate IDs.
    """
    if contingency_bps is None:
        if not (0.0 <= contingency_pct <= 0.5):
            raise ValueError("contingency_pct must be between 0.0 and 0.5")
        margin_bps = int(round(contingency_pct * 10000))
    else:
        if not (0 <= contingency_bps <= 5000):
            raise ValueError("contingency_bps must be between 0 and 5000")
        margin_bps = contingency_bps

    acc = 0
    trans = 0
    dine = 0
    act = 0
    uncertain_subtotal = 0
    unknown_ids: List[str] = []

    for item in items:
        if item.subtotal_inr is None:
            unknown_ids.append(item.candidate_id)
            continue

        if item.category == CandidateCategory.ACCOMMODATION:
            acc += item.subtotal_inr
        elif item.category in (CandidateCategory.LOCAL_TRANSPORT, CandidateCategory.INTERCITY_TRANSPORT):
            trans += item.subtotal_inr
        elif item.category == CandidateCategory.DINING:
            dine += item.subtotal_inr
        elif item.category == CandidateCategory.ACTIVITY:
            act += item.subtotal_inr

        if item.price_confidence != PriceConfidence.VERIFIED and item.subtotal_inr > 0:
            uncertain_subtotal += item.subtotal_inr

    totals = CategoryTotals(
        accommodation_inr=acc,
        transport_inr=trans,
        dining_inr=dine,
        activities_inr=act,
    )
    contingency_inr = (uncertain_subtotal * margin_bps + 9999) // 10000
    total_inr = acc + trans + dine + act + contingency_inr
    remaining_inr = (max_budget_inr - total_inr) if max_budget_inr is not None else None
    return totals, contingency_inr, total_inr, remaining_inr, unknown_ids
