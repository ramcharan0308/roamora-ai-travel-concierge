from __future__ import annotations

import asyncio
from datetime import date
import os
from typing import Any, Dict, List, Optional

from backend.data.kerala_catalog import filter_candidates, load_kerala_catalog
from backend.planner.budget import validate_budget
from backend.planner.feasibility import validate_feasibility
from backend.planner.geography import estimate_geographic_route
from backend.planner.pricing import calculate_item_cost
from backend.schemas.memory import FeasibilityResult
from backend.schemas.trip import (
    AvailabilityStatus,
    CandidateCategory,
    CompanionSuitability,
    DataProvenance,
    DietaryAttribute,
    Itinerary,
    PriceConfidence,
    PricingUnit,
    TravelCandidate,
    TripRequest,
    WalkingIntensity,
)
from backend.tools.costs import estimate_travel_costs
from backend.tools.geocoding import get_coordinates
from backend.tools.places import search_attractions as live_search_attractions
from backend.tools.places import search_restaurants as live_search_restaurants
from backend.tools.routing import calculate_route as live_calculate_route
from backend.tools.weather import get_weather_forecast, normalize_weather

SUPPORTED_KERALA_DESTINATIONS: Dict[str, tuple[float, float, str]] = {
    "kerala": (9.9658, 76.2421, "Kochi, Kerala, India"),
    "kochi": (9.9658, 76.2421, "Kochi, Kerala, India"),
    "fort kochi": (9.9668, 76.2430, "Fort Kochi, Kerala, India"),
    "ernakulam": (9.9816, 76.2999, "Ernakulam, Kochi, Kerala, India"),
    "munnar": (10.0889, 77.0595, "Munnar, Kerala, India"),
    "alleppey": (9.4981, 76.3388, "Alleppey (Alappuzha), Kerala, India"),
    "alappuzha": (9.4981, 76.3388, "Alappuzha, Kerala, India"),
}


def get_travel_data_mode() -> str:
    mode = os.getenv("TRAVEL_DATA_MODE", "auto").strip().lower()
    return mode if mode in ("live", "fixture", "auto") else "auto"


def _sanitize_text(text: Optional[str], max_len: int = 300) -> str:
    if not text:
        return ""
    cleaned = " ".join(str(text).split())
    return cleaned[:max_len]


def _companion_from_count(travelers: int) -> Optional[CompanionSuitability]:
    if travelers <= 1:
        return CompanionSuitability.SOLO
    if travelers == 2:
        return CompanionSuitability.COUPLE
    return CompanionSuitability.FAMILY_WITH_KIDS


async def tool_geocode(location_query: str, destination_context: Optional[str] = None) -> Dict[str, Any]:
    query = _sanitize_text(location_query, 120)
    if not query:
        return {"ok": False, "error": "location_query cannot be empty"}

    mode = get_travel_data_mode()
    key = query.lower()

    if mode != "live" and key in SUPPORTED_KERALA_DESTINATIONS:
        lat, lon, formatted = SUPPORTED_KERALA_DESTINATIONS[key]
        return {
            "ok": True,
            "normalized_location": formatted,
            "lat": lat,
            "lon": lon,
            "source": DataProvenance.CURATED_DEMONSTRATION.value,
            "confidence": "fixture",
            "fallback_used": False,
        }

    if mode == "fixture":
        return {
            "ok": False,
            "error": f"Location '{query}' is not in offline curated fixture destinations.",
            "source": DataProvenance.CURATED_DEMONSTRATION.value,
        }

    try:
        search_text = f"{query}, {destination_context}" if destination_context else query
        coords = await asyncio.wait_for(get_coordinates(search_text), timeout=10.0)
        if coords:
            return {
                "ok": True,
                "normalized_location": coords.get("formatted", query),
                "lat": coords["lat"],
                "lon": coords["lon"],
                "source": DataProvenance.LIVE_API.value,
                "confidence": "verified",
                "fallback_used": False,
            }
    except Exception as e:
        if mode == "auto" and key in SUPPORTED_KERALA_DESTINATIONS:
            lat, lon, formatted = SUPPORTED_KERALA_DESTINATIONS[key]
            return {
                "ok": True,
                "normalized_location": formatted,
                "lat": lat,
                "lon": lon,
                "source": DataProvenance.CURATED_DEMONSTRATION.value,
                "confidence": "fixture",
                "fallback_used": True,
                "diagnostic": f"Live geocoding fallback ({type(e).__name__})",
            }
        return {"ok": False, "error": f"Geocoding failed: {type(e).__name__}"}

    if mode == "auto" and key in SUPPORTED_KERALA_DESTINATIONS:
        lat, lon, formatted = SUPPORTED_KERALA_DESTINATIONS[key]
        return {
            "ok": True,
            "normalized_location": formatted,
            "lat": lat,
            "lon": lon,
            "source": DataProvenance.CURATED_DEMONSTRATION.value,
            "confidence": "fixture",
            "fallback_used": True,
        }

    return {"ok": False, "error": f"No coordinates found for '{query}'."}


async def tool_search_places(
    destination: str,
    category: Optional[str] = None,
    interests: Optional[List[str]] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    radius_m: int = 5000,
    limit: int = 10,
    wheelchair_accessible: Optional[bool] = None,
    max_walking_intensity: Optional[str] = None,
) -> Dict[str, Any]:
    dest = _sanitize_text(destination, 80)
    capped_limit = max(1, min(limit, 20))
    mode = get_travel_data_mode()

    if not dest and (lat is None or lon is None):
        return {"ok": False, "candidates": [], "error": "destination or coordinates required"}

    # Use curated Kerala fixtures when in fixture mode or when destination is in Kerala catalog
    walk_enum = WalkingIntensity(max_walking_intensity) if max_walking_intensity in ("low", "moderate", "high") else None
    cat_enum = CandidateCategory.ACTIVITY if category in (None, "activity", "attraction") else None

    if mode in ("fixture", "auto") and dest.lower() in SUPPORTED_KERALA_DESTINATIONS:
        dest_filter = None if dest.lower() == "kerala" else dest
        items = filter_candidates(
            destination=dest_filter,
            category=cat_enum,
            interests=interests,
            wheelchair_accessible=wheelchair_accessible,
            max_walking_intensity=walk_enum,
        )[:capped_limit]
        if items:
            return {
                "ok": True,
                "candidates": [c.model_dump(mode="json") for c in items],
                "source": DataProvenance.CURATED_DEMONSTRATION.value,
                "fallback_used": False,
            }

    if mode == "fixture":
        return {"ok": False, "candidates": [], "error": f"No fixture places available for '{dest}'."}

    # Live Google Places API
    if lat is None or lon is None:
        geo = await tool_geocode(dest)
        if not geo.get("ok"):
            return {"ok": False, "candidates": [], "error": geo.get("error", "Geocoding failed")}
        lat, lon = geo["lat"], geo["lon"]

    try:
        raw_places = await asyncio.wait_for(
            live_search_attractions(lat, lon, limit=min(capped_limit, 10), query_context=dest),
            timeout=12.0,
        )
        candidates: List[dict] = []
        for idx, p in enumerate(raw_places[:capped_limit]):
            if p.get("lat") is None or p.get("lon") is None:
                continue
            cand = TravelCandidate(
                candidate_id=f"live-act-{idx + 1}",
                category=CandidateCategory.ACTIVITY,
                name=_sanitize_text(p.get("name") or f"Attraction {idx + 1}", 140),
                destination=dest or "Unknown",
                region=dest or "Live API",
                description=_sanitize_text(p.get("address") or "Live Google Places attraction", 300),
                lat=float(p["lat"]),
                lon=float(p["lon"]),
                estimated_price_inr=None,
                pricing_unit=PricingUnit.UNKNOWN,
                price_confidence=PriceConfidence.UNKNOWN,
                provenance=DataProvenance.LIVE_API,
                availability_status=AvailabilityStatus.UNKNOWN,
                interest_tags=[_sanitize_text(t, 40) for t in (p.get("categories") or ["sightseeing"])],
            )
            candidates.append(cand.model_dump(mode="json"))
        return {
            "ok": True,
            "candidates": candidates,
            "source": DataProvenance.LIVE_API.value,
            "fallback_used": False,
        }
    except Exception as e:
        return {"ok": False, "candidates": [], "error": f"Places search failed: {type(e).__name__}"}


async def tool_search_stays(
    destination: str,
    travelers: int = 2,
    check_in: Optional[str] = None,
    check_out: Optional[str] = None,
    accommodation_preferences: Optional[List[str]] = None,
    max_price_inr: Optional[int] = None,
    wheelchair_accessible: Optional[bool] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    dest = _sanitize_text(destination, 80)
    capped_limit = max(1, min(limit, 20))
    dest_filter = None if dest.lower() == "kerala" else dest

    items = filter_candidates(
        destination=dest_filter,
        category=CandidateCategory.ACCOMMODATION,
        max_price_inr=max_price_inr,
        interests=accommodation_preferences,
        companion=_companion_from_count(travelers),
        wheelchair_accessible=wheelchair_accessible,
    )
    if not items and dest_filter is not None:
        # Relax companion tag if strict couple/solo tag omitted, keep wheelchair filter
        items = filter_candidates(
            destination=dest_filter,
            category=CandidateCategory.ACCOMMODATION,
            max_price_inr=max_price_inr,
            wheelchair_accessible=wheelchair_accessible,
        )
    if not items:
        return {
            "ok": False,
            "candidates": [],
            "error": f"No curated stays available for '{dest}' matching constraints.",
        }
    return {
        "ok": True,
        "candidates": [c.model_dump(mode="json") for c in items[:capped_limit]],
        "source": DataProvenance.CURATED_DEMONSTRATION.value,
        "availability_note": "Illustrative demonstration profiles only; live hotel inventory is not queried.",
    }


async def tool_search_restaurants(
    destination: str,
    meal_type: Optional[str] = None,
    dietary_restrictions: Optional[List[str]] = None,
    max_price_inr: Optional[int] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    dest = _sanitize_text(destination, 80)
    capped_limit = max(1, min(limit, 20))
    mode = get_travel_data_mode()

    diet_enum = None
    if dietary_restrictions:
        low = [d.lower() for d in dietary_restrictions]
        if "vegetarian" in low or "veg" in low:
            diet_enum = DietaryAttribute.VEGETARIAN_AVAILABLE
        elif "vegan" in low:
            diet_enum = DietaryAttribute.VEGAN_AVAILABLE

    if mode in ("fixture", "auto") and dest.lower() in SUPPORTED_KERALA_DESTINATIONS:
        dest_filter = None if dest.lower() == "kerala" else dest
        items = filter_candidates(
            destination=dest_filter,
            category=CandidateCategory.DINING,
            max_price_inr=max_price_inr,
            dietary=diet_enum,
            meal_type=meal_type,
        )[:capped_limit]
        if items:
            return {
                "ok": True,
                "candidates": [c.model_dump(mode="json") for c in items],
                "source": DataProvenance.CURATED_DEMONSTRATION.value,
                "fallback_used": False,
            }

    if mode == "fixture":
        return {"ok": False, "candidates": [], "error": f"No fixture restaurants available for '{dest}'."}

    if lat is None or lon is None:
        geo = await tool_geocode(dest)
        if not geo.get("ok"):
            return {"ok": False, "candidates": [], "error": geo.get("error", "Geocoding failed")}
        lat, lon = geo["lat"], geo["lon"]

    try:
        raw_rests = await asyncio.wait_for(live_search_restaurants(lat, lon), timeout=12.0)
        candidates: List[dict] = []
        for idx, r in enumerate(raw_rests[:capped_limit]):
            if r.get("lat") is None or r.get("lon") is None:
                continue
            cand = TravelCandidate(
                candidate_id=f"live-dine-{idx + 1}",
                category=CandidateCategory.DINING,
                name=_sanitize_text(r.get("name") or f"Restaurant {idx + 1}", 140),
                destination=dest or "Unknown",
                region=dest or "Live API",
                description=_sanitize_text(r.get("address") or "Live Google Places restaurant", 300),
                lat=float(r["lat"]),
                lon=float(r["lon"]),
                estimated_price_inr=None,
                pricing_unit=PricingUnit.UNKNOWN,
                price_confidence=PriceConfidence.UNKNOWN,
                provenance=DataProvenance.LIVE_API,
                availability_status=AvailabilityStatus.UNKNOWN,
            )
            candidates.append(cand.model_dump(mode="json"))
        return {
            "ok": True,
            "candidates": candidates,
            "source": DataProvenance.LIVE_API.value,
            "fallback_used": False,
        }
    except Exception as e:
        return {"ok": False, "candidates": [], "error": f"Restaurant search failed: {type(e).__name__}"}


async def tool_search_transport(
    origin: str,
    destination: str,
    travelers: int = 2,
    transport_preferences: Optional[List[str]] = None,
    travel_date: Optional[str] = None,
    max_price_inr: Optional[int] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    orig = _sanitize_text(origin, 80)
    dest = _sanitize_text(destination, 80)
    capped_limit = max(1, min(limit, 20))

    catalog = load_kerala_catalog()
    matches: List[TravelCandidate] = []
    for c in catalog:
        if c.category not in (CandidateCategory.INTERCITY_TRANSPORT, CandidateCategory.LOCAL_TRANSPORT):
            continue
        if max_price_inr is not None and (c.estimated_price_inr is None or c.estimated_price_inr > max_price_inr):
            continue
        od = (c.origin_destination or "").lower()
        if orig.lower() == dest.lower():
            if c.category == CandidateCategory.LOCAL_TRANSPORT and c.destination.lower() == dest.lower():
                matches.append(c)
        else:
            if f"{orig.lower()} -> {dest.lower()}" == od:
                matches.append(c)

    if transport_preferences:
        prefs = {p.lower() for p in transport_preferences}
        pref_matches = [m for m in matches if (m.transport_mode or "").lower() in prefs]
        if pref_matches:
            matches = pref_matches

    if not matches:
        return {
            "ok": False,
            "candidates": [],
            "error": f"No transport candidates found for '{orig}' -> '{dest}'.",
        }
    return {
        "ok": True,
        "candidates": [c.model_dump(mode="json") for c in matches[:capped_limit]],
        "source": DataProvenance.GEOGRAPHIC_ESTIMATE.value,
    }


async def tool_get_weather(
    destination: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    travel_date: Optional[str] = None,
) -> Dict[str, Any]:
    mode = get_travel_data_mode()
    parsed_date: Optional[date] = None
    if travel_date:
        try:
            parsed_date = date.fromisoformat(travel_date)
        except ValueError:
            return {"available": False, "error": f"Invalid travel_date '{travel_date}'; expected YYYY-MM-DD."}

    if mode == "fixture":
        return normalize_weather(None, start_date=parsed_date).model_dump(mode="json")

    if lat is None or lon is None:
        if not destination:
            return normalize_weather(None, start_date=parsed_date).model_dump(mode="json")
        geo = await tool_geocode(destination)
        if not geo.get("ok"):
            return normalize_weather(None, start_date=parsed_date).model_dump(mode="json")
        lat, lon = geo["lat"], geo["lon"]

    try:
        raw = await asyncio.wait_for(get_weather_forecast(float(lat), float(lon)), timeout=10.0)
        norm = normalize_weather(raw, start_date=parsed_date)
        payload = norm.model_dump(mode="json")
        payload["raw"] = raw
        return payload
    except Exception as e:
        return normalize_weather({"error": type(e).__name__}, start_date=parsed_date).model_dump(mode="json")


async def tool_calculate_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    waypoints: Optional[List[Dict[str, float]]] = None,
    mode: str = "private_cab",
) -> Dict[str, Any]:
    for val_lat, val_lon in [(origin_lat, origin_lon), (dest_lat, dest_lon)]:
        if not (-90.0 <= val_lat <= 90.0) or not (-180.0 <= val_lon <= 180.0):
            return {"ok": False, "error": "Coordinates out of valid WGS84 range."}

    data_mode = get_travel_data_mode()
    locs = [{"lat": origin_lat, "lon": origin_lon}]
    if waypoints:
        locs.extend(waypoints[:10])
    locs.append({"lat": dest_lat, "lon": dest_lon})

    if data_mode == "fixture":
        est = estimate_geographic_route("Origin", origin_lat, origin_lon, "Destination", dest_lat, dest_lon, mode=mode)
        return {
            "ok": True,
            "distance_km": est.distance_km,
            "duration_min": est.duration_min,
            "encoded_polyline": None,
            "method": est.method,
            "source": DataProvenance.GEOGRAPHIC_ESTIMATE.value,
            "fallback_used": True,
            "raw_routes": {
                "routes": [{"distanceMeters": int(est.distance_km * 1000), "duration": f"{est.duration_min * 60}s"}],
                "fallback_used": True,
            },
        }

    res = await live_calculate_route(locs)
    routes = res.get("routes") or []
    if not routes:
        est = estimate_geographic_route("Origin", origin_lat, origin_lon, "Destination", dest_lat, dest_lon, mode=mode)
        return {
            "ok": True,
            "distance_km": est.distance_km,
            "duration_min": est.duration_min,
            "encoded_polyline": None,
            "method": est.method,
            "source": DataProvenance.GEOGRAPHIC_ESTIMATE.value,
            "fallback_used": True,
            "raw_routes": res,
        }

    r0 = routes[0]
    dist_km = round((r0.get("distanceMeters") or 0) / 1000.0, 2)
    dur_str = str(r0.get("duration") or "0s").rstrip("s")
    dur_min = int(round(float(dur_str) / 60.0)) if dur_str.replace(".", "", 1).isdigit() else 0
    is_fallback = bool(res.get("fallback_used", False))
    return {
        "ok": True,
        "distance_km": dist_km,
        "duration_min": dur_min,
        "encoded_polyline": (r0.get("polyline") or {}).get("encodedPolyline"),
        "method": "estimated_geographic" if is_fallback else "verified_google_routes",
        "source": DataProvenance.GEOGRAPHIC_ESTIMATE.value if is_fallback else DataProvenance.LIVE_API.value,
        "fallback_used": is_fallback,
        "raw_routes": res,
    }


async def tool_estimate_cost(
    candidate_id: str,
    quantity: int = 1,
    adults: int = 2,
    children: int = 0,
    seniors: int = 0,
    nights: int = 1,
) -> Dict[str, Any]:
    catalog = {c.candidate_id: c for c in load_kerala_catalog()}
    if candidate_id not in catalog:
        return {"ok": False, "error": f"Unknown candidate_id '{candidate_id}'."}

    cand = catalog[candidate_id]
    req = TripRequest(destination=cand.destination, adults=adults, children=children, seniors=seniors, duration_days=max(1, nights + 1))
    qty_override = quantity if quantity > 1 else None
    cost_item = calculate_item_cost(cand, req, nights=max(1, nights), quantity_override=qty_override)
    return {"ok": True, **cost_item.model_dump(mode="json")}


async def tool_check_budget(
    itinerary_dict: Dict[str, Any],
    trip_request_dict: Dict[str, Any],
    contingency_bps: int = 1500,
) -> Dict[str, Any]:
    try:
        req = TripRequest(**trip_request_dict)
        itin = Itinerary(**itinerary_dict)
    except Exception as e:
        return {"ok": False, "within_budget": False, "error": f"Invalid schema: {e}"}

    catalog = {c.candidate_id: c for c in load_kerala_catalog()}
    # Authoritatively re-resolve every candidate price from catalog; reject unknown/tampered IDs
    rebuilt_costs = []
    for item in itin.itemized_costs:
        if item.candidate_id not in catalog:
            return {
                "ok": False,
                "within_budget": False,
                "violations": [f"Untrusted or unknown candidate_id '{item.candidate_id}' rejected."],
            }
        cand = catalog[item.candidate_id]
        rebuilt_costs.append(calculate_item_cost(cand, req, nights=1))

    authoritative_itin = itin.model_copy(update={"itemized_costs": rebuilt_costs, "max_budget_inr": req.budget_inr})
    res = validate_budget(authoritative_itin, contingency_pct=contingency_bps / 10000.0)
    return {"ok": True, **res.model_dump(mode="json")}


async def tool_validate_itinerary(
    itinerary_dict: Dict[str, Any],
    trip_request_dict: Dict[str, Any],
    weather_by_dest: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    budget_res = await tool_check_budget(itinerary_dict, trip_request_dict)
    if not budget_res.get("ok"):
        return {
            "ok": False,
            "valid": False,
            "budget": budget_res,
            "feasibility": FeasibilityResult(feasible=False, errors=budget_res.get("violations", [])).model_dump(mode="json"),
            "suggested_repairs": ["Use only validated catalog candidate_ids."],
        }

    itin = Itinerary(**itinerary_dict)
    catalog = {c.candidate_id: c for c in load_kerala_catalog()}
    feas_res = validate_feasibility(itin, catalog_by_id=catalog)

    valid = bool(budget_res["within_budget"] and feas_res.feasible)
    repairs: List[str] = []
    if not budget_res["within_budget"]:
        repairs.append("Downgrade accommodation/transport tier or swap paid activities for free options.")
    if not feas_res.feasible:
        repairs.append("Resolve scheduling overlaps, location continuity, or companion policy violations.")

    return {
        "ok": True,
        "valid": valid,
        "budget": budget_res,
        "feasibility": feas_res.model_dump(mode="json"),
        "suggested_repairs": repairs,
    }


async def tool_estimate_matrix_legacy(origins: List[Dict[str, float]], destinations: List[Dict[str, float]]) -> Dict[str, Any]:
    """Helper used by legacy graph cost_node via MCP."""
    if get_travel_data_mode() == "fixture":
        from backend.tools.costs import _geographic_matrix_fallback
        return _geographic_matrix_fallback(origins, destinations, "TRAVEL_DATA_MODE=fixture")
    return await estimate_travel_costs(origins, destinations)
