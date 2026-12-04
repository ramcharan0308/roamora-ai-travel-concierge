from __future__ import annotations

from typing import Dict, List, Optional
import uuid

from backend.schemas.memory import WeatherData
from backend.schemas.trip import (
    CandidateCategory,
    CostItem,
    Itinerary,
    ItineraryDay,
    ScheduledItem,
    TravelCandidate,
    TripRequest,
    TripVariant,
    ValidationStatus,
)

from .geography import estimate_geographic_route, nearest_neighbor_order
from .pricing import calculate_item_cost, calculate_itinerary_cost


def _fmt_time(total_minutes: int) -> str:
    h = (total_minutes // 60) % 24
    m = total_minutes % 60
    return f"{h:02d}:{m:02d}"


def build_schedule(
    req: TripRequest,
    destination_seq: List[str],
    stays_by_night: Dict[int, TravelCandidate],
    intercity_by_day: Dict[int, TravelCandidate],
    local_trans_by_day: Dict[int, TravelCandidate],
    activities_by_day: Dict[int, List[TravelCandidate]],
    meals_by_day: Dict[int, List[TravelCandidate]],
    *,
    variant: TripVariant,
    weather_by_dest: Optional[Dict[str, WeatherData]] = None,
    contingency_pct: float = 0.15,
    version: int = 1,
    session_id: Optional[str] = None,
) -> Itinerary:
    """Build a deterministic day-by-day Itinerary and independently compute all costs."""
    duration = len(destination_seq)
    days: List[ItineraryDay] = []
    all_cost_items: List[CostItem] = []

    for day_idx in range(1, duration + 1):
        dest = destination_seq[day_idx - 1]
        prev_dest = destination_seq[day_idx - 2] if day_idx > 1 else dest
        transfer = intercity_by_day.get(day_idx)
        is_transfer_day = transfer is not None
        items: List[ScheduledItem] = []
        day_costs: List[CostItem] = []

        stay_for_night = stays_by_night.get(day_idx)
        anchor_lat = stay_for_night.lat if stay_for_night else 9.9658
        anchor_lon = stay_for_night.lon if stay_for_night else 76.2421

        meals = meals_by_day.get(day_idx, [])
        breakfast = meals[0] if len(meals) > 0 else None
        lunch = meals[1] if len(meals) > 1 else (meals[0] if meals else None)
        dinner = meals[2] if len(meals) > 2 else (meals[-1] if meals else None)

        # 08:00 - 09:00 Breakfast in departure city (prev_dest on transfer days, dest otherwise)
        if breakfast:
            c_cost = calculate_item_cost(breakfast, req)
            day_costs.append(c_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-bfast",
                    candidate_id=breakfast.candidate_id,
                    category=breakfast.category,
                    title=breakfast.name,
                    destination=prev_dest if is_transfer_day else dest,
                    start_time="08:00",
                    end_time="09:00",
                    lat=breakfast.lat,
                    lon=breakfast.lon,
                    cost_item=c_cost,
                    explanation=f"Morning meal in {prev_dest if is_transfer_day else dest} prior to departure."
                    if is_transfer_day
                    else "Morning meal near stay.",
                )
            )

        cursor_min = 9 * 60 + 15  # 09:15

        # Intercity transfer if moving between destinations
        if transfer:
            dur = min(285, transfer.estimated_duration_min or 180)
            t_cost = calculate_item_cost(transfer, req)
            day_costs.append(t_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-ic",
                    candidate_id=transfer.candidate_id,
                    category=transfer.category,
                    title=transfer.name,
                    destination=dest,
                    start_time=_fmt_time(cursor_min),
                    end_time=_fmt_time(cursor_min + dur),
                    lat=transfer.lat,
                    lon=transfer.lon,
                    travel_duration_from_prev_min=dur,
                    route_method=transfer.estimation_method or "geographic_haversine_demo_estimate",
                    cost_item=t_cost,
                    explanation=f"Intercity transfer ({transfer.origin_destination}).",
                )
            )
            cursor_min += dur + 15

        # Local transport for intra-city movement (included on all days needing local transfers)
        local_tr = local_trans_by_day.get(day_idx)
        if local_tr:
            l_start_min = cursor_min if is_transfer_day else 9 * 60
            l_cost = calculate_item_cost(local_tr, req)
            day_costs.append(l_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-localtr",
                    candidate_id=local_tr.candidate_id,
                    category=local_tr.category,
                    title=local_tr.name,
                    destination=dest,
                    start_time=_fmt_time(l_start_min),
                    end_time=_fmt_time(l_start_min + 10),
                    lat=local_tr.lat,
                    lon=local_tr.lon,
                    cost_item=l_cost,
                    explanation=f"Local transport coverage in {dest}.",
                )
            )
            if is_transfer_day:
                cursor_min = l_start_min + 15

        # Order activities via nearest-neighbor heuristic
        day_acts = nearest_neighbor_order(anchor_lat, anchor_lon, activities_by_day.get(day_idx, []))
        prev_lat, prev_lon, prev_name = anchor_lat, anchor_lon, dest

        # Split activities around 13:00 lunch
        lunch_inserted = False
        lunch_start = max(12 * 60 + 30, cursor_min) if transfer else 13 * 60

        for a_idx, act in enumerate(day_acts):
            act_dur = min(180, act.estimated_duration_min or 90)
            route_est = estimate_geographic_route(prev_name, prev_lat, prev_lon, act.name, act.lat, act.lon)
            travel_min = route_est.duration_min

            if not lunch_inserted and lunch and (cursor_min + travel_min + act_dur > lunch_start or a_idx >= 1):
                l_start = max(cursor_min + 10, lunch_start)
                l_cost = calculate_item_cost(lunch, req)
                day_costs.append(l_cost)
                items.append(
                    ScheduledItem(
                        item_id=f"d{day_idx}-lunch",
                        candidate_id=lunch.candidate_id,
                        category=lunch.category,
                        title=lunch.name,
                        destination=dest,
                        start_time=_fmt_time(l_start),
                        end_time=_fmt_time(l_start + 60),
                        lat=lunch.lat,
                        lon=lunch.lon,
                        cost_item=l_cost,
                        explanation="Midday lunch and rest break.",
                    )
                )
                cursor_min = l_start + 75
                lunch_inserted = True

            start_m = cursor_min + travel_min
            end_m = start_m + act_dur
            if end_m > 19 * 60:
                break

            a_cost = calculate_item_cost(act, req)
            day_costs.append(a_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-act-{a_idx + 1}",
                    candidate_id=act.candidate_id,
                    category=act.category,
                    title=act.name,
                    destination=dest,
                    start_time=_fmt_time(start_m),
                    end_time=_fmt_time(end_m),
                    lat=act.lat,
                    lon=act.lon,
                    travel_duration_from_prev_min=travel_min,
                    route_method=route_est.method,
                    cost_item=a_cost,
                    explanation=f"Selected for {', '.join(act.interest_tags[:2]) or 'destination highlights'}.",
                )
            )
            cursor_min = end_m + 15
            prev_lat, prev_lon, prev_name = act.lat, act.lon, act.name

        if not lunch_inserted and lunch:
            l_start = max(13 * 60, cursor_min)
            l_cost = calculate_item_cost(lunch, req)
            day_costs.append(l_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-lunch",
                    candidate_id=lunch.candidate_id,
                    category=lunch.category,
                    title=lunch.name,
                    destination=dest,
                    start_time=_fmt_time(l_start),
                    end_time=_fmt_time(l_start + 60),
                    lat=lunch.lat,
                    lon=lunch.lon,
                    cost_item=l_cost,
                    explanation="Midday meal break.",
                )
            )
            cursor_min = l_start + 75

        # Dinner (19:30 - 20:30)
        if dinner:
            d_start = max(19 * 60 + 30, cursor_min)
            d_cost = calculate_item_cost(dinner, req)
            day_costs.append(d_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-dinner",
                    candidate_id=dinner.candidate_id,
                    category=dinner.category,
                    title=dinner.name,
                    destination=dest,
                    start_time=_fmt_time(d_start),
                    end_time=_fmt_time(d_start + 60),
                    lat=dinner.lat,
                    lon=dinner.lon,
                    cost_item=d_cost,
                    explanation="Evening dinner.",
                )
            )

        # Overnight stay (nights 1 .. duration - 1)
        if stay_for_night and day_idx < duration:
            s_cost = calculate_item_cost(stay_for_night, req, nights=1)
            day_costs.append(s_cost)
            items.append(
                ScheduledItem(
                    item_id=f"d{day_idx}-stay",
                    candidate_id=stay_for_night.candidate_id,
                    category=stay_for_night.category,
                    title=stay_for_night.name,
                    destination=dest,
                    start_time="21:00",
                    end_time="23:59",
                    lat=stay_for_night.lat,
                    lon=stay_for_night.lon,
                    cost_item=s_cost,
                    explanation=f"Overnight stay (night {day_idx} of {duration - 1}).",
                )
            )

        day_total = sum(c.subtotal_inr or 0 for c in day_costs)
        all_cost_items.extend(day_costs)

        weather_note = None
        if weather_by_dest and dest in weather_by_dest:
            w = weather_by_dest[dest]
            if w.advisory_note:
                weather_note = w.advisory_note
            elif w.available and w.current and w.current.temperature_2m is not None:
                weather_note = f"{w.current.temperature_2m}{w.current.temperature_unit}"

        days.append(
            ItineraryDay(
                day_number=day_idx,
                primary_destination=dest,
                weather_note=weather_note,
                items=items,
                day_total_inr=day_total,
            )
        )

    totals, contingency_inr, total_inr, remaining_inr, _ = calculate_itinerary_cost(
        all_cost_items,
        req.budget_inr,
        contingency_pct=contingency_pct,
    )

    return Itinerary(
        itinerary_id=f"itin-{variant.value}-{uuid.uuid4().hex[:8]}",
        version=version,
        session_id=session_id,
        variant=variant,
        trip_request=req,
        days=days,
        itemized_costs=all_cost_items,
        category_totals=totals,
        contingency_inr=contingency_inr,
        total_estimated_inr=total_inr,
        max_budget_inr=req.budget_inr,
        remaining_budget_inr=remaining_inr,
        validation_status=ValidationStatus.UNVALIDATED,
        within_budget=None,
        source_attribution=[
            "Curated Kerala demonstration dataset (illustrative INR estimates)",
            "Geographic route estimates (Haversine × road factor)",
        ],
    )
