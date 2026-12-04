import os
from typing import Any, Dict, List

import httpx

from backend.planner.geography import estimate_geographic_route


def _geographic_route_fallback(locations: List[Dict[str, float]], reason: str) -> Dict[str, Any]:
    total_meters = 0
    total_sec = 0
    for idx in range(len(locations) - 1):
        est = estimate_geographic_route(
            f"Stop-{idx}",
            locations[idx]["lat"],
            locations[idx]["lon"],
            f"Stop-{idx + 1}",
            locations[idx + 1]["lat"],
            locations[idx + 1]["lon"],
        )
        total_meters += int(round(est.distance_km * 1000))
        total_sec += est.duration_min * 60
    return {
        "routes": [
            {
                "distanceMeters": total_meters,
                "duration": f"{total_sec}s",
                "method": "estimated_geographic",
            }
        ],
        "fallback_used": True,
        "diagnostic": reason,
    }


async def calculate_route(locations: List[Dict[str, float]]) -> Dict[str, Any]:
    """
    Optimize route for a list of locations using Google Routes API,
    with geographic Haversine fallback on missing key or API error.
    """
    if len(locations) < 2:
        return {}

    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        return _geographic_route_fallback(locations, "GOOGLE_MAPS_API_KEY not configured")

    url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    origin = locations[0]
    destination = locations[-1]
    intermediates = locations[1:-1]

    body = {
        "origin": {"location": {"latLng": {"latitude": origin["lat"], "longitude": origin["lon"]}}},
        "destination": {"location": {"latLng": {"latitude": destination["lat"], "longitude": destination["lon"]}}},
        "intermediates": [
            {"location": {"latLng": {"latitude": loc["lat"], "longitude": loc["lon"]}}}
            for loc in intermediates
        ],
        "travelMode": "DRIVE",
        "optimizeWaypointOrder": True,
        "routingPreference": "TRAFFIC_AWARE",
        "computeAlternativeRoutes": False,
    }
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.optimizedIntermediateWaypointIndex",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
            data["fallback_used"] = False
            return data
        except Exception as e:
            print(f"Google Routes error: {e}")
            return _geographic_route_fallback(locations, f"Google Routes error: {type(e).__name__}")
