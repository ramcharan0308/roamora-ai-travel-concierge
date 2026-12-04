import httpx
import os
from typing import List, Dict, Any

async def estimate_travel_costs(origins: List[Dict], destinations: List[Dict]) -> Dict[str, Any]:
    """
    Calculate travel times and distances using Google Routes API (computeRouteMatrix).
    Replaces the legacy Google Distance Matrix REST API.
    """
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key or not origins or not destinations:
        return {}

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

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            return {"matrix": response.json()}
        except Exception as e:
            print(f"Routes Matrix error: {e}")
            return {}
