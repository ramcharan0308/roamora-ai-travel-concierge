# Roamora System Architecture

## 1. High-Level Component Architecture

```mermaid
flowchart LR
    U["Browser (Desktop & Mobile)"] -->|Same-Origin HTTP / SSE| NJS["Next.js 16.4.6 Frontend (:3000)"]
    NJS -->|"Runtime Proxy (/api/*)"| API["FastAPI Backend (:8000)"]
    API --> SS["Session & Memory Service"]
    SS --> DB[("SQLite / PostgreSQL\n(SQLAlchemy + Alembic)")]
    API --> LG["LangGraph Conversational Planner"]
    LG --> LLM["LLM Factory\n(Gemini + Groq + Deterministic Fallback)"]
    LG --> VAL["Deterministic Budget & Feasibility Engines"]
    LG -->|"MCP Protocol"| MCPC["MCP Client"]
    MCPC <-->|"Streamable HTTP / In-Process MCP"| MCPS["FastMCP Server ('Roamora')"]
    MCPS --> TOOLS["Travel Tools & Curated Kerala Catalog\n(Geoapify, Open-Meteo, Google Places/Routes, Haversine)"]
```

---

## 2. LangGraph Conversational State Machine

```mermaid
stateDiagram-v2
    [*] --> parse_intent
    parse_intent --> clarify_requirements: missing_essentials
    parse_intent --> narrate: pure_question
    parse_intent --> gather_candidates: new_trip_or_edit_needs_data
    parse_intent --> propose_itinerary: edit_with_existing_candidates

    clarify_requirements --> update_memory: ask_user
    gather_candidates --> rank_candidates
    rank_candidates --> propose_itinerary
    propose_itinerary --> validate_itinerary

    validate_itinerary --> generate_variants: valid
    validate_itinerary --> repair_itinerary: invalid_and_retries_lt_2
    validate_itinerary --> fallback_plan: invalid_and_retries_gte_2

    repair_itinerary --> validate_itinerary
    fallback_plan --> generate_variants: feasible_fallback
    fallback_plan --> narrate: structured_infeasibility

    generate_variants --> narrate
    narrate --> update_memory
    update_memory --> [*]
```

### State Fields (`PlannerState`)
- `session_id`, `user_message`, `intent` (`new_trip | edit | question | clarify_reply | preference_change`)
- `memory: TripMemory`, `candidates: list[TravelCandidate]`, `ranked_candidates`
- `draft_itinerary: Itinerary | None`, `validation_result: FeasibilityResult | None`, `budget_result: BudgetValidationResult | None`
- `repair_attempts: int` (max `2`), `variants: dict[str, Itinerary]`, `failure: StructuredPlanningFailure | None`
- `assistant_reply: str`, `clarification: ClarificationRequest | None`

---

## 3. MCP Transport & Lifecycle

- **Existing State:** `FastMCP("Roamora")` is instantiated in `backend/server.py` with 6 `@mcp.tool()` tools.
- **Target Architecture (Phase 4):**
  1. Extend `FastMCP("Roamora")` with typed travel tools (`geocode`, `search_places`, `search_stays`, `search_restaurants`, `search_transport`, `get_weather`, `estimate_cost`, `calculate_route`, `check_budget`, `validate_itinerary`).
  2. Mount or run FastMCP Streamable HTTP ASGI app inside the backend lifecycle (e.g., `/mcp` on `backend:8000` for internal Docker/client use, or standalone `fastmcp run backend/server.py` over stdio for external MCP clients like Claude Desktop / Cursor).
  3. `backend/mcp_client.py` connects via `langchain-mcp-adapters` (or `fastmcp.Client`) so `gather_candidates` executes every tool call over the actual MCP protocol with timeouts, bounded retries, and explicit error propagation.
  4. Authoritative enforcement: `validate_itinerary` and `budget.py` always execute deterministically inside the backend before any itinerary is persisted or returned.

---

## 4. Budget & Feasibility Engine Design

- **Integer INR Math:** All amounts stored and summed in integer rupees (`int`), rounding fractional per-night/tax shares deterministically (`round_half_up` or ceiling for safety margin).
- **Party-Aware Costing:**
  - Accommodation: `rooms_needed * nights * room_rate_inr` (where `rooms_needed = ceil((adults + 0.5*children_over_5 + seniors) / max_occupancy)`).
  - Transport: Per-vehicle (`cab/sedan/innova`) vs. per-person (`bus/train/ferry`).
  - Meals & Activities: Adult + child pricing rules where defined.
- **Contingency:** Configurable `10%–15%` safety margin (`default 12%`) applied once to subtotal; never double-counted.
- **Trade-Off & Variant Solver:** Produces `budget`, `balanced`, and `comfort` variants. Any variant exceeding `user_budget_inr` is either downgraded (cheaper stay / shared transport / fewer paid activities) or marked `available=False` with `StructuredPlanningFailure` alternatives.
