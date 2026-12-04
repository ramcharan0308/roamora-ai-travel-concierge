# Roamora Travel Feasibility Engine (`backend/planner/`)

**Status:** Implemented & Verified (Phase 3)  
**Modules:** `geography.py`, `feasibility.py`, `scheduler.py`, `tools/costs.py`, `tools/routing.py`

---

## 1. Scheduling & Validation Rules (`scheduler.py`, `feasibility.py`)

Every generated `Itinerary` is independently checked by `validate_feasibility()`:
1. **Time Ordering & Non-Overlap:** All items satisfy `start_time < end_time`; daytime items (`category != accommodation`) are strictly non-overlapping. Overnight `accommodation` items are tracked per-night (`1 .. duration - 1`) without conflicting with daytime activities.
2. **Companion Pacing Policies (`COMPANION_POLICIES`):**
   - `solo`: max 5 activities/day, 360 min travel/day, high walking allowed, >= 2 meals/day.
   - `couple`: max 4 activities/day, 330 min travel/day, high walking allowed, >= 2 meals/day.
   - `family_with_kids`: max 3 activities/day, 300 min travel/day, high walking disallowed, >= 3 meals/day.
   - `seniors`: max 3 activities/day, 300 min travel/day, high walking disallowed, >= 3 meals/day.
   - `mobility_limited`: max 2 activities/day, 300 min travel/day, high walking disallowed, >= 2 meals/day.
3. **Mandatory Coverage & Exclusions:** Verifies overnight stays on nights `1 .. duration - 1`, daily meals, `must_visit` inclusion, and `excluded_places` absence.
4. **Mobility & Dietary:** Enforces `wheelchair_accessible is True` (never treating `None` as accessible) and required `DietaryAttribute`s.

---

## 2. Geographic Clustering & Sequencing (`geography.py`)

- **Destination Sequencing (`plan_destination_sequence`):** Maps multi-day Kerala circuits coherently (e.g., 5 days -> `["Kochi", "Munnar", "Munnar", "Alleppey", "Kochi"]`) so distant regions are not mixed on the same day.
- **Intra-Day Ordering (`nearest_neighbor_order`):** Orders daily activities greedily by Haversine distance from the day's stay anchor with `candidate_id` tie-breaking. *(Heuristic ordering, not claimed as TSP-optimal.)*

---

## 3. Route Matrix 403 & Geographic Fallback (`tools/costs.py`, `tools/routing.py`)

- **Formula:** `road_km = haversine_km * road_factor` (`1.25` urban/coastal, `1.45` mountain/Munnar); `duration_min = max(5, ceil((road_km / mode_speed_kmh) * 60))`.
- **Attribution:** Always tagged `method = "estimated_geographic"` with an explicit note that it is not a verified road route.
- **403 Circuit Breaker:** When Google Route Matrix returns HTTP `403 PERMISSION_DENIED`, `backend/tools/costs.py` trips `_ROUTE_MATRIX_DENIED = True` so subsequent calls immediately return the geographic fallback without hammering the denied endpoint.

---

## 4. Weather Integration (`validate_feasibility`)

- Evaluates `weather_sensitive` activities against `WeatherData`:
  - Adds a warning when `precipitation_probability_max >= 60%` or `weather_code >= 51`.
  - Adds an explicit horizon warning when `within_forecast_horizon == False` (never inventing forecasts beyond Open-Meteo's 3-day window).
