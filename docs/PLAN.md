# Roamora — Master Implementation Plan

**Product:** Roamora — Intelligent AI Travel Concierge (*Less planning. More exploring.*)  
**Target Repository:** `ramcharan0308/roamora-ai-travel-concierge`  
**Phase:** Phase 1 — Architecture and Planning (Approved Checkpoint Required Before Phase 2)

---

## 1. Verified Current Implementation (Baseline)

Direct inspection of the repository confirms:
- **Backend (`backend/`):**
  - `server.py`: `FastAPI(title="Roamora — Intelligent AI Travel Concierge")` + `FastMCP("Roamora")` with 6 `@mcp.tool()` functions; `GET /health`, `POST /api/plan_trip`, `POST /api/chat`.
  - `graph.py`: 6-node sequential `StateGraph` (`geocoder -> fetch_weather -> fetch_places -> calculate_route -> calculate_cost -> synthesizer -> END`) calling Python tool functions directly (not via MCP protocol).
  - `llm_factory.py`: `ChatGoogleGenerativeAI` with `gemini-3.5-flash-lite` default and `extract_text_content()` normalization.
  - `tools/`: `geocoding.py` (Geoapify), `weather.py` (Open-Meteo), `places.py` (Google Places New), `routing.py` (Google Routes `computeRoutes`), `costs.py` (`computeRouteMatrix`).
  - **Absent:** No SQLAlchemy models, no Alembic migrations, no session persistence, no SSE streaming, no deterministic budget solver, no feasibility engine, no unit test suite.
- **Frontend (`frontend/`):**
  - Next.js `16.4.6` (App Router, `output: "standalone"`), React `19.2.0`, TypeScript `5.x`, Tailwind CSS `4.x`, Leaflet `1.9.4`, Framer Motion `12.23.24`, Radix UI (`badge`, `button`, `card`, `scroll-area`, `separator`, `tabs`).
  - `app/api/[...path]/route.ts`: Runtime same-origin proxy to `BACKEND_INTERNAL_URL=http://backend:8000` (streams `upstream.body` without buffering).
  - `app/page.tsx`: Single-page search form + `ItineraryCards.tsx` / `ItineraryView.tsx` + `MapComponent.tsx` + `Chatbot.tsx`.
  - **Absent:** `/chat` and `/chat/[sessionId]` routes, session sidebar, variant switcher, budget analytics charts, editorial landing page.

### Diagnosed Open Issues
1. **Google Route Matrix (`403 PERMISSION_DENIED`):** Confirmed via live diagnostic: `routes.googleapis.com` returns `ACCESS_DENIED` on `computeRouteMatrix` for the current `GOOGLE_MAPS_API_KEY` even though `computeRoutes` succeeds. Solution: Add a clearly labelled Haversine + road-factor distance/time/cost fallback in `backend/tools/costs.py` and `backend/tools/routing.py` (never labelled as a verified road route).
2. **`WeatherCard.tsx` Schema Mismatch:** `weather.py` returns `weather.current.{temperature_2m, wind_speed_10m}`, whereas `WeatherCard.tsx` reads `weather.current_weather`. Fix in Phase 2/7.
3. **LangGraph Direct Imports vs. MCP Protocol:** `graph.py` bypasses `FastMCP`. Fix in Phase 4 via `langchain-mcp-adapters` / `fastmcp.Client` over Streamable HTTP or in-process/stdio transport.
4. **Transitive `source-map-js@1.2.1` (`GHSA-68fv-2mgg-jv7q`):** `npm ls source-map-js` confirms it is pulled in solely by `@tailwindcss/postcss@4.1.17` (`@tailwindcss/node` & `postcss`) at **build time**; not bundled into runtime client/server execution. Documented and monitored.
5. **No `.git` Directory:** Workspace has no `.git` yet. Will initialize cleanly after Phase 1 approval, following secret scan.

---

## 2. Components to Preserve vs. Modify vs. Introduce

| Category | Components |
|---|---|
| **Preserve** | `compose.yaml` structure, `backend/Dockerfile` (`python:3.11-slim`), `frontend/Dockerfile` (`node:24-alpine` standalone), `frontend/app/api/[...path]/route.ts` proxy, `backend/tools/{geocoding,weather,places,routing}.py` core API logic, existing shadcn/ui primitives. |
| **Modify** | `backend/llm_factory.py` (add Groq + fallbacks + structured output), `backend/tools/costs.py` (Haversine fallback), `backend/server.py` (session/SSE/variant routers + MCP lifespan), `backend/graph.py` (11-node conditional conversational graph), `frontend/app/page.tsx` (Roamora editorial landing), `frontend/components/WeatherCard.tsx` (fix `current` schema). |
| **Introduce** | `backend/schemas/` (Pydantic v2 contracts), `backend/data/kerala_catalog.py` (curated demo dataset), `backend/engines/{budget,feasibility}.py`, `backend/mcp_client.py`, `backend/db/` (SQLAlchemy + Alembic), `backend/services/{session,memory,streaming}.py`, `frontend/app/chat/{page.tsx,[sessionId]/page.tsx}`, `frontend/types/roamora.ts`, `frontend/components/{chat,dashboard,landing}/`, `backend/tests/`, `frontend/tests/`. |

---

## 3. Proposed File-Level Structure

```text
backend/
├── server.py                  # FastAPI app, routers, health, SSE, FastMCP mount/ref
├── graph.py                   # 11-node LangGraph StateGraph + conditional edges
├── llm_factory.py             # Gemini + Groq + deterministic fallback factory
├── mcp_client.py              # Genuine MCP client adapter for LangGraph
├── schemas/
│   ├── trip.py                # TripRequest, TravelCandidate, Itinerary, Variants
│   ├── memory.py              # TripMemory, ClarificationRequest, ItineraryEditRequest
│   └── events.py              # SSEEvent models & StructuredPlanningFailure
├── engines/
│   ├── budget.py              # Pure Python integer-INR solver & variant generator
│   └── feasibility.py         # Pacing, clustering, mobility, dietary, weather checks
├── data/
│   └── kerala_catalog.py      # Curated Kochi/Munnar/Alleppey/Thekkady dataset
├── db/
│   ├── database.py            # Async/sync SQLAlchemy engine (SQLite + PostgreSQL)
│   ├── models.py              # chat_sessions, chat_messages, itineraries
│   └── migrations/            # Alembic environment & revisions
├── services/
│   ├── session_service.py     # Anonymous signed-cookie ownership & CRUD
│   └── memory_service.py      # Token threshold & safe context summarization
├── tools/                     # Existing geocoding, weather, places, routing, costs + stays/transport
└── tests/                     # pytest unit, invariant, MCP, and API integration tests

frontend/
├── types/roamora.ts           # Synchronized TypeScript contracts matching Pydantic
├── lib/
│   ├── api.ts                 # Session, SSE stream consumer, variant selection client
│   └── useMCP.ts              # Preserved/updated hook if needed
├── app/
│   ├── page.tsx               # Editorial Roamora landing page
│   ├── chat/page.tsx          # New/redirect chat workspace
│   ├── chat/[sessionId]/page.tsx # 3-panel conversational travel workspace
│   └── api/[...path]/route.ts # Preserved same-origin streaming proxy
└── components/
    ├── landing/               # Hero, featured destinations, differentiators
    ├── chat/                  # Sidebar, message stream, clarification & edit chips
    └── dashboard/             # Overview, Timeline, Stays, Transport, Budget Donut, Map
```

---

## 4. Dependency Compatibility Plan

- **Backend additions (pinned after install verification):**
  - `sqlalchemy>=2.0,<2.1` + `aiosqlite` (local SQLite) + `psycopg[binary]` (PostgreSQL compatibility)
  - `alembic>=1.14,<2.0`
  - `langchain-groq` (Groq provider, e.g., `openai/gpt-oss-120b` / `llama-3.3-70b-versatile`)
  - `langchain-mcp-adapters` (or `fastmcp.Client` wrapper — verified in Phase 4)
  - `pytest`, `pytest-asyncio`, `respx` (testing)
- **Frontend additions (minimal):**
  - `recharts` (for Budget Details donut & category charts; already requested in Section 17)
  - Keep existing `lucide-react`, `framer-motion`, `leaflet`, `react-leaflet`, Tailwind v4, Radix UI.

---

## 5. Risks, Assumptions & Unresolved Questions

| Item | Type | Mitigation / Plan |
|---|---|---|
| Google Route Matrix `403` | Risk | Deterministic Haversine + road-factor fallback labelled `"estimated_geographic"`. |
| Gemini `504` / `503` spikes | Risk | Bounded timeouts + retries + Groq fallback + deterministic non-LLM fallback for supported scenarios. |
| Anonymous session isolation | Security | Server-generated HMAC-signed `HttpOnly` cookie (`roamora_owner`) scoping all session queries. |
| Kerala demonstration dataset | Assumption | Illustrative INR estimates clearly tagged `source_type="curated_fixture"` & `price_confidence="estimated"`. |
| Git initialization | Pending | Initialize `.git` after Phase 1 approval and secret scan; never push until Phase 12. |
