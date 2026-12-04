# Roamora MCP Tool Catalog (`backend/mcp_server/tools.py`)

All tools enforce Pydantic validation, input/result limits, bounded timeouts, and sanitized error responses.

| Tool Name | Purpose | Key Inputs | Key Outputs | Data Source |
|---|---|---|---|---|
| `geocode` | Geocode place to WGS84 | `location_query`, `destination_context?` | `normalized_location`, `lat`, `lon`, `source`, `confidence` | Geoapify / Kerala fixture |
| `search_places` | Find activities/attractions | `destination`, `interests?`, `limit<=20`, `wheelchair_accessible?` | `candidates[]` (`TravelCandidate`) | Kerala catalog / Google Places New |
| `search_stays` | Find accommodations | `destination`, `travelers`, `max_price_inr?`, `wheelchair_accessible?` | `candidates[]` (`TravelCandidate`, illustrative) | Kerala catalog |
| `search_restaurants` | Find dining options | `destination`, `meal_type?`, `dietary_restrictions?`, `limit<=20` | `candidates[]` (`TravelCandidate`) | Kerala catalog / Google Places New |
| `search_transport` | Find intercity/local transport | `origin`, `destination`, `travelers`, `transport_preferences?` | `candidates[]` (`TravelCandidate`) | Kerala catalog (`geographic_estimate`) |
| `get_weather` | Normalized weather forecast | `destination?`, `lat?`, `lon?`, `travel_date?` | `WeatherData` (`available`, `current`, `daily`, `within_forecast_horizon`) | Open-Meteo / unavailable in `fixture` |
| `calculate_route` | Road route or geographic fallback | `origin_lat`, `origin_lon`, `dest_lat`, `dest_lon`, `waypoints?`, `mode` | `distance_km`, `duration_min`, `encoded_polyline?`, `method`, `fallback_used` | Google Routes / Haversine fallback |
| `estimate_cost` | Authoritative item cost | `candidate_id`, `quantity`, `adults`, `children`, `seniors`, `nights` | `unit_price_inr`, `quantity`, `subtotal_inr`, `pricing_unit`, `assumptions` | Deterministic `pricing.py` |
| `check_budget` | Authoritative budget check | `itinerary_dict`, `trip_request_dict`, `contingency_bps=1500` | `BudgetValidationResult` (rejects unknown IDs, recalculates tampered prices) | Deterministic `budget.py` |
| `validate_itinerary` | Full budget + feasibility check | `itinerary_dict`, `trip_request_dict`, `weather_by_dest?` | `valid`, `budget`, `feasibility`, `suggested_repairs` | Deterministic `budget.py` + `feasibility.py` |
| `estimate_route_matrix` | Matrix distances/durations | `origins[]`, `destinations[]` | `matrix[]`, `fallback_used`, `method` | Google Route Matrix / Haversine `403` fallback |
