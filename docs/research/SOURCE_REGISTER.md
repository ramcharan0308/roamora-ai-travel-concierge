# Roamora — Research Source Register (Phase 11)

**Purpose:** Traceable register of external market statistics, competitor facts, and internal prototype verification evidence used across Phase 11 business and market-research deliverables.

**Strict Epistemic Classification:**
- **Verified External Fact:** Directly observed in official government, multilateral, or vendor/press publications during Phase 11 research.
- **Verified Prototype Measurement:** Directly observed in repository files, test runs, Docker logs, or Playwright verification in Phases 9–10.
- **Illustrative Estimate / Hypothesis:** Explicitly labeled bottom-up model, illustrative persona, or financial sensitivity scenario (no fabricated primary survey or live commercial contract).

---

## 1. External Market & Tourism Sources

| ID | Organization / Source | Publication / Topic | Key Verified Figures & Facts | Evidence Class |
|---|---|---|---|---|
| `EXT-01` | **UN Tourism (UNWTO)** | *World Tourism Barometer* (2025 full-year & H1 2026 updates) | 2025 international tourist arrivals grew **4%** YoY to **1.52–1.54 billion** (~60M more trips than 2024; Europe 793M, +4%). H1 2026 momentum moderated due to geopolitical headwinds and inflation/operational costs. | Verified External Fact |
| `EXT-02` | **World Travel & Tourism Council (WTTC)** | *Economic Impact Research (EIR)* (2025) | Global Travel & Tourism GDP contribution reached **US\$11.6 trillion** (**9.8%** of global economy, **+4.1%** YoY vs ~2.8% wider global growth), supporting **366 million jobs** (~1 in 9 jobs globally); >US\$1T investment; Asia-Pacific grew **8.1%** (~US\$3.3T); WTTC forecasts >US\$12T near-term and US\$17.1T by 2036. | Verified External Fact |
| `EXT-03` | **Ministry of Tourism, Government of India** | *India Tourism Data Compendium* (2024 domestic statistics) | India recorded **2,948.19 million (2.95 billion)** domestic tourist visits in 2024 (**+17.51%** YoY; ~99.3% of total tourism volume). | Verified External Fact |
| `EXT-04` | **Department of Tourism, Government of Kerala** | *Kerala Tourist Statistics* (2024 & 2025) | Kerala recorded **22,246,989** domestic tourist visits in 2024 and **25,058,366** in 2025 (**+12.46%–12.64%** YoY reported across releases, **+36.3%** vs 2019), plus **821,999** foreign visits in 2025 (**+11.3%** YoY) for **25,880,365** total visits. Domestic demand led by intra-state (68.3%), Tamil Nadu (11.19%), Karnataka (6.46%); top 2025 districts: **Idukki** (4,679,800 — includes Munnar), **Ernakulam** (4,429,899 — includes Kochi), **Thiruvananthapuram** (4,375,846). | Verified External Fact |

---

## 2. Competitor & Industry Sources

| ID | Competitor / Company | Source / Coverage | Key Verified Facts | Evidence Class |
|---|---|---|---|---|
| `CMP-01` | **Expedia Group & Layla AI** | Official Expedia Group Press Release & industry coverage (Seattle, July 31, 2026) | Expedia Group acquired Berlin-based AI trip planner **Layla** (founded 2023 by Saad Saeed & Sardar Bali) to power natural-language search, conversational planning, and AI comparisons across Expedia, Hotels.com, and Vrbo. Financial terms undisclosed. | Verified External Fact |
| `CMP-02` | **Mindtrip** | PhocusWire & product documentation | Conversational split-screen itinerary + interactive map workspace; "Start Anywhere" link/screenshot/PDF ingestion; collaborative group chat (`@Mindtrip`); in-app booking integrations with **Priceline** (flights/stays) and **Viator** (tours/activities). Consumer-free affiliate/commission model. | Verified External Fact |
| `CMP-03` | **Wanderlog** | Product documentation & public feature descriptions | Collaborative trip planner combining ChatGPT-style trip assistant, Google Maps route optimization, Gmail reservation/confirmation sync, offline access, and group expense splitting. | Verified External Fact |
| `CMP-04` | **MakeMyTrip — Myra** | Google Cloud Press Corner & MakeMyTrip product releases | Multilingual (including Hindi & regional Indian languages) voice/text GenAI travel assistant powered by **Google Cloud (Gemini, Vertex AI, Gemma, Imagen, Veo, Google Maps/Places API)** with "vibe"-based discovery and end-to-end conversational booking/post-sales support (Myra 2.0). | Verified External Fact |
| `CMP-05` | **Trip.com — TripGenie** | Trip.com product coverage | Conversational AI assistant integrated inside Trip.com for Q&A, local tips, itinerary generation, and budget estimates tied to Trip.com inventory. | Verified External Fact |
| `CMP-06` | **General-Purpose LLMs (ChatGPT, Google Gemini)** | Public capabilities & known failure modes | Broad world knowledge and natural dialogue, but non-deterministic arithmetic, no persistent structured itinerary state without external tooling, no route-time feasibility solver, and no standardized MCP supplier/tool contract. | Verified External Fact / Technical Observation |

---

## 3. Internal Prototype & Engineering Evidence

| ID | Artifact / Test Run | Key Verified Facts & Measurements | Evidence Class |
|---|---|---|---|
| `INT-01` | Backend `pytest` suite (`docker exec roamora-backend pytest -p no:cacheprovider -v backend/tests`) | **75 passed, 0 failed** in `24.57s` (Phase 10 verified baseline). | Verified Prototype Measurement |
| `INT-02` | Frontend unit tests (`cd frontend && node --test tests/workspace.test.ts`) | **7 passed, 0 failed** in `454.8ms` (`tsc --noEmit` clean, `npm run build` Next.js 16.4.6 clean, `npm audit` = `0` vulnerabilities). | Verified Prototype Measurement |
| `INT-03` | Architecture & Catalog (`backend/conversational_graph.py`, `backend/data/kerala_catalog.py`, `roamora-mcp`) | **11-node** conditional LangGraph workflow; **11** MCP tools on `roamora-mcp`; **93** curated Kerala candidates across Kochi, Munnar, Alleppey (**27** stays, **36** activities, **18** dining, **12** transport); **3** healthy Docker services (`roamora-frontend`, `roamora-backend`, `roamora-mcp`). | Verified Prototype Measurement |
| `INT-04` | Phase 9 Deterministic Kerala E2E Run (`test_phase9_refinements.py` / `e2e_phase9.py`) | 5-day Kerala family trip under ₹50,000: `v1` Balanced **₹48,921** → `v2` Cheaper hotel **₹47,196** → `v3` Relaxed Day 3 **₹46,506** (`1,427.4ms` parallel MCP turn). | Verified Prototype Measurement |
| `INT-05` | Phase 10 Live Groq SSE E2E Run (`e2e_phase9.py`) | Live Groq SSE 6-turn Kerala flow: `v1` **₹49,473** → `v2` Cheaper hotel **₹47,748** → `v3` Relaxed Day 3 **₹47,748**; `~27–37 ms` time-to-first-status SSE event; `0` console errors; session isolation verified. | Verified Prototype Measurement |
| `INT-06` | Phase 10 Security & Release Blockers (`docs/SECURITY_AUDIT.md`, `docs/PRODUCTION_READINESS.md`) | HMAC `HttpOnly` cookies, CSRF origin checks, PostgreSQL/SQLite Alembic `0001`+`0002` lease locking (`TURN_LEASE_SECONDS=120`), `git log -p --all` secret scan (`0` hits). Known Phase 12 items: `SlidingWindowLimiter` is single-instance in-memory, `pip-audit` pending alongside `pip check`, 23 pre-existing legacy ESLint errors outside Phase 7–10 files. | Verified Prototype Measurement |
