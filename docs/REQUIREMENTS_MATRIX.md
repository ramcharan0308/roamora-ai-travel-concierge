# Requirements Traceability Matrix

| Req ID | Requirement Summary | Target Phase | Implementation Module(s) | Verification Method |
|---|---|---|---|---|
| **R01** | Chat-first workspace (`/chat`, `/chat/[sessionId]`) | Phase 7 ✅, 8 ✅ | `frontend/app/chat/*`, `components/workspace/*` | Playwright E2E + unit tests |
| **R02** | INR (₹) primary currency & integer budget solver | Phase 3 ✅ | `backend/planner/{pricing,budget}.py` | `pytest` invariant tests |
| **R03** | Persistent independent sessions & owner isolation | Phase 6 ✅, 10 ✅ | `backend/db/models.py`, `services/{chat_service,session_ownership}.py` | `pytest` session isolation & lease tests |
| **R04** | Primary demo: *"5-day family trip to Kerala under ₹50,000"* | Phase 2–10 ✅ | `kerala_catalog.py`, `graph.py`, `budget.py` | Live E2E & Playwright |
| **R05** | Clarify missing essentials / editable assumptions | Phase 5 ✅, 8 | `conversational_graph.py`, `ClarificationRequest` | Unit + E2E test |
| **R06** | Accommodation, transport, meals, activities | Phase 2 ✅, 4 ✅, 8 ✅ | `schemas/trip.py`, `kerala_catalog.py`, `components/workspace/{StaysTab,TransportTab}.tsx` | Unit + Playwright E2E |
| **R07** | Budget, balanced & comfort feasible variants | Phase 3 ✅, 5 ✅, 8 ✅ | `planner/variants.py`, `VariantsTab.tsx`, `variants/select` API | `pytest` + UI variant switch |
| **R08** | Deterministic feasibility & Haversine fallback | Phase 3 ✅ | `planner/{feasibility,geography}.py`, `tools/costs.py` | `pytest` valid/invalid cases |
| **R09** | Structured Pydantic & synchronized TS contracts | Phase 2 ✅ | `backend/schemas/*`, `frontend/types/roamora.ts` | `pytest` + `tsc --noEmit` |
| **R10** | Genuine LangGraph-to-MCP tool invocation | Phase 4 ✅ | `backend/mcp_server/*`, `backend/mcp_client.py`, `graph.py` | MCP protocol integration tests |
| **R11** | Multi-provider LLM (Gemini + Groq + fallbacks) | Phase 5 ✅ | `backend/llm_factory.py` | Unit + live provider test |
| **R12** | Conversational edits & versioned itineraries | Phase 5 ✅, 6 ✅, 9 | `conversational_graph.py`, `services/chat_service.py` | 6-turn E2E test |
| **R13** | SSE streaming via Next.js proxy | Phase 6 ✅, 8 | `api/chat_sessions.py`, `frontend/app/api/[...path]/route.ts`, `frontend/lib/chatApi.ts` | Stream integration test |
| **R14** | Context summarization & `TripMemory` persistence | Phase 6 ✅, 9 | `services/context_manager.py`, `schemas/memory.py` | Summary trigger & recovery tests |
| **R15** | Premium editorial UI, map, donut chart, `WeatherCard` fix | Phase 7 ✅, 8 ✅, 9 | `frontend/components/*`, `DESIGN_SYSTEM.md` | Playwright desktop + mobile |
| **R16** | Business research & commercial KPIs | Phase 11 ✅ | `docs/ROAMORA_BUSINESS_ASSESSMENT.md`, `docs/research/*`, `docs/EXECUTIVE_SUMMARY.md` | Sourced market/competitor review & ROI sensitivity |
| **R17** | Security, secret scan, Docker & GitHub publication | Phase 10 ✅, 12 ✅ | `.gitignore`, `compose.yaml`, `render.yaml`, `backend/render_entrypoint.py`, `docs/LIVE_VERIFICATION.md` | `docker compose up --build -d`, CI, & live Vercel/Render/Neon E2E |
