# Baseline Repository Audit

**Date:** 2026-12-04  
**Scope:** Pre-Dockerization repository audit of `Intelligent Travel Concierge` (Inkle) based on direct inspection of source files and environment state.

---

## 1. Repository & Version Control State

- **Git status:** The workspace root is **not** a Git repository (`.git` directory is absent).
- **Top-level files:** Contains `backend/`, `frontend/`, `README.md`, `DEPLOYMENT.md`, `feasibiliteis/version1.md`, `screenshots/`, root `.gitignore`, and several ad-hoc planning/debug files (`debug_api.py`, `debug_belagavi.py`, `project_handoff.md`, `project_plan.md`, `requirement.md`, `tasks.md`, `screenshot_base64.txt`, `screenshot_partial.txt`).
- **Environment files:** Only `backend/.env.example` exists. No `backend/.env` or `frontend/.env*` files are present.

---

## 2. Backend Audit (`backend/`)

### 2.1 Structure & Entry Points
- `backend/server.py`:
  - Defines a `FastMCP("TouristPlanner")` instance (`mcp`) with 6 `@mcp.tool()` tools: `get_place_coordinates`, `get_weather`, `find_attractions`, `find_restaurants`, `optimize_route`, `plan_full_trip`.
  - Defines a separate `FastAPI()` instance (`app`) with `CORSMiddleware` (`allow_origins=["*"]`) and two POST endpoints:
    - `POST /api/plan_trip` — invokes `graph_app.ainvoke({"destination": request.destination})`.
    - `POST /api/chat` — invokes `get_llm().ainvoke([HumanMessage(...)])` with itinerary context.
  - `__main__` runs `uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))`.
  - **Finding (Missing Health Endpoint):** `DEPLOYMENT.md` references `GET /health` returning `{"status": "healthy"}`, but `backend/server.py` does not implement `/health`. Required for Docker health checks.
  - **Finding (Unhandled Chat Errors):** `POST /api/chat` has no `try/except` around `get_llm()` or `llm.ainvoke()`, causing unhandled 500 tracebacks if `GOOGLE_API_KEY` is missing or the LLM call fails.
  - **Finding (No Streaming):** Neither `/api/plan_trip` nor `/api/chat` uses streaming responses; both return standard JSON.
  - **Finding (FastMCP Integration):** FastMCP is instantiated in `backend/server.py` and can be invoked via `fastmcp run backend/server.py`, while the web server runs `uvicorn backend.server:app`.

### 2.2 LangGraph Workflow (`backend/graph.py`)
- Defines `AgentState(TypedDict)` with fields: `destination`, `coordinates`, `weather`, `places`, `restaurants`, `route`, `costs`, `final_itinerary`, `structured_itinerary`.
- Sequential `StateGraph` pipeline:
  `geocoder` -> `fetch_weather` -> `fetch_places` -> `calculate_route` -> `calculate_cost` -> `synthesizer` -> `END`.
- **Import fallback pattern:** Both `server.py` and `graph.py` use `try: from backend... except ImportError: from ...`, supporting execution from either the repo root or inside `backend/`.

### 2.3 LLM Configuration (`backend/llm_factory.py`)
- Uses `langchain_google_genai.ChatGoogleGenerativeAI` with `GOOGLE_API_KEY` from environment.
- **Critical Finding (Deprecated / Shut Down Model ID):** `get_llm()` defaults to `model_name: str = "gemini-2.0-flash"`. `README.md` also references `gemini-2.0-flash-exp`. Per official Google Gemini API documentation, `gemini-2.0-flash` (and `gemini-2.0-flash-exp`) was **deprecated and shut down on June 1, 2026**. A supported replacement (e.g., `gemini-3.8-flash` or `gemini-4-hydrogen`, configurable via `GEMINI_MODEL`) is required.

### 2.4 External API Integrations & Environment Variable Mismatches
Inspection of `backend/tools/*.py` revealed major discrepancies between `README.md` / `DEPLOYMENT.md` / `backend/.env.example` and the actual implementation:

| Integration | Documented in README / `.env.example` | Actual Implementation in Code | Env Var Used in Code |
|---|---|---|---|
| **Google Gemini** | `GOOGLE_API_KEY` | `backend/llm_factory.py` (`ChatGoogleGenerativeAI`) | `GOOGLE_API_KEY` |
| **Geoapify** | `GEOAPIFY_API_KEY` | `backend/tools/geocoding.py` | **`GEOAPIFY_KEY`** (mismatch!) |
| **Open-Meteo** | No key required | `backend/tools/weather.py` | None |
| **Foursquare** | `FOURSQUARE_API_KEY` | **Not used** (`places.py` uses Google Places API New) | N/A |
| **Google Places (New)** | Not documented | `backend/tools/places.py` (`places.googleapis.com/v1`) | **`GOOGLE_MAPS_API_KEY`** |
| **Google Routes** | `GOOGLE_ROUTES_API_KEY` | `backend/tools/routing.py` (`routes.googleapis.com/directions/v2`) | **`GOOGLE_MAPS_API_KEY`** (mismatch!) |
| **Google Distance Matrix** | Not documented | `backend/tools/costs.py` (`maps.googleapis.com/maps/api/distancematrix/json`) | **`GOOGLE_MAPS_API_KEY`** |

### 2.5 Python Dependencies (`backend/requirements.txt`)
- All 8 packages are unpinned (`fastmcp`, `langgraph`, `langchain-google-genai`, `python-dotenv`, `httpx`, `uvicorn`, `pydantic`, `fastapi`).
- No `pytest` or unit test suite exists; `backend/test_graph.py` is an ad-hoc live integration script targeting `"Bangalore"`.

---

## 3. Frontend Audit (`frontend/`)

### 3.1 Stack & Dependencies (`frontend/package.json`)
- **Framework:** Next.js `16.0.3`, React `19.2.0`, TypeScript `^5`, Tailwind CSS `^4`.
- **Maps & UI:** `leaflet` `1.9.4`, `react-leaflet` `^5.0.0`, `framer-motion` `^12.23.24`, `lucide-react` `^0.554.0`, Radix UI primitives.
- **Package manager:** `npm` (`frontend/package-lock.json` present).

### 3.2 API Communication
- `frontend/lib/useMCP.ts` (`planTrip`) and `frontend/components/Chatbot.tsx` (`handleSend`) both use:
  ```ts
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  ```
- `frontend/next.config.ts` is empty (`{}`).
- **Finding (Docker Networking / Proxy):** In Docker, browser requests cannot reach a Docker-only hostname like `http://backend:8000`, and hardcoding `http://localhost:8000` bypasses same-origin proxying. Configuring a Next.js rewrite proxy (`/api/:path*` -> `BACKEND_INTERNAL_URL`) and defaulting `apiUrl` to `""` (same-origin) solves this cleanly.

### 3.3 UI & Component Findings
- **Weather Payload Mismatch (`WeatherCard.tsx` vs `weather.py`):**
  - `backend/tools/weather.py` requests `current=temperature_2m,precipitation,weather_code,wind_speed_10m` from Open-Meteo, which returns `weather.current.{temperature_2m, wind_speed_10m}`.
  - `ItineraryView.tsx` reads `weather.current?.temperature_2m` (works), whereas `WeatherCard.tsx` checks `weather.current_weather` (legacy Open-Meteo format) and therefore renders `null` when `structured_itinerary` is present.
- **No exposed secrets:** No API keys are hardcoded or exposed via `NEXT_PUBLIC_*` variables.

---

## 4. Security & Configuration Findings

- **No hardcoded API keys** were found in tracked source files.
- **Root `.gitignore`** covers `.env`, `.env.local`, `.env*.local`, `venv/`, `node_modules/`, `.next/`.
- **`backend/.env.example`** is outdated (lists `GEOAPIFY_API_KEY`, `FOURSQUARE_API_KEY`, `GOOGLE_ROUTES_API_KEY` instead of `GEOAPIFY_KEY` and `GOOGLE_MAPS_API_KEY`).
- **CORS:** `backend/server.py` uses `allow_origins=["*"]` with `allow_credentials=True` (fine for local baseline, should be tightened for production).
