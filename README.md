# Roamora — Intelligent AI Travel Concierge

**Less planning. More exploring.**

> **Live Application:** [https://roamora-ai-travel-concierge.vercel.app](https://roamora-ai-travel-concierge.vercel.app) *(Free-tier deployment: Vercel Hobby + Render Free + Neon Free; initial request may take ~30–50s if the backend is waking from 15-minute idle sleep.)*

Roamora is a constraint-first, MCP-grounded conversational AI travel concierge that transforms natural-language trip requests into **budget-validated, route-feasible, multi-variant itineraries** (`Budget`, `Balanced`, and `Comfort`) with real-time SSE streaming, persistent session memory, and interactive maps.

![Roamora Conversational Workspace](docs/screenshots/production/desktop-workspace.png)
*Live Roamora 3-panel conversational workspace showing a validated 5-day Kerala family itinerary under ₹50,000, SVG budget breakdown, and interactive map.*

[![Python](https://img.shields.io/badge/Python-3.11+-164E43)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-16.4.6-122F29)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165.1-164E43)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-C97652)](./LICENSE)

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [LangGraph Conversational Workflow](#langgraph-conversational-workflow)
- [MCP Tool Architecture](#mcp-tool-architecture)
- [Deterministic Budget & Feasibility Validation](#deterministic-budget--feasibility-validation)
- [Database & Memory Architecture](#database--memory-architecture)
- [Local Docker Setup](#local-docker-setup)
- [Environment Variables](#environment-variables)
- [Testing & Verification](#testing--verification)
- [Demonstration Conversation & Verified Results](#demonstration-conversation--verified-results)
- [Business Applications & Market Research](#business-applications--market-research)
- [Supported Coverage & Limitations](#supported-coverage--limitations)
- [Production Deployment](#production-deployment)
- [License & Acknowledgments](#license--acknowledgments)

---

## Problem Statement

Planning a multi-stop family trip under a fixed budget typically requires 8–15 browser tabs across OTAs, maps, weather forecasts, and spreadsheets. General-purpose AI chatbots often hallucinate unavailable venues, underestimate mountain/inter-city drive times, and silently exceed the user's budget during follow-up edits.

Roamora solves this by separating **LLM natural-language understanding** (`LangGraph` + `Groq / Gemini`) from a **pure-Python deterministic budget and route-feasibility solver** over a credential-isolated **FastMCP** tool server.

---

## Key Features

- **Conversational Trip Workspace (`/chat`, `/chat/[sessionId]`):** Editorial 3-panel layout with collapsible session sidebar, resizable chat stream, and multi-tab travel dashboard (`Overview`, `Itinerary`, `Stays`, `Transport`, `Budget`, `Variants`, `Map`).
- **Scoped Follow-Up Editing (`v1 → v2 → v3`):** Preserves accepted choices (such as a swapped cheaper hotel) across subsequent edits and surfaces deterministic category deltas (`ChangeSummaryCard`).
- **Deterministic INR Budget & Feasibility Engine:** Enforces integer INR budget ceilings, chronological city continuity, Haversine route-duration bounds, contingency reserves, and weather-adaptive indoor prioritization.
- **Three Feasible Variants Simultaneously:** Generates `Budget`, `Balanced`, and `Comfort` itinerary options per planning turn.
- **Independent FastMCP Tool Server (`roamora-mcp`):** 11 typed travel, weather, routing, and validation tools isolated from LLM credentials.
- **Persistent Sessions & Real-Time SSE:** Async SQLAlchemy + Alembic (`SQLite` local / `PostgreSQL` production), signed `HttpOnly` anonymous ownership cookies, atomic turn lease locking, context summarization, A4 `/print` PDF export, and clipboard summary export.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js `16.4.6`, React `19.2.0`, TypeScript, Tailwind CSS `4.x`, Leaflet `1.9.4`, Framer Motion, Lucide React |
| **Backend** | Python `3.11`, FastAPI `0.165.1`, LangGraph `1.2.25`, LangChain (`langchain-groq`, `langchain-google-genai`), Pydantic `2.14.4` |
| **MCP Server** | `FastMCP 4.2.6` (Streamable HTTP transport, 11 typed tools) |
| **Database** | SQLAlchemy `2.0.58` (async), Alembic `1.20.1`, `aiosqlite` (local), `asyncpg` + `psycopg` (PostgreSQL) |
| **External APIs** | Groq (`openai/gpt-oss-120b`), Google Gemini (`gemini-3.5-flash-lite`), Open-Meteo, Geoapify, Google Routes API |

---

## System Architecture

```text
Browser (HTTPS / Same-Origin)
   │
   ▼
[roamora-frontend]  Next.js 16.4.6 + Same-Origin Proxy (/api/*)
   │
   ▼
[roamora-backend]   FastAPI + 11-Node LangGraph + Deterministic Solver
   ├──▶ [roamora-mcp]      FastMCP Server (11 Travel/Weather/Route Tools)
   ├──▶ [Database]         SQLite (local) / PostgreSQL 16 (production)
   └──▶ [LLM Providers]    Groq (primary) + Google Gemini (fallback) + Mock
```

See [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) and [docs/API_CONTRACTS.md](./docs/API_CONTRACTS.md) for full details.

---

## LangGraph Conversational Workflow

`backend/conversational_graph.py` implements an **11-node conditional LangGraph** (`ProviderController` with Groq primary, Gemini fallback, and deterministic mock support):

1. Parses user intent, trip parameters, and edit scope (`full_plan`, `cheaper_stay`, `relax_day`, `exclude_item`, `qa_only`).
2. Triggers clarification when essential constraints (e.g., party composition, origin/end city, budget scope) are missing.
3. Dispatches parallel MCP candidate/weather/route retrieval across `roamora-mcp`.
4. Invokes the deterministic solver to produce `Budget`, `Balanced`, and `Comfort` variants with category deltas (`EditSummary`).
5. Answers grounded Q&A directly from persisted itinerary state without unnecessary regeneration.

---

## MCP Tool Architecture

`roamora-mcp` runs as a separate service (`backend/mcp_server/`) over Streamable HTTP (`/mcp`) with **11 typed tools** and `TRAVEL_DATA_MODE=auto|live|fixture`:

- LLM credentials (`GROQ_API_KEY`, `GOOGLE_API_KEY`) are **never** passed to `roamora-mcp` (`backend/.env.mcp.example`).
- Weather, geocoding, place search, and route-matrix tools support live APIs with automatic circuit-breaker and Haversine/curated fallbacks.

See [docs/MCP_ARCHITECTURE.md](./docs/MCP_ARCHITECTURE.md) and [docs/MCP_TOOLS.md](./docs/MCP_TOOLS.md).

---

## Deterministic Budget & Feasibility Validation

All arithmetic and feasibility checks run in pure Python (`backend/planner/`):

- **Integer INR Accounting:** Sums stays, inter-city/local transport, meals, activities, and integer basis-point contingency (`budget.py`, `pricing.py`).
- **Feasibility & Repair (`feasibility.py`, `solver.py`):** Enforces budget ceilings, chronological city continuity, daily travel-duration limits (including Move E duration repair), and weather-adaptive indoor prioritization.
- **Infeasibility Detection:** Returns structured `BUDGET_INFEASIBLE` diagnostics with minimum viable budget estimates rather than fabricating impossible plans.

---

## Database & Memory Architecture

- **Schema & Migrations (`backend/db/models.py`, `backend/migrations/`):** `ChatSession`, `ChatMessage`, and `ItineraryRecord` managed via Alembic (`0001` + `0002_turn_lease_reservation`).
- **Concurrency & Idempotency:** Atomic lease-based turn reservation (`TURN_LEASE_SECONDS=120`) with fencing tokens (`TURN_SUPERSEDED`) and `client_request_id` deduplication.
- **Security:** HMAC-SHA256 signed `HttpOnly` `roamora_owner` cookies, CSRF origin verification, sliding-window rate limiting, and constraint-preserving `TripMemory` context summarization (`backend/services/context_manager.py`).

See [docs/DATABASE_DESIGN.md](./docs/DATABASE_DESIGN.md) and [docs/PERSISTENCE_ARCHITECTURE.md](./docs/PERSISTENCE_ARCHITECTURE.md).

---

## Local Docker Setup

### Prerequisites
- Docker Desktop / Docker Engine with `docker compose`
- (Optional for live LLM mode) Groq and/or Google Gemini API keys

### Run with Docker Compose

```bash
git clone https://github.com/ramcharan0308/roamora-ai-travel-concierge.git
cd roamora-ai-travel-concierge

cp backend/.env.example backend/.env
cp backend/.env.mcp.example backend/.env.mcp

docker compose up --build -d
```

Services start on:
- **Frontend:** `http://localhost:3000`
- **Backend Health:** `http://localhost:8000/health`
- **MCP Server (internal Docker network):** `http://mcp:8001/mcp`

See [docs/DOCKER_SETUP.md](./docs/DOCKER_SETUP.md) for local non-Docker and offline fixture modes.

---

## Environment Variables

Use `backend/.env.example` and `backend/.env.mcp.example` as templates. **Never commit real `.env` files.**

- **Backend (`backend/.env`):** `GROQ_API_KEY`, `GOOGLE_API_KEY`, `LLM_MODE`, `TRAVEL_DATA_MODE`, `DATABASE_URL`, `MCP_SERVER_URL`, `SESSION_SIGNING_SECRET`, `CORS_ALLOWED_ORIGINS`, `ROAMORA_ENV`
- **MCP (`backend/.env.mcp`):** `GEOAPIFY_KEY`, `GOOGLE_MAPS_API_KEY`, `TRAVEL_DATA_MODE`, `MCP_HOST`, `MCP_PORT`
- **Frontend:** `BACKEND_INTERNAL_URL` (server-side proxy target only; no LLM or travel keys exposed to browser)

---

## Testing & Verification

```bash
# Backend unit & integration tests (79 tests)
docker exec roamora-backend pytest -p no:cacheprovider -v backend/tests

# Frontend unit tests, typecheck, lint & production build
cd frontend
node --test tests/workspace.test.ts
npx tsc --noEmit
npx eslint . --quiet
npm run build
```

---

## Demonstration Conversation & Verified Results

Primary assessment prompt: ***"Plan a 5-day family trip to Kerala under ₹50,000."***

1. **Clarification:** Confirms party size (2 adults, 2 children aged 8 and 11), start/end city (Kochi), and within-Kerala budget scope.
2. **Initial Plan (`v1`):** Generates a 5-day `Kochi → Munnar → Alleppey` itinerary with stays, transfers, meals, activities, contingency, map markers, and 3 variants.
3. **Scoped Edits (`v2 → v3`):** *"Find a cheaper hotel"* lowers total cost, and *"Make day 3 more relaxed"* adjusts Day 3 pacing while preserving the accepted cheaper stay.
4. **Grounded Q&A & Exclusions:** Answers *"How much are we spending on transport?"* from state and persists *"Do not include the houseboat."*

**Verified Prototype Metrics:**
- **Phase 9 Deterministic Run:** `v1` Balanced **₹48,921** → `v2` **₹47,196** (`-₹1,725`) → `v3` **₹46,506** (`-₹690`); `1,427.4 ms` for 18 parallel MCP calls.
- **Phase 10 Live Groq SSE Run:** `v1` **₹49,473** → `v2` **₹47,748** (`-₹1,725`) → `v3` **₹47,748**; `~27–37 ms` time-to-first-status SSE event.

---

## Business Applications & Market Research

Roamora is architected for **B2B-first commercialization** (Travel Agency Copilot SaaS, White-Label OTA/Hotel Concierge, and MCP-isolated Planning APIs) alongside its consumer showcase:

- **Consolidated Business Assessment:** [docs/ROAMORA_BUSINESS_ASSESSMENT.md](./docs/ROAMORA_BUSINESS_ASSESSMENT.md)
- **Executive Summary:** [docs/EXECUTIVE_SUMMARY.md](./docs/EXECUTIVE_SUMMARY.md)
- **Research Suite:** [MARKET_RESEARCH.md](./docs/research/MARKET_RESEARCH.md) · [COMPETITOR_ANALYSIS.md](./docs/research/COMPETITOR_ANALYSIS.md) · [BUSINESS_BENEFITS.md](./docs/research/BUSINESS_BENEFITS.md) · [BUSINESS_MODEL.md](./docs/research/BUSINESS_MODEL.md) · [PRODUCT_ROADMAP.md](./docs/research/PRODUCT_ROADMAP.md) · [PROTOTYPE_CASE_STUDY.md](./docs/research/PROTOTYPE_CASE_STUDY.md) · [SOURCE_REGISTER.md](./docs/research/SOURCE_REGISTER.md)

---

## Supported Coverage & Limitations

- **Curated Destination Coverage:** Deterministic budget validation currently uses **93 curated Kerala candidates** across **Kochi, Munnar, and Alleppey** (`27` stays, `36` activities, `18` dining, `12` transport options), rather than worldwide live inventory.
- **Pricing & Availability:** Displayed INR totals are **indicative planning estimates** for demonstration purposes—not live hotel/transport availability or guaranteed future booking prices.
- **Weather & Routing:** Live Open-Meteo forecasts apply to near-term dates; longer-range queries use seasonal/heuristic fallbacks, and road durations fall back to Haversine estimates when external route APIs are restricted.

---

## Production Deployment

Live production deployment uses a **₹0 free-tier stack**: **Vercel Hobby** (`frontend`), **Render Free Web Service** (`backend` + loopback `mcp` in one 512 MB container), and **Neon Free** (`PostgreSQL` with TLS).

See [docs/HOSTING_DECISION.md](./docs/HOSTING_DECISION.md), [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md), [docs/LIVE_VERIFICATION.md](./docs/LIVE_VERIFICATION.md), and [docs/RELEASE_CHECKLIST.md](./docs/RELEASE_CHECKLIST.md).

---

## License & Acknowledgments

Licensed under the **MIT License** ([LICENSE](./LICENSE)).  
Built with **LangGraph**, **FastMCP**, **FastAPI**, **Next.js**, **Groq**, **Google Gemini**, **Open-Meteo**, **Geoapify**, and **Leaflet**.
