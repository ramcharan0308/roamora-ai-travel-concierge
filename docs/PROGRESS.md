# Project Progress Log

**Project:** Roamora — Intelligent AI Travel Concierge (*Less planning. More exploring.*)  
**Target Repository:** `ramcharan0308/roamora-ai-travel-concierge`

---

## Completed Milestones

### Phase 0 — Repository Audit, Dockerization, Hardening & Rebranding
- Audited backend, frontend, env variables, and LangGraph/FastMCP/API integrations (`docs/BASELINE_AUDIT.md`).
- Containerized backend (`python:3.11-slim`) and frontend (`node:24-alpine` standalone) with non-root users, health checks, and same-origin `/api/*` Next.js proxy (`compose.yaml`, `docs/DOCKER_SETUP.md`).
- Upgraded Next.js to `16.4.6`, pinned backend dependencies (`opentelemetry-api==1.45.3`), fixed `gemini-3.5-flash-lite` list-block response handling, and rebranded product to **Roamora** (`docs/DEPENDENCY_REPORT.md`, `docs/BASELINE_REPORT.md`).
- Verified live APIs (`GOOGLE_API_KEY`, `GEOAPIFY_KEY`, `GOOGLE_MAPS_API_KEY` Places/Routes, `OPEN_METEO`), Playwright E2E flow, and `fastmcp.Client` protocol invocation.

### Phase 1 — Architecture & Planning *(Current Checkpoint)*
- Diagnosed Google Route Matrix `403 PERMISSION_DENIED` (`ACCESS_DENIED` on `routes.googleapis.com` for `computeRouteMatrix`).
- Traced `source-map-js@1.2.1` (`GHSA-68fv-2mgg-jv7q`) to `@tailwindcss/postcss@4.1.17` (build-time CSS tooling only).
- Created planning suite:
  - `docs/PLAN.md`
  - `docs/REQUIREMENTS_MATRIX.md`
  - `docs/ARCHITECTURE.md`
  - `docs/API_CONTRACTS.md`
  - `docs/DATABASE_DESIGN.md`
  - `docs/DESIGN_SYSTEM.md`
  - `docs/TEST_PLAN.md`
  - `docs/IMPLEMENTATION_PHASES.md`

---

### Phase 2 — Structured Schemas & Travel Data *(Complete)*
- Initialized local Git repository (`main` baseline `c0c02e3`) and `feat/structured-travel-data` branch after clean secret scan.
- Implemented Pydantic v2 contracts in `backend/schemas/` (`TripRequest`, `TravelCandidate`, `Itinerary`, `TripMemory`, `WeatherData`, `SSEEvent`, etc.).
- Built curated Kerala dataset (`backend/data/kerala_catalog.py`: 93 validated candidates across Kochi, Munnar, Alleppey) and 8 offline test scenarios (`backend/data/scenarios.py`).
- Synchronized TypeScript contracts (`frontend/types/roamora.ts`) and fixed `WeatherCard.tsx` + `backend/tools/weather.py` schema mismatch.
- Added `pytest==8.3.5` and `pytest-asyncio==0.25.3` to `backend/requirements.txt`; 12/12 `pytest` tests, `tsc --noEmit`, Docker build, and Playwright `WeatherCard` regression passed.

---

### Phase 3 — Deterministic Budget & Feasibility Engine *(Complete)*
- Merged Phase 2 (`feat/structured-travel-data`) into `main` (`80b17eb`) and created `feat/budget-feasibility-engine`.
- Implemented pure-Python deterministic engine in `backend/planner/` (`pricing.py`, `budget.py`, `geography.py`, `ranking.py`, `feasibility.py`, `scheduler.py`, `solver.py`, `variants.py`, `demo.py`).
- Added HTTP `403` circuit-breaker + Haversine geographic fallback in `backend/tools/costs.py` and `backend/tools/routing.py`.
- Verified `family_kerala_50k` (`₹46,805` balanced total, `₹3,195` remaining), `infeasible_budget` (`BUDGET_INFEASIBLE`), and all 43 `pytest` tests (`43 passed in 1.70s`).
- Created `docs/BUDGET_ENGINE.md`, `docs/FEASIBILITY_ENGINE.md`, `docs/PHASE_3_REPORT.md`, and `docs/demo_kerala_50k.json`.

---

## Next Phase (Awaiting Human Approval)
- **Phase 4 — MCP Tools and Protocol Integration** (Extend `FastMCP("Roamora")` with typed travel tools, genuine MCP client in `backend/mcp_client.py`, and protocol integration tests).
