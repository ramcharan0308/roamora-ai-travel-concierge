import os
from typing import Any, Dict, List

import httpx

from backend.planner.geography import estimate_geographic_route

# In-process circuit breaker when Google Route Matrix returns 403 PERMISSION_DENIED
_ROUTE_MATRIX_DENIED = False


def reset_route_matrix_circuit_breaker() -> None:
    global _ROUTE_MATRIX_DENIED
    _ROUTE_MATRIX_DENIED = False


def _geographic_matrix_fallback(origins: List[Dict], destinations: List[Dict], reason: str) -> Dict[str, Any]:
    entries = []
    for o_idx, orig in enumerate(origins):
        for d_idx, dest in enumerate(destinations):
            est = estimate_geographic_route(
                f"Origin-{o_idx}",
                orig["lat"],
                orig["lon"],
                f"Dest-{d_idx}",
                dest["lat"],
                dest["lon"],
            )
            entries.append(
                {
                    "originIndex": o_idx,
                    "destinationIndex": d_idx,
                    "distanceMeters": int(round(est.distance_km * 1000)),
                    "duration": f"{est.duration_min * 60}s",
                    "method": est.method,
                    "note": est.note,
                }
            )
    return {
        "matrix": entries,
        "fallback_used": True,
        "method": "estimated_geographic",
        "diagnostic": reason,
    }


async def estimate_travel_costs(origins: List[Dict], destinations: List[Dict]) -> Dict[str, Any]:
    """
    Calculate travel times and distances using Google Routes API (computeRouteMatrix),
    falling back to Haversine geographic estimation on missing key, timeout, or 403.
    """
    global _ROUTE_MATRIX_DENIED
    if not origins or not destinations:
        return {}

    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        return _geographic_matrix_fallback(origins, destinations, "GOOGLE_MAPS_API_KEY not configured")

    if _ROUTE_MATRIX_DENIED:
        return _geographic_matrix_fallback(
            origins, destinations, "Route Matrix previously returned 403 PERMISSION_DENIED; using geographic fallback."
        )

    url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
    body = {
        "origins": [
            {"waypoint": {"location": {"latLng": {"latitude": loc["lat"], "longitude": loc["lon"]}}}}
            for loc in origins
        ],
        "destinations": [
            {"waypoint": {"location": {"latLng": {"latitude": loc["lat"], "longitude": loc["lon"]}}}}
            for loc in destinations
        ],
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
    }
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,duration,distanceMeters,status,condition",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.post(url, headers=headers, json=body)
            if response.status_code == 403:
                _ROUTE_MATRIX_DENIED = True
                return _geographic_matrix_fallback(
                    origins, destinations, "Route Matrix returned HTTP 403 PERMISSION_DENIED"
                )
            response.raise_for_status()
            return {"matrix": response.json(), "fallback_used": False, "method": "verified_google_routes"}
        except Exception as e:
            return _geographic_matrix_fallback(origins, destinations, f"Route Matrix error: {type(e).__name__}")
