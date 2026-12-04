# Roamora Conversational LangGraph Planner (`backend/conversational_graph.py`)

**Status:** Implemented & Verified (Phase 5)  
**Programmatic Entrypoint:** `async def process_travel_message(request: ConversationTurnInput) -> ConversationTurnResult`

---

## 1. Architecture & 11-Node State Machine

1. `parse_intent` — Extracts `IntentType` + `TripRequest` updates (supporting `₹50,000`, `50k`, `50 thousand`, `0.5 lakh`, `1 lakh`) and merges into `TripMemory` without erasing unrelated fields.
2. `clarify_requirements` — Detects missing essentials (`destination`, `duration_days`, `party_size`, `budget_inr`, `budget_scope`) and terminates cleanly with `ClarificationRequest`.
3. `gather_candidates` — Calls `RoamoraMCPClient` (`search_stays`, `search_places`, `search_restaurants`, `search_transport`, `get_weather`) over Streamable HTTP to build the authoritative `retrieved_candidates` pool.
4. `rank_candidates` — Filters `memory.rejected_candidates` + hard constraints and ranks within the retrieved MCP pool.
5. `propose_itinerary` — Applies targeted edits or calls `LLMCandidateProposal` (constrained strictly to retrieved `candidate_id`s; never trusts LLM prices/coordinates), then builds an `Itinerary` via `build_schedule()`.
6. `validate_itinerary` — Rejects any unreturned/unknown `candidate_id` and runs `validate_budget()` + `validate_feasibility()`.
7. `repair_itinerary` — Bounded repair loop (`MAX_REPAIR_ATTEMPTS = 2`).
8. `fallback_plan` — Runs deterministic `solve_itinerary(..., catalog_override=ranked)` over the retrieved pool, or emits `StructuredPlanningFailure`.
9. `generate_variants` — Independently solves and validates `BUDGET`, `BALANCED`, and `COMFORT`.
10. `narrate` — Answers `ASK_ITINERARY_QUESTION` directly without regenerating, handles `SELECT_VARIANT`, and formats grounded summaries from validated totals.
11. `update_memory` — Updates `TripMemory` (`accepted_decisions`, `rejected_candidates`, `constraints`, `last_itinerary_ref`, `version`).
