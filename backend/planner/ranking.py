from __future__ import annotations

from typing import List, Tuple

from backend.schemas.trip import (
    CandidateCategory,
    CompanionSuitability,
    DietaryAttribute,
    PriceConfidence,
    TravelCandidate,
    TravelPace,
    TripRequest,
    TripVariant,
    WalkingIntensity,
)


def _active_companion_type(req: TripRequest) -> CompanionSuitability:
    if req.seniors > 0:
        return CompanionSuitability.SENIORS
    if req.children > 0:
        return CompanionSuitability.FAMILY_WITH_KIDS
    total = (req.adults or 1) + req.children + req.seniors
    if total == 1:
        return CompanionSuitability.SOLO
    if total == 2:
        return CompanionSuitability.COUPLE
    return CompanionSuitability.GROUP


def _required_dietary_attrs(req: TripRequest) -> List[DietaryAttribute]:
    mapping = {
        "vegetarian": DietaryAttribute.VEGETARIAN_AVAILABLE,
        "veg": DietaryAttribute.VEGETARIAN_AVAILABLE,
        "vegan": DietaryAttribute.VEGAN_AVAILABLE,
        "halal": DietaryAttribute.HALAL_AVAILABLE,
        "gluten_free": DietaryAttribute.GLUTEN_FREE_AVAILABLE,
        "gluten-free": DietaryAttribute.GLUTEN_FREE_AVAILABLE,
    }
    attrs: List[DietaryAttribute] = []
    for d in req.dietary_restrictions:
        key = d.strip().lower()
        if key in mapping:
            attrs.append(mapping[key])
    return attrs


def filter_hard_constraints(
    candidates: List[TravelCandidate],
    req: TripRequest,
) -> List[TravelCandidate]:
    """Apply hard constraints without silently relaxing mobility, dietary, or exclusions."""
    excluded = {e.strip().lower() for e in req.excluded_places}
    mobility = {m.strip().lower() for m in req.mobility_requirements}
    need_wheelchair = "wheelchair_accessible" in mobility or "wheelchair" in mobility
    need_low_walk = "low_walking" in mobility or "limited_mobility" in mobility
    dietary_reqs = _required_dietary_attrs(req)
    companion = _active_companion_type(req)

    filtered: List[TravelCandidate] = []
    for c in candidates:
        if c.candidate_id.lower() in excluded or any(ex in c.name.lower() for ex in excluded if ex):
            continue

        # Unknown accessibility is NEVER treated as confirmed accessible
        if need_wheelchair and c.category in (CandidateCategory.ACCOMMODATION, CandidateCategory.ACTIVITY, CandidateCategory.DINING):
            if c.wheelchair_accessible is not True:
                continue

        if need_low_walk and c.walking_intensity == WalkingIntensity.HIGH:
            continue

        if companion == CompanionSuitability.SENIORS and req.pace != TravelPace.PACKED:
            if c.walking_intensity == WalkingIntensity.HIGH:
                continue

        if dietary_reqs and c.category == CandidateCategory.DINING:
            if not all(attr in c.dietary_attributes for attr in dietary_reqs):
                continue

        filtered.append(c)

    return filtered


def score_candidate(
    candidate: TravelCandidate,
    req: TripRequest,
    variant: TripVariant = TripVariant.BALANCED,
) -> float:
    """
    Deterministic scoring formula:
    - +30 for must_visit match
    - +15 per matching interest tag (capped at +30)
    - +15 for matching companion suitability
    - +10 for accommodation/transport preference match
    - +5 for higher data confidence (VERIFIED > ESTIMATED > FIXTURE)
    - Variant price preference:
        BUDGET: rewards lower cost
        COMFORT: rewards higher-tier comfort/resort/private_suv within reason
        BALANCED: moderate price efficiency
    """
    score = 0.0
    name_lower = candidate.name.lower()
    must_visit_lower = [m.strip().lower() for m in req.must_visit]
    if any(m in name_lower or m == candidate.candidate_id.lower() for m in must_visit_lower):
        score += 30.0

    wanted_interests = {i.strip().lower() for i in req.interests}
    cand_tags = {t.strip().lower() for t in candidate.interest_tags}
    overlap = len(wanted_interests & cand_tags)
    score += min(30.0, overlap * 15.0)

    companion = _active_companion_type(req)
    if companion in candidate.companion_suitability:
        score += 15.0

    prefs = {p.strip().lower() for p in (req.accommodation_preferences + req.transport_preferences)}
    if candidate.stay_type and candidate.stay_type.lower() in prefs:
        score += 12.0
    if candidate.transport_mode and candidate.transport_mode.lower() in prefs:
        score += 12.0

    if candidate.price_confidence == PriceConfidence.VERIFIED:
        score += 5.0
    elif candidate.price_confidence == PriceConfidence.ESTIMATED:
        score += 3.0
    elif candidate.price_confidence == PriceConfidence.FIXTURE:
        score += 2.0

    if (req.seniors > 0 or req.children > 0) and candidate.walking_intensity == WalkingIntensity.LOW:
        score += 6.0

    price = candidate.estimated_price_inr
    if price is not None:
        if variant == TripVariant.BUDGET:
            score += max(0.0, 25.0 - (price / 400.0))
        elif variant == TripVariant.COMFORT:
            if candidate.category == CandidateCategory.ACCOMMODATION:
                score += min(35.0, price / 220.0)
                if candidate.stay_type in ("resort", "houseboat"):
                    score += 15.0
            elif candidate.category in (CandidateCategory.INTERCITY_TRANSPORT, CandidateCategory.LOCAL_TRANSPORT):
                if candidate.transport_mode in ("private_suv", "private_cab"):
                    score += 30.0
                elif candidate.transport_mode in ("public_bus", "train"):
                    score -= 15.0
            else:
                score += min(15.0, price / 180.0)
        else:
            # BALANCED: mid-range value & convenience
            if candidate.category == CandidateCategory.ACCOMMODATION and candidate.stay_type in ("mid_range", "family_hotel"):
                score += 10.0
            if candidate.category == CandidateCategory.INTERCITY_TRANSPORT and candidate.transport_mode == "private_cab":
                score += 10.0
            score += max(0.0, 12.0 - abs(price - 3000) / 1000.0)

    return round(score, 4)


def rank_candidates(
    candidates: List[TravelCandidate],
    req: TripRequest,
    variant: TripVariant = TripVariant.BALANCED,
) -> List[TravelCandidate]:
    """Filter hard constraints and sort deterministically by (-score, candidate_id)."""
    eligible = filter_hard_constraints(candidates, req)
    scored: List[Tuple[float, str, TravelCandidate]] = [
        (-score_candidate(c, req, variant), c.candidate_id, c) for c in eligible
    ]
    scored.sort(key=lambda t: (t[0], t[1]))
    return [t[2] for t in scored]
