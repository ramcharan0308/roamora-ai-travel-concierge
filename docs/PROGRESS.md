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

### Phase 4 — MCP Tools and Protocol Integration *(Complete)*
- Completed Phase 3 corrective checkpoint (`816e5bb`: chronological location continuity, local transport completeness, integer bps contingency, defensible infeasibility bounds) and merged into `main` (`36a50b8`).
- Implemented independent `roamora-mcp` Streamable HTTP service (`backend/mcp_server/`) with 10 typed travel/validation tools + `estimate_route_matrix` and `TRAVEL_DATA_MODE=auto|live|fixture`.
- Implemented `RoamoraMCPClient` (`backend/mcp_client.py`) and wired `backend/graph.py` retrieval nodes across the MCP protocol boundary.
- Updated `compose.yaml` with `roamora-mcp`, `roamora-backend`, and `roamora-frontend` (all healthy).
- Verified 48/48 `pytest` tests (`48 passed in 2.86s`), `backend.mcp_demo`, Playwright E2E regression, and MCP restart recovery.
- Created `docs/MCP_ARCHITECTURE.md`, `docs/MCP_TOOLS.md`, `docs/PHASE_4_REPORT.md`, and `docs/demo_mcp_trace.json`.

---

### Phase 5 — LangChain Providers & Conversational LangGraph *(Complete)*
- Isolated LLM credentials from `roamora-mcp` via `backend/.env.mcp` (`1fe5016`) and merged Phase 4 into `main` (`5f29524`).
- Added `langchain-groq==1.2.1` + `groq==1.7.0` (`pip check` clean) and verified live `.with_structured_output()` on Groq (`openai/gpt-oss-120b`) and Gemini (`gemini-3.5-flash-lite`).
- Implemented `ProviderController` (`backend/llm_factory.py`), conversational schemas (`backend/schemas/conversation.py`), 11-node conditional `conversational_graph.py` with MCP candidate grounding, and `backend/conversation_demo.py`.
- Verified 62/62 `pytest` tests, 6-turn deterministic & live Groq Kerala demos, `tsc --noEmit`, 3-container Docker health, and Playwright E2E regression.
- Created `docs/LLM_PROVIDERS.md`, `docs/CONVERSATIONAL_PLANNER.md`, `docs/PHASE_5_REPORT.md`, and `docs/demo_conversation_trace.json`.

---

### Phase 6 — Persistent Chat Sessions, Database, SSE Streaming & Context Summarization *(Complete)*
- Added async SQLAlchemy (`sqlalchemy==2.0.58`, `aiosqlite==0.22.1`, `greenlet==3.5.6`) and Alembic (`alembic==1.20.1`) with SQLite WAL/FK pragmas and named Docker volume `roamora_db_data:/app/data` on `roamora-backend` (`backend/db/`, `backend/migrations/`, `compose.yaml`).
- Implemented HMAC-SHA256 signed `HttpOnly` `roamora_owner` cookie ownership, CSRF origin verification, idempotent `client_request_id` turns, and concurrent turn locking (`backend/services/session_ownership.py`, `backend/services/chat_service.py`).
- Implemented constraint-preserving context summarization (`backend/services/context_manager.py`) and `/api/chat/sessions*` REST + SSE endpoints (`backend/api/chat_sessions.py`).
- Updated `frontend/app/api/[...path]/route.ts` for unbuffered SSE streaming and cookie/origin forwarding, and added `frontend/lib/chatApi.ts`.
- Verified 68/68 `pytest` tests (`pip check` clean), `tsc --noEmit`, Playwright E2E regression, `persistence_demo` through `http://frontend:3000` (`docs/demo_persistence_trace.json`), backend restart survival, and live Groq SSE streaming.
- Created `docs/PERSISTENCE_ARCHITECTURE.md`, `docs/SSE_STREAMING.md`, `docs/CONTEXT_MANAGEMENT.md`, `docs/PHASE_6_REPORT.md`, and `docs/demo_persistence_trace.json`.

---

### Phase 7 — Premium UI Foundation, Design System & Landing Page *(Complete)*
- Merged Phase 6 into `main` (`0d7584d`) and created branch `feat/premium-ui-foundation`.
- Conducted UI/UX research (`docs/UI_RESEARCH.md`), established Contemporary Travel Editorial tokens (`#122F29`, `#164E43`, `#F6F4EE`, `#C97652`, `#DCE8DC`, `#172522`), self-hosted `Fraunces` + `Plus Jakarta Sans` + `JetBrains Mono`, and authored original Roamora SVG mark/wordmark/favicon (`docs/DESIGN_SYSTEM.md`).
- Generated & optimized Kerala destination assets (`docs/ASSET_PROVENANCE.md`) and built shared shadcn-compatible UI primitives (`frontend/components/ui/*`, `shared/*`).
- Built modular landing page (`/`), preserved `/legacy`, and implemented minimal working `/chat` & `/chat/[sessionId]` routes connected to real session CRUD and SSE streaming (`docs/FRONTEND_ARCHITECTURE.md`, `docs/PHASE_7_REPORT.md`).
- Verified `npx tsc --noEmit`, ESLint on all Phase 7 files, `next build`, 3 healthy Docker services, 68/68 backend `pytest` tests, and Playwright E2E + responsive screenshots across 320px–1920px (`CONSOLE_ERRORS: []`, `FAILED_REQUESTS: []`).

---

### Phase 8 — Complete Conversational AI Workspace & Interactive Travel Dashboard *(Complete)*
- Merged Phase 7 into `main` (`9bee7ca`) and created branch `feat/conversational-travel-workspace`.
- Upgraded `/chat` new-trip hub and `frontend/lib/chatApi.ts` SSE parser (`parseSSEBlock`, partial-chunk decoding, `ApiHttpError`, ambiguous stream recovery) + pure `frontend/lib/workspaceHelpers.ts`.
- Implemented complete 3-panel desktop & responsive mobile workspace on `/chat/[sessionId]` (`WorkspaceHeader`, collapsible `SessionSidebar`, keyboard/mouse-resizable `ConversationPanel`, `PlanningProgress`, `TravelDashboardPanel` with Overview, Itinerary, Stays, Transport, SVG Budget Donut, Variants, Leaflet Map, and `HistoryDialog`).
- Verified 6/6 frontend unit tests (`node --test`), `tsc --noEmit`, ESLint (0 errors on Phase 8 files), 68/68 backend `pytest` tests, 3 healthy Docker services, and complete 6-turn Playwright E2E Kerala demonstration (`₹48,921` → `₹47,196` → `₹49,243`, variant persistence, session isolation, desktop & 390px mobile screenshots).
- Created `docs/WORKSPACE_ARCHITECTURE.md` and `docs/PHASE_8_REPORT.md`.

---

### Phase 9 — Advanced Features, UX Refinements & Product Polish *(Complete)*
- Merged Phase 8 into `main` (`5148640`) and created branch `feat/product-polish-and-advanced-features`.
- Fixed landing-page navigation order (`Explore → Features → How it works`) and `Start planning` sticky-navbar scroll bug across `320px–1920px` (`frontend/lib/landingNav.ts`, `Navbar.tsx`, `globals.css`).
- Fixed conversational edit-scoping regression in `backend/conversational_graph.py` so `Make day 3 more relaxed.` preserves accepted cheaper stays (`₹48,921` → `₹47,196` → `₹46,506`), and added deterministic `EditSummary` category deltas + `ChangeSummaryCard.tsx`.
- Added weather-adaptive indoor prioritization (`backend/planner/solver.py`), parallelized MCP retrieval (`1,427.4 ms` for 18 calls), `PreferencesDialog.tsx`, `Copy summary`, and A4 printable `/chat/[sessionId]/print` export.
- Verified 71/71 backend `pytest` tests, 7/7 frontend unit tests, `tsc --noEmit`, ESLint, 3 healthy Docker services, and Playwright E2E (`docs/PHASE_9_REPORT.md`).

---

### Phase 10 — Comprehensive Testing, Performance & Security Hardening *(Complete)*
- Merged Phase 9 into `main` (`b0fb26e`) and created branch `feat/production-hardening-and-qa`.
- Audited baseline (`docs/QA_BASELINE.md`) and fixed the 2 deterministic solver travel-duration failures via **Move E** in `backend/planner/solver.py`.
- Implemented atomic lease-based turn locking (`TURN_LEASE_SECONDS=120`, `0002_turn_lease_reservation` Alembic migration, fencing tokens, `REQUEST_ID_CONFLICT`, and `select_session_variant` `409` lock guard) in `backend/db/models.py` and `backend/services/chat_service.py`.
- Verified PostgreSQL runtime compatibility (`asyncpg==0.32.0`, `psycopg[binary]==3.3.9`) against a disposable `postgres:16-alpine` container (`0001` -> `0002` migration + CRUD).
- Upgraded `process_travel_message` to incremental LangGraph `astream(..., stream_mode="updates")` SSE streaming (`~27–37 ms` time-to-first-status).
- Added sliding-window rate limiting (`backend/services/rate_limit.py`), `Cache-Control: no-store, private`, `ROAMORA_ENV=production` override guard, public-safe `GET /`, and `/chat*` `noindex` metadata; remediated `source-map-js` via `npm audit fix` (`0` production vulnerabilities).
- Added `.github/workflows/ci.yml` and Phase 10 verification docs (`docs/SECURITY_AUDIT.md`, `docs/DATABASE_RELIABILITY.md`, `docs/PERFORMANCE_REPORT.md`, `docs/PRODUCTION_READINESS.md`, `docs/PHASE_10_REPORT.md`).
- Verified `75/75` backend `pytest` tests, `pip check` clean, `7/7` frontend unit tests, `tsc --noEmit`, ESLint, `docker compose up -d --force-recreate --no-deps backend` persistence, live Groq & Gemini generation, 19-commit/339-blob secret scan clean, and Playwright E2E (`PHASE10_E2E_ALL_PASSED`).

---

### Phase 11 — Market Research, Competitor Analysis, UVP & Business Strategy *(Complete)*
- Merged Phase 10 (`feat/production-hardening-and-qa`) into `main` (`2fe8d9b`) and created branch `docs/market-research-and-business-strategy`.
- Conducted traceable market & competitor research (`docs/research/SOURCE_REGISTER.md`) covering UN Tourism (1.52–1.54B 2025 arrivals), WTTC (US\$11.6T GDP / 366M jobs), India domestic tourism (2.95B visits in 2024), Kerala Tourism (25.06M domestic visits in 2025, led by Idukki & Ernakulam), and competitors (Mindtrip, Layla/Expedia Group July 31, 2026 acquisition, Wanderlog, MakeMyTrip Myra, TripGenie, ChatGPT/Gemini).
- Authored complete Phase 11 strategy suite: `docs/research/{MARKET_RESEARCH,COMPETITOR_ANALYSIS,BUSINESS_BENEFITS,BUSINESS_MODEL,PRODUCT_ROADMAP,PROTOTYPE_CASE_STUDY}.md`, `docs/ROAMORA_BUSINESS_ASSESSMENT.md`, `docs/EXECUTIVE_SUMMARY.md`, and `docs/PHASE_11_REPORT.md`, plus 4 editorial charts/diagrams in `docs/research/assets/`.
- Updated `README.md`, `docs/REQUIREMENTS_MATRIX.md`, and `docs/PRODUCTION_READINESS.md`.

---

## Next Phase (Ready for Manual Submission)
- **Human Review & Manual Submission:** Review `submission/Roamora_Bandhan_Tech_Assessment.zip` and send `submission/Submission_Email.md` manually.

---

### Phase 13 — Final Technical Documentation, Business Assessment, Presentation & Submission Package *(Complete)*
- Generated 10 vector SVG technical diagrams (`submission/assets/`), 3 A4 PDFs (`Roamora_Technical_Design_Document.pdf` 9p, `Roamora_Market_Research_and_Business_Assessment.pdf` 5p, `Roamora_Executive_Summary.pdf` 1p), 15-slide editable `Roamora_Presentation.pptx` + 15-page `Roamora_Presentation.pdf`, `Interview_Preparation.md`, `Submission_Email.md` (draft), `Submission_Checklist.md`, `SUBMISSION_README.md`, and `Roamora_Bandhan_Tech_Assessment.zip`.
- Completed Phase 13.1 visual & factual QA: fixed cover contrast, replaced loading-skeleton clarification screenshot with completed clarification capture, corrected LangGraph node names & MCP arrows, fixed Slide 2 overlap, and visually inspected rendered PDF pages & slides.

---

### Phase 12 — Public GitHub Repository, Free-Tier Cloud Deployment & Live Verification *(Complete)*
- Closed all Phase 10 release gates (`docs/RELEASE_CHECKLIST.md`): resolved `e2e_phase9.py` navigation race, upgraded `pytest==9.0.3` + `pytest-asyncio==1.5.0` (`pip-audit` = `0` CVEs), fixed all 20 legacy ESLint errors, gated legacy `/api/chat` & `/api/plan_trip` to `404` in production, and fixed proxy `CORS_ALLOWED_ORIGINS` CSRF + PostgreSQL URL normalization.
- Created public GitHub repository [`ramcharan0308/roamora-ai-travel-concierge`](https://github.com/ramcharan0308/roamora-ai-travel-concierge) with 14 topics and GitHub Actions CI (`Roamora CI`).
- Implemented ₹0 free-tier cloud topology (`docs/HOSTING_DECISION.md`, `docs/DEPLOYMENT.md`): **Vercel Hobby** (`https://roamora-ai-travel-concierge.vercel.app`) + **Render Free Web Service** (`backend/render_entrypoint.py` running FastAPI + loopback FastMCP in 239.9 MiB idle / 252.7 MiB active RAM, protected by `ROAMORA_PROXY_SECRET`) + **Neon Free PostgreSQL** (TLS/SSL `require`, `pool_size=3`, `pool_pre_ping=True`).
- Verified live production end-to-end (`docs/LIVE_VERIFICATION.md`, `docs/PHASE_12_REPORT.md`): 6-turn Kerala demo (`v1 ₹48,921 → v2 ₹47,196 → v3 ₹46,506`, `Budget` variant `₹40,618` persisted across reload), `0` console errors, `0` failed API requests, `81/81` backend `pytest`, `7/7` frontend unit tests, and 14 production screenshots in `docs/screenshots/production/`.
- **Phase 12.1 Stabilization (`v1.0.1`):** Added Open-Meteo TTL cache + in-flight deduplication + `429` `Retry-After` cooldown (`weather.py`), SSE turn logging & `getSession()` stream-drop recovery (`chat_service.py`, `page.tsx`), `MAX_REPAIR_ITERATIONS=48` + local transport downgrade + fewer-hub fallback (`solver.py`, solving 4-adult 5-day Kerala ₹40k at **₹39,606**), and actionable infeasibility alternative prompts (`ConversationPanel.tsx`). Verified `91/91` backend `pytest`, `7/7` frontend unit tests, GitHub Actions CI green, and live production E2E (`PROD_E2E_ALL_PASSED`).
