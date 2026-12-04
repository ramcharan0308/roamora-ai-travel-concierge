from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from backend.planner.geography import haversine_km
from backend.schemas.memory import FeasibilityResult, WeatherData
from backend.schemas.trip import (
    CandidateCategory,
    Itinerary,
    ScheduledItem,
    TravelCandidate,
    TravelPace,
    TripRequest,
    WalkingIntensity,
)


@dataclass(frozen=True)
class CompanionPacingPolicy:
    max_activities_per_day: int
    max_daily_travel_min: int
    allow_high_walking: bool
    min_meals_per_day: int


COMPANION_POLICIES: Dict[str, CompanionPacingPolicy] = {
    "solo": CompanionPacingPolicy(max_activities_per_day=5, max_daily_travel_min=360, allow_high_walking=True, min_meals_per_day=2),
    "couple": CompanionPacingPolicy(max_activities_per_day=4, max_daily_travel_min=330, allow_high_walking=True, min_meals_per_day=2),
    "family_with_kids": CompanionPacingPolicy(max_activities_per_day=3, max_daily_travel_min=300, allow_high_walking=False, min_meals_per_day=3),
    "seniors": CompanionPacingPolicy(max_activities_per_day=3, max_daily_travel_min=300, allow_high_walking=False, min_meals_per_day=3),
    "mobility_limited": CompanionPacingPolicy(max_activities_per_day=2, max_daily_travel_min=300, allow_high_walking=False, min_meals_per_day=2),
    "group": CompanionPacingPolicy(max_activities_per_day=4, max_daily_travel_min=330, allow_high_walking=True, min_meals_per_day=2),
}


def get_pacing_policy(req: TripRequest) -> CompanionPacingPolicy:
    if req.mobility_requirements:
        base = COMPANION_POLICIES["mobility_limited"]
    elif req.seniors > 0:
        base = COMPANION_POLICIES["seniors"]
    elif req.children > 0:
        base = COMPANION_POLICIES["family_with_kids"]
    elif (req.adults or 1) == 1:
        base = COMPANION_POLICIES["solo"]
    elif (req.adults or 1) == 2:
        base = COMPANION_POLICIES["couple"]
    else:
        base = COMPANION_POLICIES["group"]

    if req.pace == TravelPace.RELAXED:
        return CompanionPacingPolicy(
            max_activities_per_day=max(2, min(base.max_activities_per_day, 2)),
            max_daily_travel_min=base.max_daily_travel_min,
            allow_high_walking=base.allow_high_walking,
            min_meals_per_day=base.min_meals_per_day,
        )
    if req.pace == TravelPace.PACKED and not req.mobility_requirements and req.seniors == 0:
        return CompanionPacingPolicy(
            max_activities_per_day=max(base.max_activities_per_day, 4),
            max_daily_travel_min=max(base.max_daily_travel_min, 360),
            allow_high_walking=True,
            min_meals_per_day=base.min_meals_per_day,
        )
    return base


def _to_minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def validate_feasibility(
    itinerary: Itinerary,
    *,
    catalog_by_id: Optional[Dict[str, TravelCandidate]] = None,
    weather_by_dest: Optional[Dict[str, WeatherData]] = None,
) -> FeasibilityResult:
    """Run deterministic scheduling, companion, mobility, dietary, and weather checks."""
    req = itinerary.trip_request
    policy = get_pacing_policy(req)
    errors: List[str] = []
    warnings: List[str] = []
    checked_rules = [
        "time_ordering_and_non_overlap",
        "chronological_location_continuity",
        "local_transport_completeness",
        "companion_activity_and_travel_limits",
        "overnight_accommodation_coverage",
        "daily_meal_coverage",
        "mobility_dietary_and_exclusions",
        "weather_sensitivity_check",
    ]

    duration = req.duration_days or len(itinerary.days)
    if len(itinerary.days) != duration:
        errors.append(f"Itinerary has {len(itinerary.days)} days, expected {duration}.")

    excluded = {e.strip().lower() for e in req.excluded_places}
    mobility = {m.strip().lower() for m in req.mobility_requirements}
    need_wheelchair = "wheelchair_accessible" in mobility or "wheelchair" in mobility
    need_low_walk = "low_walking" in mobility or "limited_mobility" in mobility

    scheduled_names_lower: List[str] = []
    scheduled_ids: List[str] = []
    expected_city = itinerary.days[0].primary_destination if itinerary.days else None

    for day in itinerary.days:
        daytime_items: List[ScheduledItem] = []
        activities_count = 0
        meals_count = 0
        stays_count = 0
        local_trans_count = 0
        daily_travel_min = 0

        # Chronological location continuity & local transport completeness
        sorted_all = sorted(day.items, key=lambda x: (_to_minutes(x.start_time), _to_minutes(x.end_time)))
        current_city = expected_city or day.primary_destination
        day_coords: List[tuple[float, float]] = []

        for item in sorted_all:
            if item.category == CandidateCategory.INTERCITY_TRANSPORT:
                current_city = day.primary_destination
            elif item.destination.lower() != current_city.lower():
                errors.append(
                    f"Day {day.day_number}: Location continuity violation — '{item.title}' is in {item.destination}, "
                    f"but traveler is in {current_city} at {item.start_time}."
                )
            if item.category != CandidateCategory.INTERCITY_TRANSPORT:
                day_coords.append((item.lat, item.lon))

        expected_city = day.primary_destination

        for item in day.items:
            scheduled_names_lower.append(item.title.lower())
            scheduled_ids.append(item.candidate_id)

            start_m = _to_minutes(item.start_time)
            end_m = _to_minutes(item.end_time)
            if start_m >= end_m:
                errors.append(f"Day {day.day_number}: '{item.title}' start_time ({item.start_time}) >= end_time ({item.end_time}).")

            if item.candidate_id.lower() in excluded or any(ex in item.title.lower() for ex in excluded if ex):
                errors.append(f"Day {day.day_number}: Excluded place '{item.title}' appears in schedule.")

            if item.category == CandidateCategory.ACCOMMODATION:
                stays_count += 1
            else:
                daytime_items.append(item)

            if item.category == CandidateCategory.ACTIVITY:
                activities_count += 1
            elif item.category == CandidateCategory.DINING:
                meals_count += 1
            elif item.category == CandidateCategory.LOCAL_TRANSPORT:
                local_trans_count += 1

            if item.travel_duration_from_prev_min:
                daily_travel_min += item.travel_duration_from_prev_min

            if catalog_by_id and item.candidate_id in catalog_by_id:
                cand = catalog_by_id[item.candidate_id]
                if need_wheelchair and item.category in (
                    CandidateCategory.ACCOMMODATION,
                    CandidateCategory.ACTIVITY,
                    CandidateCategory.DINING,
                ):
                    if cand.wheelchair_accessible is not True:
                        errors.append(f"Day {day.day_number}: '{item.title}' is not confirmed wheelchair accessible.")
                if (need_low_walk or not policy.allow_high_walking) and cand.walking_intensity == WalkingIntensity.HIGH:
                    errors.append(f"Day {day.day_number}: '{item.title}' has HIGH walking intensity exceeding companion policy.")

                # Weather sensitivity check
                if weather_by_dest and cand.weather_sensitive:
                    w = weather_by_dest.get(day.primary_destination)
                    if w:
                        if not w.within_forecast_horizon:
                            warnings.append(
                                f"Day {day.day_number} ({day.primary_destination}): Forecast outside {w.forecast_horizon_days}-day horizon for outdoor '{item.title}'."
                            )
                        elif w.available:
                            rain_high = any((d.precipitation_probability_max or 0) >= 60 for d in w.daily)
                            wet_code = (w.current.weather_code or 0) >= 51 if w.current else False
                            if rain_high or wet_code:
                                warnings.append(
                                    f"Day {day.day_number}: Rain risk detected for weather-sensitive '{item.title}'; consider indoor backup."
                                )

        # Check daytime non-overlap
        daytime_sorted = sorted(daytime_items, key=lambda x: (_to_minutes(x.start_time), _to_minutes(x.end_time)))
        for idx in range(len(daytime_sorted) - 1):
            cur = daytime_sorted[idx]
            nxt = daytime_sorted[idx + 1]
            if _to_minutes(cur.end_time) > _to_minutes(nxt.start_time):
                errors.append(
                    f"Day {day.day_number}: Overlap between '{cur.title}' ({cur.start_time}-{cur.end_time}) "
                    f"and '{nxt.title}' ({nxt.start_time}-{nxt.end_time})."
                )

        if activities_count > policy.max_activities_per_day:
            errors.append(
                f"Day {day.day_number}: {activities_count} activities exceeds companion limit ({policy.max_activities_per_day})."
            )
        if meals_count < policy.min_meals_per_day:
            errors.append(
                f"Day {day.day_number}: Only {meals_count} meal(s) scheduled; minimum {policy.min_meals_per_day} required."
            )
        if daily_travel_min > policy.max_daily_travel_min:
            errors.append(
                f"Day {day.day_number}: Travel duration {daily_travel_min} min exceeds limit ({policy.max_daily_travel_min} min)."
            )
        if day.day_number < duration and stays_count == 0:
            errors.append(f"Day {day.day_number}: Missing overnight accommodation for night {day.day_number}.")

        # Local transport completeness: if intra-day stops span > 1.5 km, local transport must be present
        max_span_km = 0.0
        for i in range(len(day_coords)):
            for j in range(i + 1, len(day_coords)):
                d_km = haversine_km(day_coords[i][0], day_coords[i][1], day_coords[j][0], day_coords[j][1])
                if d_km > max_span_km:
                    max_span_km = d_km
        if max_span_km > 1.5 and local_trans_count == 0:
            errors.append(
                f"Day {day.day_number}: Intra-day stops span {max_span_km:.1f} km (>1.5 km) without local transport."
            )
        if local_trans_count > 1:
            errors.append(f"Day {day.day_number}: Duplicate local transport items ({local_trans_count}) detected.")

    for mv in req.must_visit:
        mv_low = mv.strip().lower()
        if not any(mv_low in n or mv_low == cid.lower() for n, cid in zip(scheduled_names_lower, scheduled_ids)):
            errors.append(f"Mandatory must-visit location '{mv}' is missing from itinerary.")

    return FeasibilityResult(
        feasible=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        checked_rules=checked_rules,
    )
