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
MAX_REPAIR_ITERATIONS = 48


def _build_reduced_sequences(dest_seq: List[str]) -> List[List[str]]:
    """Build generalizable fewer-hub destination sequences when multi-hub budgets are tight."""
    unique = list(dict.fromkeys(dest_seq))
    duration = len(dest_seq)
    variants: List[List[str]] = [dest_seq]
    if len(unique) >= 3 and duration >= 3:
        # 2-hub loop: origin -> primary second hub -> origin
        two_hub = [unique[0]] + [unique[1]] * max(1, duration - 2) + [unique[0]]
        variants.append(two_hub[:duration])
    if len(unique) >= 2:
        # 1-hub base stay: zero intercity transfer costs
        variants.append([unique[0]] * duration)
    return variants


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
    dest_seq_override: Optional[List[str]] = None,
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
    dest_seq = dest_seq_override or plan_destination_sequence(duration, req.destination, req.departure_city)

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
        if local_tr_pool.get(d):
            local_trans_by_day[day_idx] = local_tr_pool[d][0]

    # Select non-repeating activities per day respecting policy & must_visit
    used_act_ids = set()
    activities_by_day: Dict[int, List[TravelCandidate]] = {}
    meals_by_day: Dict[int, List[TravelCandidate]] = {}

    rainy_dests: set[str] = set()
    if weather_by_dest:
        for dest_name, w in weather_by_dest.items():
            if w and w.available and w.within_forecast_horizon:
                rain_high = any((df.precipitation_probability_max or 0) >= 60 for df in w.daily) or (
                    w.current is not None and (w.current.precipitation or 0) >= 2.0
                )
                if rain_high:
                    rainy_dests.add(dest_name)

    for day_idx in range(1, duration + 1):
        d = dest_seq[day_idx - 1]
        is_transfer_day = day_idx in intercity_by_day
        if is_transfer_day and (req.mobility_requirements or req.seniors > 0):
            target_acts = 0
        else:
            target_acts = 1 if is_transfer_day else min(policy.max_activities_per_day, 2 if variant == TripVariant.COMFORT else 3)
        chosen: List[TravelCandidate] = []
        if target_acts > 0:
            day_acts = list(acts_pool.get(d, []))
            if d in rainy_dests:
                must_lower = {m.lower() for m in req.must_visit}
                day_acts.sort(
                    key=lambda a: (
                        0 if a.name.lower() in must_lower else 1,
                        0 if not a.weather_sensitive else 1,
                    )
                )
            for a in day_acts:
                if a.candidate_id not in used_act_ids:
                    chosen.append(a)
                    used_act_ids.add(a.candidate_id)
                    if len(chosen) >= target_acts:
                        break
        activities_by_day[day_idx] = chosen

        # Pick breakfast from departure city on transfer days, arrival city otherwise
        prev_d = dest_seq[day_idx - 2] if day_idx > 1 else d
        bfast_pool = meals_pool.get(prev_d, []) if is_transfer_day else meals_pool.get(d, [])
        d_meals = meals_pool.get(d, [])
        bfast = next((m for m in bfast_pool if "breakfast" in m.meal_types), bfast_pool[0])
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

        # Move B2: Downgrade local transport
        for d_idx, cur_ltr in local_trans_by_day.items():
            d = dest_seq[d_idx - 1]
            cur_cost = calculate_item_cost(cur_ltr, req).subtotal_inr or 0
            cheaper = [o for o in local_tr_pool.get(d, []) if (calculate_item_cost(o, req).subtotal_inr or 0) < cur_cost]
            if cheaper:
                cheapest_ltr = min(cheaper, key=lambda o: calculate_item_cost(o, req).subtotal_inr or 0)
                savings = cur_cost - (calculate_item_cost(cheapest_ltr, req).subtotal_inr or 0)
                if savings > 0:
                    moves.append((savings, lambda di=d_idx, o=cheapest_ltr: local_trans_by_day.__setitem__(di, o)))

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

        # Move E: If daily travel duration exceeds policy limit on Day N, drop an optional non-must-visit activity on Day N
        for err in last_errors:
            if "Travel duration" in err and err.startswith("Day "):
                try:
                    err_day = int(err.split(":", 1)[0].split()[1])
                except (IndexError, ValueError):
                    continue
                acts = activities_by_day.get(err_day, [])
                rem_idx = next(
                    (
                        i
                        for i in range(len(acts) - 1, -1, -1)
                        if not any(m in acts[i].name.lower() or m == acts[i].candidate_id.lower() for m in must_visit_lower)
                    ),
                    None,
                )
                if rem_idx is not None:
                    def _drop_act(di=err_day, i=rem_idx):
                        removed = activities_by_day[di].pop(i)
                        used_act_ids.discard(removed.candidate_id)
                    moves.append((10_000_000, _drop_act))

        if not moves:
            break

        # Apply the highest-savings valid move
        moves.sort(key=lambda m: -m[0])
        moves[0][1]()
        best_itin, is_valid, last_errors = _build_and_validate()

    # Compute defensible lower-bound cost across cheapest eligible candidates
    lb_items = []
    for night in range(1, duration):
        d = dest_seq[night - 1]
        cheapest_s = min(stays_pool[d], key=lambda s: calculate_item_cost(s, req, nights=1).subtotal_inr or 0)
        lb_items.append(calculate_item_cost(cheapest_s, req, nights=1))
    for day_idx in range(1, duration + 1):
        d = dest_seq[day_idx - 1]
        prev_d = dest_seq[day_idx - 2] if day_idx > 1 else d
        if day_idx in intercity_by_day:
            ic_opts = _pick_intercity_candidates(ic_pool, prev_d, d)
            if ic_opts:
                lb_items.append(calculate_item_cost(min(ic_opts, key=lambda o: calculate_item_cost(o, req).subtotal_inr or 0), req))
        if local_tr_pool.get(d):
            lb_items.append(calculate_item_cost(min(local_tr_pool[d], key=lambda o: calculate_item_cost(o, req).subtotal_inr or 0), req))
        bfast_c = min(meals_pool[prev_d] if day_idx in intercity_by_day else meals_pool[d], key=lambda m: calculate_item_cost(m, req).subtotal_inr or 0)
        dest_c = min(meals_pool[d], key=lambda m: calculate_item_cost(m, req).subtotal_inr or 0)
        lb_items.extend([calculate_item_cost(bfast_c, req), calculate_item_cost(dest_c, req), calculate_item_cost(dest_c, req)])

    from .pricing import calculate_itinerary_cost
    _, _, lb_total, _, _ = calculate_itinerary_cost(lb_items, req.budget_inr, contingency_pct=contingency_pct)

    budget = req.budget_inr or 0
    lowest_found = best_itin.total_estimated_inr

    # Before declaring infeasibility, try fewer-hub sequences to eliminate intercity transfer overhead
    if dest_seq_override is None and lowest_found > budget:
        for alt_seq in _build_reduced_sequences(dest_seq)[1:]:
            alt_itin, _ = solve_itinerary(
                req,
                variant=variant,
                weather_by_dest=weather_by_dest,
                contingency_pct=contingency_pct,
                version=version,
                session_id=session_id,
                catalog_override=catalog,
                dest_seq_override=alt_seq,
            )
            if alt_itin is not None:
                return alt_itin, None

    if lb_total > budget:
        reason_code = "PROVEN_BUDGET_INFEASIBLE"
        shortfall = lb_total - budget
        summary = (
            f"Budget ₹{budget:,} is below the defensible minimum cost (₹{lb_total:,}, shortfall ₹{shortfall:,}) "
            f"for {duration} days in {req.destination} with your party size and constraints."
        )
    elif best_itin.total_estimated_inr > budget:
        reason_code = "SEARCH_LIMIT_EXHAUSTED"
        summary = (
            f"No validated {duration}-day {req.destination} plan found within ₹{budget:,} within {MAX_REPAIR_ITERATIONS} repair steps "
            f"(lowest-cost candidate plan evaluated: ₹{lowest_found:,})."
        )
    else:
        reason_code = "SCHEDULING_INFEASIBLE"
        summary = (
            f"Unable to satisfy all scheduling/feasibility constraints for {duration} days in {req.destination} "
            f"(lowest-cost candidate plan evaluated: ₹{lowest_found:,})."
        )

    alternatives: List[TradeOffAlternative] = [
        TradeOffAlternative(
            title=f"Increase budget to at least ₹{max(lb_total, lowest_found):,}",
            description="Covers minimum validated stays, transfers, meals, and 15% contingency.",
            suggested_budget_inr=max(lb_total, lowest_found),
        )
    ]
    # Only suggest a shorter duration if actually verified feasible by solve_itinerary()
    if duration > 2 and version == 1:
        shorter_days = max(2, duration - 2)
        shorter_req = req.model_copy(update={"duration_days": shorter_days})
        shorter_itin, _ = solve_itinerary(
            shorter_req,
            variant=variant,
            weather_by_dest=weather_by_dest,
            contingency_pct=contingency_pct,
            version=2,
            catalog_override=catalog,
        )
        if shorter_itin is not None:
            alternatives.append(
                TradeOffAlternative(
                    title=f"Reduce duration to {shorter_days} days (verified ₹{shorter_itin.total_estimated_inr:,})",
                    description=f"Verified feasible {shorter_days}-day itinerary within ₹{budget:,}.",
                    suggested_duration_days=shorter_days,
                    estimated_savings_inr=max(0, lowest_found - shorter_itin.total_estimated_inr),
                )
            )

    return None, StructuredPlanningFailure(
        reason_code=reason_code,
        summary=summary,
        violations=last_errors,
        alternatives=alternatives,
    )
