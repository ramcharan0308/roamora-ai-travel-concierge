# Roamora Test & Verification Plan

---

## 1. Backend Test Suite (`backend/tests/`)

| Test File | Scope | Key Assertions |
|---|---|---|
| `test_schemas.py` | Pydantic contracts | Validates `TripRequest`, `TravelCandidate`, `Itinerary`, `TripMemory`; rejects negative/malformed prices. |
| `test_budget_engine.py` | Deterministic budget solver | Integer INR math, party-size room/vehicle scaling, single 10–15% contingency (no double-counting), downgrade trade-offs, infeasible cap -> `StructuredPlanningFailure`, variant monotonicity (`budget <= balanced <= comfort`). |
| `test_feasibility_engine.py` | Feasibility & routing fallback | Daily pacing, companion limits, opening-hours conflicts, mobility/dietary exclusions, weather sensitivity, Haversine fallback clearly labelled `"estimated_geographic"`. |
| `test_mcp_integration.py` | FastMCP + MCP client | Server startup, 10-tool discovery, protocol-level `call_tool`, LangGraph `gather_candidates` invoking MCP, graceful tool failure handling. |
| `test_llm_factory.py` | LLM abstraction | Gemini/Groq config, content-block normalization, bounded retries/timeouts, fallback to deterministic planner when LLM unavailable. |
| `test_sessions_api.py` | DB persistence & isolation | Session CRUD, owner cookie isolation (`404` on cross-owner access), idempotent message persistence, variant switching, SSE event sequence. |
| `test_memory_summarization.py` | Context management | `CONTEXT_SOFT_LIMIT_TOKENS` trigger, retention of accepted/rejected decisions, recovery from invalid summary output. |
| `test_phase10_hardening.py` | Security, concurrency & SSE | CSRF origin checks, rate limiting (`429`), `Cache-Control: no-store`, stale lease recovery, `REQUEST_ID_CONFLICT`, concurrent `409 SESSION_BUSY`, incremental SSE events, prompt-injection & secret isolation. |

---

## 2. Frontend & E2E Verification (`frontend/`)

- **Static Checks:** `npx tsc --noEmit`, `npm run lint`, `npm run build` (standalone production build).
- **Playwright E2E Suite (`frontend/tests/`):**
  1. Landing page renders Roamora branding, editorial hero, and launches `/chat/[sessionId]`.
  2. Primary demo prompt: *"Plan a 5-day family trip to Kerala under ₹50,000"* -> clarification/assumptions -> SSE progress -> validated itinerary timeline, stays, transport, budget donut (`<= ₹50,000`), and day-colored Leaflet map markers.
  3. Variant switching (`budget` / `balanced` / `comfort`).
  4. Two conversational edits (e.g., *"Make day 3 more relaxed"*, *"Find a cheaper hotel"*) -> new itinerary version + updated budget delta.
  5. Second independent session isolation check.
  6. Responsive desktop (`1440x900`) and mobile (`390x844`) layout checks with `0` console errors and `0` failed requests.
  7. Graceful error/fallback state when external APIs fail.

---

## 3. Security & Secret Scan

- `npm audit --omit=dev` verified **0 production vulnerabilities** (`source-map-js` remediated via `npm audit fix`).
- Full Git history (19 commits, 339 blobs) and working-tree secret scan verified **0 secrets** and **0 tracked `.env`/`.db` files**.
- Automated via `.github/workflows/ci.yml` and verified with `docker compose up --build -d`.
