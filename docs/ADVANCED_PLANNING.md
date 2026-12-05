# Advanced Planning — Roamora Phase 9

## 1. Conversational Edit Preservation & Root-Cause Fix
- **Root Cause of Phase 8 `₹47,196 → ₹49,243` Regression:** When Groq classified *"Make day 3 more relaxed."* as `UPDATE_PREFERENCES` with `pace="relaxed"` instead of `EDIT_ITINERARY` (`edit_type="relax_day"`), `propose_itinerary_node` skipped `_apply_targeted_edit` and regenerated all 5 days from scratch — overwriting the cheaper hotel (`₹10,600 → ₹12,100`) and altering dining. Even when `edit_type="relax_day"` was set, leaking `parsed.pace = "relaxed"` into `TripRequest` caused feasibility checks on other days to trigger full repair regeneration.
- **Fix (`backend/conversational_graph.py`):**
  - Enforced deterministic `IntentType.EDIT_ITINERARY` + `edit_type` normalization when `current_itinerary` exists and the user requests a targeted edit (`cheaper_hotel`, `relax_day`, `avoid_candidate`).
  - Prevented `"relax_day"` from overwriting trip-wide `req.pace`.
  - Sorted `acts_by_day[td]` by `walking_intensity` (`low` first) and trimmed to 1 activity while keeping all stays, transport, dining, and unrelated days identical.
- **Verified Result:** `v1` **₹48,921** → `v2` cheaper hotel **₹47,196** → `v3` relaxed day 3 **₹46,506** with `"Accepted accommodation selections preserved"`.

## 2. Structured Itinerary Change Summaries
- Extended `EditSummary` (`backend/schemas/conversation.py`) with `previous_version`, `updated_version`, `affected_days`, `category_deltas_inr`, `changed_items`, and `preserved_decisions`, computed deterministically in `validate_itinerary_node` and streamed in `SSEEventType.DONE` (`backend/services/chat_service.py`) to render `ChangeSummaryCard.tsx`.

## 3. Weather-Adaptive & Companion-Aware Planning
- **Weather (`backend/planner/solver.py`):** When `weather_by_dest` reports an available, in-horizon forecast with `precipitation_probability_max >= 60%` (or `precipitation >= 2.0mm`), `solve_itinerary` prioritizes non-weather-sensitive / indoor activities (`not a.weather_sensitive`) unless `must_visit` overrides, while `feasibility.py` emits weather conflict warnings.
- **Companions (`backend/planner/feasibility.py`, `ranking.py`):** Verified pacing, `walking_intensity`, room/vehicle scaling, and dietary filtering across solo, couple, family, senior, mobility-constrained, and vegetarian scenarios.

## 4. Planning Latency Optimization
- Parallelized independent MCP tool calls per destination (`search_stays`, `search_places`, `search_restaurants`, `search_transport`, `get_weather`) and intercity legs in `gather_candidates_node` via `asyncio.gather(...)` (bounded by `RoamoraMCPClient` semaphore). Observed deterministic 5-day Kerala planning latency: **1,427.4 ms** total (`gather_candidates: 1,331 ms`, `propose_itinerary: 31 ms`, `generate_variants: 43 ms`, `18` MCP calls).
