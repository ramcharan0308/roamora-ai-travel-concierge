from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from .tools import (
    tool_calculate_route,
    tool_check_budget,
    tool_estimate_cost,
    tool_estimate_matrix_legacy,
    tool_geocode,
    tool_get_weather,
    tool_search_places,
    tool_search_restaurants,
    tool_search_stays,
    tool_search_transport,
    tool_validate_itinerary,
)

mcp = FastMCP("Roamora")


@mcp.custom_route("/health", methods=["GET"])
async def mcp_health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "healthy", "service": "roamora-mcp", "tools": 10})


@mcp.tool()
async def geocode(location_query: str, destination_context: Optional[str] = None) -> Dict[str, Any]:
    """Geocode a destination or place name into normalized coordinates with provenance."""
    return await tool_geocode(location_query, destination_context)


@mcp.tool()
async def search_places(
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
    """Search validated activity and attraction candidates for a destination."""
    return await tool_search_places(
        destination=destination,
        category=category,
        interests=interests,
        lat=lat,
        lon=lon,
        radius_m=radius_m,
        limit=limit,
        wheelchair_accessible=wheelchair_accessible,
        max_walking_intensity=max_walking_intensity,
    )


@mcp.tool()
async def search_stays(
    destination: str,
    travelers: int = 2,
    check_in: Optional[str] = None,
    check_out: Optional[str] = None,
    accommodation_preferences: Optional[List[str]] = None,
    max_price_inr: Optional[int] = None,
    wheelchair_accessible: Optional[bool] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    """Search validated accommodation candidates with occupancy and illustrative pricing."""
    return await tool_search_stays(
        destination=destination,
        travelers=travelers,
        check_in=check_in,
        check_out=check_out,
        accommodation_preferences=accommodation_preferences,
        max_price_inr=max_price_inr,
        wheelchair_accessible=wheelchair_accessible,
        limit=limit,
    )


@mcp.tool()
async def search_restaurants(
    destination: str,
    meal_type: Optional[str] = None,
    dietary_restrictions: Optional[List[str]] = None,
    max_price_inr: Optional[int] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    """Search dining candidates filtered by meal type and dietary attributes."""
    return await tool_search_restaurants(
        destination=destination,
        meal_type=meal_type,
        dietary_restrictions=dietary_restrictions,
        max_price_inr=max_price_inr,
        lat=lat,
        lon=lon,
        limit=limit,
    )


@mcp.tool()
async def search_transport(
    origin: str,
    destination: str,
    travelers: int = 2,
    transport_preferences: Optional[List[str]] = None,
    travel_date: Optional[str] = None,
    max_price_inr: Optional[int] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    """Search intercity or local transport candidates with capacity and geographic estimates."""
    return await tool_search_transport(
        origin=origin,
        destination=destination,
        travelers=travelers,
        transport_preferences=transport_preferences,
        travel_date=travel_date,
        max_price_inr=max_price_inr,
        limit=limit,
    )


@mcp.tool()
async def get_weather(
    destination: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    travel_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Get normalized weather forecast or explicit unavailable status."""
    return await tool_get_weather(destination=destination, lat=lat, lon=lon, travel_date=travel_date)


@mcp.tool()
async def calculate_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    waypoints: Optional[List[Dict[str, float]]] = None,
    mode: str = "private_cab",
) -> Dict[str, Any]:
    """Calculate road route or geographic Haversine fallback estimate."""
    return await tool_calculate_route(
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        waypoints=waypoints,
        mode=mode,
    )


@mcp.tool()
async def estimate_cost(
    candidate_id: str,
    quantity: int = 1,
    adults: int = 2,
    children: int = 0,
    seniors: int = 0,
    nights: int = 1,
) -> Dict[str, Any]:
    """Deterministically calculate integer INR cost for an authoritative candidate ID."""
    return await tool_estimate_cost(
        candidate_id=candidate_id,
        quantity=quantity,
        adults=adults,
        children=children,
        seniors=seniors,
        nights=nights,
    )


@mcp.tool()
async def check_budget(
    itinerary_dict: Dict[str, Any],
    trip_request_dict: Dict[str, Any],
    contingency_bps: int = 1500,
) -> Dict[str, Any]:
    """Independently recalculate and validate an itinerary against TripRequest budget."""
    return await tool_check_budget(
        itinerary_dict=itinerary_dict,
        trip_request_dict=trip_request_dict,
        contingency_bps=contingency_bps,
    )


@mcp.tool()
async def validate_itinerary(
    itinerary_dict: Dict[str, Any],
    trip_request_dict: Dict[str, Any],
    weather_by_dest: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run authoritative budget and feasibility validation on a proposed itinerary."""
    return await tool_validate_itinerary(
        itinerary_dict=itinerary_dict,
        trip_request_dict=trip_request_dict,
        weather_by_dest=weather_by_dest,
    )


@mcp.tool()
async def estimate_route_matrix(origins: List[Dict[str, float]], destinations: List[Dict[str, float]]) -> Dict[str, Any]:
    """Estimate travel matrix using Google Routes Matrix with HTTP 403 geographic fallback."""
    return await tool_estimate_matrix_legacy(origins, destinations)


http_app = mcp.http_app(path="/mcp", transport="streamable-http", stateless_http=True)
