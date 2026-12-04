from __future__ import annotations

import math
from typing import Dict, List, Sequence

from backend.schemas.memory import RouteEstimate
from backend.schemas.trip import TravelCandidate

EARTH_RADIUS_KM = 6371.0

ROAD_FACTORS: Dict[str, float] = {
    "urban": 1.25,
    "coastal": 1.25,
    "mountain": 1.45,
}

MODE_SPEEDS_KMH: Dict[str, Dict[str, float]] = {
    "private_cab": {"urban": 35.0, "coastal": 38.0, "mountain": 26.0},
    "private_suv": {"urban": 35.0, "coastal": 38.0, "mountain": 26.0},
    "auto_rickshaw": {"urban": 22.0, "coastal": 22.0, "mountain": 18.0},
    "public_bus": {"urban": 25.0, "coastal": 28.0, "mountain": 20.0},
    "train": {"urban": 48.0, "coastal": 48.0, "mountain": 35.0},
    "walking": {"urban": 4.0, "coastal": 4.0, "mountain": 3.5},
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in km between two WGS84 coordinates."""
    for name, lat, lon in (("origin", lat1, lon1), ("destination", lat2, lon2)):
        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
            raise ValueError(f"Invalid {name} coordinates: ({lat}, {lon})")

    if lat1 == lat2 and lon1 == lon2:
        return 0.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(EARTH_RADIUS_KM * c, 2)


def infer_region_terrain(destination_name: str) -> str:
    lowered = destination_name.lower()
    if "munnar" in lowered or "thekkady" in lowered:
        return "mountain"
    if "alleppey" in lowered or "alappuzha" in lowered or "marari" in lowered:
        return "coastal"
    return "urban"


def estimate_geographic_route(
    origin_name: str,
    origin_lat: float,
    origin_lon: float,
    destination_name: str,
    dest_lat: float,
    dest_lon: float,
    *,
    mode: str = "private_cab",
    terrain: str | None = None,
    road_factor_override: float | None = None,
) -> RouteEstimate:
    """Estimate road distance and duration using Haversine × road_factor."""
    straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
    resolved_terrain = terrain or (
        "mountain"
        if "mountain" in (infer_region_terrain(origin_name), infer_region_terrain(destination_name))
        else infer_region_terrain(destination_name)
    )
    road_factor = road_factor_override if road_factor_override is not None else ROAD_FACTORS.get(resolved_terrain, 1.25)
    road_km = round(straight_km * road_factor, 2)

    speed_map = MODE_SPEEDS_KMH.get(mode, MODE_SPEEDS_KMH["private_cab"])
    speed_kmh = speed_map.get(resolved_terrain, 30.0)
    duration_min = max(5, math.ceil((road_km / speed_kmh) * 60.0)) if road_km > 0 else 0

    return RouteEstimate(
        origin_name=origin_name,
        destination_name=destination_name,
        distance_km=road_km,
        duration_min=duration_min,
        method="estimated_geographic",
        encoded_polyline=None,
        note=(
            f"Estimated via Haversine ({straight_km} km) × {road_factor} road factor "
            f"at {speed_kmh} km/h ({mode}, {resolved_terrain}); not a verified road route."
        ),
    )


def nearest_neighbor_order(
    start_lat: float,
    start_lon: float,
    candidates: Sequence[TravelCandidate],
) -> List[TravelCandidate]:
    """Order candidates greedily by nearest-neighbor Haversine distance with ID tie-breaking."""
    remaining = sorted(candidates, key=lambda c: c.candidate_id)
    ordered: List[TravelCandidate] = []
    cur_lat, cur_lon = start_lat, start_lon

    while remaining:
        next_item = min(
            remaining,
            key=lambda c: (haversine_km(cur_lat, cur_lon, c.lat, c.lon), c.candidate_id),
        )
        ordered.append(next_item)
        remaining.remove(next_item)
        cur_lat, cur_lon = next_item.lat, next_item.lon

    return ordered


def plan_destination_sequence(
    duration_days: int,
    destination: str,
    departure_city: str | None = None,
) -> List[str]:
    """Return a geographically coherent day-by-day destination sequence for Kerala."""
    dest_lower = destination.strip().lower()
    if dest_lower in ("kochi", "fort kochi", "ernakulam"):
        return ["Kochi"] * duration_days
    if dest_lower == "munnar":
        return ["Munnar"] * duration_days
    if dest_lower in ("alleppey", "alappuzha"):
        return ["Alleppey"] * duration_days

    # Multi-destination Kerala circuit starting/ending at Kochi
    if duration_days == 1:
        return ["Kochi"]
    if duration_days == 2:
        return ["Kochi", "Alleppey"]
    if duration_days == 3:
        return ["Kochi", "Munnar", "Alleppey"]
    if duration_days == 4:
        return ["Kochi", "Munnar", "Munnar", "Alleppey"]

    # 5+ days: Kochi (1) -> Munnar (2..n-2) -> Alleppey (n-1) -> Kochi (n)
    munnar_days = max(1, duration_days - 3)
    seq = ["Kochi"] + (["Munnar"] * munnar_days) + ["Alleppey", "Kochi"]
    return seq[:duration_days]
