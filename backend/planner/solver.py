from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from backend.data.kerala_catalog import load_kerala_catalog
from backend.schemas.memory import StructuredPlanningFailure, TradeOffAlternative, WeatherData
from backend.schemas.trip import (
    CandidateCategory,
    Itinerary,
    TravelCandidate,
    TripRequest,
    TripVariant,
    ValidationStatus,
)

from .budget import validate_budget
from .feasibility import get_pacing_policy, validate_feasibility
from .geography import plan_destination_sequence
from .pricing import calculate_item_cost
from .ranking import rank_candidates
from .scheduler import build_schedule

SUPPORTED_DESTINATIONS = {"kerala", "kochi", "fort kochi", "ernakulam", "munnar", "alleppey", "alappuzha"}
MAX_REPAIR_ITERATIONS = 16


def _pick_intercity_candidates(
    ranked_ic: List[TravelCandidate],
    origin: str,
    dest: str,
) -> List[TravelCandidate]:
    key = f"{origin} -> {dest}".lower()
    return [c for c in ranked_ic if (c.origin_destination or "").lower() == key]


def solve_itinerary(
    req: TripRequest,
    *,
    variant: TripVariant = TripVariant.BALANCED,
    weather_by_dest: Optional[Dict[str, WeatherData]] = None,
    contingency_pct: float = 0.15,
    version: int = 1,
    session_id: Optional[str] = None,
    catalog_override: Optional[List[TravelCandidate]] = None,
) -> Tuple[Optional[Itinerary], Optional[StructuredPlanningFailure]]:
    """
    Deterministic, bounded solver that builds, costs, validates, and repairs
    an itinerary without any LLM or paid external API calls.
    """
    # 1. Essential field checks
    missing: List[str] = []
    if req.duration_days is None:
        missing.append("duration_days")
    if req.budget_inr is None:
        missing.append("budget_inr")
    if req.adults is None and req.seniors == 0:
        missing.append("adults")
    if missing:
        return None, StructuredPlanningFailure(
            reason_code="MISSING_ESSENTIALS",
            summary=f"Missing required trip details: {', '.join(missing)}.",
            violations=[f"Missing field: {f}" for f in missing],
            alternatives=[
                TradeOffAlternative(
                    title="Provide missing trip parameters",
                    description=f"Specify {', '.join(missing)} to run budget and feasibility validation.",
                )
            ],
        )

    # 2. Supported destination check
    if req.destination.strip().lower() not in SUPPORTED_DESTINATIONS:
        return None, StructuredPlanningFailure(
            reason_code="UNSUPPORTED_DESTINATION",
            summary=f"Destination '{req.destination}' is not supported in the offline Kerala catalog.",
            violations=[f"Unsupported destination: {req.destination}"],
            alternatives=[
                TradeOffAlternative(
                    title="Plan a Kerala circuit",
                    description="Try Kerala, Kochi, Munnar, or Alleppey.",
                )
            ],
        )

    catalog = catalog_override if catalog_override is not None else load_kerala_catalog()
    catalog_by_id = {c.candidate_id: c for c in catalog}
    ranked_all = rank_candidates(catalog, req, variant)
    policy = get_pacing_policy(req)

    duration = req.duration_days or 5
    dest_seq = plan_destination_sequence(duration, req.destination, req.departure_city)

    # Group ranked candidates by destination & category
    stays_pool: Dict[str, List[TravelCandidate]] = {}
    acts_pool: Dict[str, List[TravelCandidate]] = {}
    meals_pool: Dict[str, List[TravelCandidate]] = {}
    local_tr_pool: Dict[str, List[TravelCandidate]] = {}
    ic_pool: List[TravelCandidate] = []

    for c in ranked_all:
        if c.category == CandidateCategory.ACCOMMODATION:
            stays_pool.setdefault(c.destination, []).append(c)
        elif c.category == CandidateCategory.ACTIVITY:
            acts_pool.setdefault(c.destination, []).append(c)
        elif c.category == CandidateCategory.DINING:
            meals_pool.setdefault(c.destination, []).append(c)
        elif c.category == CandidateCategory.LOCAL_TRANSPORT:
            local_tr_pool.setdefault(c.destination, []).append(c)
        elif c.category == CandidateCategory.INTERCITY_TRANSPORT:
            ic_pool.append(c)

    # Check mandatory candidate coverage
    for night in range(1, duration):
        d = dest_seq[night - 1]
        if not stays_pool.get(d):
            code = "NO_ACCESSIBLE_ACCOMMODATION" if req.mobility_requirements else "INSUFFICIENT_CANDIDATES"
            return None, StructuredPlanningFailure(
                reason_code=code,
                summary=f"No eligible accommodation found in {d} matching your mobility/exclusion constraints.",
                violations=[f"Zero eligible stays in {d}."],
                alternatives=[
                    TradeOffAlternative(
                        title="Adjust mobility or destination filters",
                        description=f"Relax strict filters or choose another Kerala base besides {d}.",
                    )
                ],
            )
    for d in set(dest_seq):
        if not meals_pool.get(d):
            return None, StructuredPlanningFailure(
                reason_code="INSUFFICIENT_CANDIDATES",
                summary=f"No eligible dining options found in {d} matching dietary/mobility constraints.",
                violations=[f"Zero eligible dining options in {d}."],
                alternatives=[],
            )

    # Initial selection
    stays_by_night: Dict[int, TravelCandidate] = {}
    for night in range(1, duration):
        d = dest_seq[night - 1]
        stays_by_night[night] = stays_pool[d][0]

    intercity_by_day: Dict[int, TravelCandidate] = {}
    local_trans_by_day: Dict[int, TravelCandidate] = {}
    for day_idx in range(1, duration + 1):
        d = dest_seq[day_idx - 1]
        if day_idx > 1 and d != dest_seq[day_idx - 2]:
            ic_opts = _pick_intercity_candidates(ic_pool, dest_seq[day_idx - 2], d)
            if ic_opts:
                intercity_by_day[day_idx] = ic_opts[0]
        elif local_tr_pool.get(d):
            local_trans_by_day[day_idx] = local_tr_pool[d][0]

    # Select non-repeating activities per day respecting policy & must_visit
    used_act_ids = set()
    activities_by_day: Dict[int, List[TravelCandidate]] = {}
    meals_by_day: Dict[int, List[TravelCandidate]] = {}

    for day_idx in range(1, duration + 1):
        d = dest_seq[day_idx - 1]
        is_transfer_day = day_idx in intercity_by_day
        if is_transfer_day and (req.mobility_requirements or req.seniors > 0):
            target_acts = 0
        else:
            target_acts = 1 if is_transfer_day else min(policy.max_activities_per_day, 2 if variant == TripVariant.COMFORT else 3)
        chosen: List[TravelCandidate] = []
        if target_acts > 0:
            for a in acts_pool.get(d, []):
                if a.candidate_id not in used_act_ids:
                    chosen.append(a)
                    used_act_ids.add(a.candidate_id)
                    if len(chosen) >= target_acts:
                        break
        activities_by_day[day_idx] = chosen

        # Pick breakfast, lunch, dinner from destination dining pool
        d_meals = meals_pool.get(d, [])
        bfast = next((m for m in d_meals if "breakfast" in m.meal_types), d_meals[0])
        lunch = next((m for m in d_meals if "lunch" in m.meal_types), d_meals[0])
        dinner = next((m for m in d_meals if "dinner" in m.meal_types), d_meals[-1])
        meals_by_day[day_idx] = [bfast, lunch, dinner]

    def _build_and_validate() -> Tuple[Itinerary, bool, List[str]]:
        itin = build_schedule(
            req,
            dest_seq,
            stays_by_night,
            intercity_by_day,
            local_trans_by_day,
            activities_by_day,
            meals_by_day,
            variant=variant,
            weather_by_dest=weather_by_dest,
            contingency_pct=contingency_pct,
            version=version,
            session_id=session_id,
        )
        b_res = validate_budget(itin, contingency_pct=contingency_pct)
        f_res = validate_feasibility(itin, catalog_by_id=catalog_by_id, weather_by_dest=weather_by_dest)

        itin.within_budget = b_res.within_budget
        itin.feasibility_warnings = f_res.warnings
        if b_res.within_budget and f_res.feasible:
            itin.validation_status = ValidationStatus.VALID
        elif not f_res.feasible:
            itin.validation_status = ValidationStatus.INFEASIBLE
        else:
            itin.validation_status = ValidationStatus.INVALID

        all_errs = b_res.violations + f_res.errors
        return itin, (b_res.within_budget and f_res.feasible), all_errs

    # Bounded repair loop
    best_itin, is_valid, last_errors = _build_and_validate()
    must_visit_lower = {m.strip().lower() for m in req.must_visit}

    for _ in range(MAX_REPAIR_ITERATIONS):
        if is_valid:
            return best_itin, None

        # Collect candidate downgrade moves: (savings_inr, action_fn)
        moves: List[Tuple[int, callable]] = []

        # Move A: Downgrade stay for any night
        for night, cur_stay in stays_by_night.items():
            cur_cost = calculate_item_cost(cur_stay, req, nights=1).subtotal_inr or 0
            cheaper = [
                s
                for s in stays_pool[cur_stay.destination]
                if (calculate_item_cost(s, req, nights=1).subtotal_inr or 0) < cur_cost
            ]
            if cheaper:
                cheapest_next = min(cheaper, key=lambda s: calculate_item_cost(s, req, nights=1).subtotal_inr or 0)
                savings = cur_cost - (calculate_item_cost(cheapest_next, req, nights=1).subtotal_inr or 0)
                if savings > 0:
                    moves.append((savings, lambda n=night, s=cheapest_next: stays_by_night.__setitem__(n, s)))

        # Move B: Downgrade intercity transport
        for d_idx, cur_ic in intercity_by_day.items():
            cur_cost = calculate_item_cost(cur_ic, req).subtotal_inr or 0
            opts = _pick_intercity_candidates(ic_pool, dest_seq[d_idx - 2], dest_seq[d_idx - 1])
            cheaper = [o for o in opts if (calculate_item_cost(o, req).subtotal_inr or 0) < cur_cost]
            if cheaper:
                # Step down one tier or to cheapest feasible
                best_cheaper = max(cheaper, key=lambda o: calculate_item_cost(o, req).subtotal_inr or 0)
                savings = cur_cost - (calculate_item_cost(best_cheaper, req).subtotal_inr or 0)
                if savings > 0:
                    moves.append((savings, lambda di=d_idx, o=best_cheaper: intercity_by_day.__setitem__(di, o)))

        # Move C: Swap paid non-must-visit activity for cheaper/free alternative in same destination
        for d_idx, acts in activities_by_day.items():
            d = dest_seq[d_idx - 1]
            for idx, act in enumerate(acts):
                if any(m in act.name.lower() or m == act.candidate_id.lower() for m in must_visit_lower):
                    continue
                cur_cost = calculate_item_cost(act, req).subtotal_inr or 0
                if cur_cost == 0:
                    continue
                free_or_cheap = [
                    a
                    for a in acts_pool.get(d, [])
                    if a.candidate_id not in used_act_ids
                    and (calculate_item_cost(a, req).subtotal_inr or 0) < cur_cost
                ]
                if free_or_cheap:
                    rep = min(free_or_cheap, key=lambda a: calculate_item_cost(a, req).subtotal_inr or 0)
                    savings = cur_cost - (calculate_item_cost(rep, req).subtotal_inr or 0)
                    if savings > 0:
                        def _swap(di=d_idx, i=idx, old=act, new=rep):
                            activities_by_day[di][i] = new
                            used_act_ids.discard(old.candidate_id)
                            used_act_ids.add(new.candidate_id)
                        moves.append((savings, _swap))

        # Move D: Cheaper meals
        for d_idx, d_meals in meals_by_day.items():
            d = dest_seq[d_idx - 1]
            pool = meals_pool.get(d, [])
            cheapest_meal = min(pool, key=lambda m: calculate_item_cost(m, req).subtotal_inr or 0)
            for m_idx, cur_m in enumerate(d_meals):
                cur_cost = calculate_item_cost(cur_m, req).subtotal_inr or 0
                new_cost = calculate_item_cost(cheapest_meal, req).subtotal_inr or 0
                if new_cost < cur_cost:
                    moves.append((cur_cost - new_cost, lambda di=d_idx, mi=m_idx, nm=cheapest_meal: meals_by_day[di].__setitem__(mi, nm)))

        if not moves:
            break

        # Apply the highest-savings valid move
        moves.sort(key=lambda m: -m[0])
        moves[0][1]()
        best_itin, is_valid, last_errors = _build_and_validate()

    # Build structured failure with actionable alternatives
    min_cost = best_itin.total_estimated_inr
    budget = req.budget_inr or 0
    shortfall = max(0, min_cost - budget)

    return None, StructuredPlanningFailure(
        reason_code="BUDGET_INFEASIBLE" if best_itin.total_estimated_inr > budget else "SCHEDULING_INFEASIBLE",
        summary=(
            f"Unable to build a validated {duration}-day {req.destination} itinerary within ₹{budget:,}. "
            f"Minimum feasible estimate with current constraints is ₹{min_cost:,} (shortfall ₹{shortfall:,})."
        ),
        violations=last_errors,
        alternatives=[
            TradeOffAlternative(
                title=f"Increase budget to ₹{min_cost:,}",
                description="Covers minimum validated stays, transfers, meals, and 15% contingency.",
                suggested_budget_inr=min_cost,
            ),
            TradeOffAlternative(
                title=f"Reduce duration to {max(2, duration - 2)} days",
                description="Reduces accommodation nights and intercity transfers.",
                suggested_duration_days=max(2, duration - 2),
                estimated_savings_inr=int(min_cost * 0.35),
            ),
        ],
    )
