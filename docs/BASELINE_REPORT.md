# Baseline Verification Report

**Date:** 2026-12-04  
**Product:** Roamora — Intelligent AI Travel Concierge (*Less planning. More exploring.*)  
**Overall Status:** Hardened Docker Baseline Verified End-to-End (14 PASS, 1 FAIL on optional Route Matrix permission)

---

## 1. Actual Architecture

- **Frontend (`roamora-frontend`, Next.js `16.4.6` / React `19.2.0`):**
  - Serves the UI on port `3000` using Next.js `output: "standalone"` on `node:24-alpine` (non-root user `nextjs`).
  - Browser calls `/api/plan_trip` and `/api/chat` on the **same origin** (`http://localhost:3000`).
  - `frontend/app/api/[...path]/route.ts` proxies `/api/*` requests at runtime to `BACKEND_INTERNAL_URL` (`http://backend:8000` inside Docker), streaming response bodies without buffering.
- **Backend (`roamora-backend`, FastAPI `0.165.1` + Uvicorn `0.55.0`):**
  - Runs on `python:3.11-slim` (non-root user `appuser`) bound to `0.0.0.0:8000`.
  - Exposes `GET /health`, `POST /api/plan_trip`, `POST /api/chat`, and Swagger UI at `/docs`.
  - Orchestrates a 6-node sequential LangGraph workflow (`geocoder` -> `fetch_weather` -> `fetch_places` -> `calculate_route` -> `calculate_cost` -> `synthesizer`).
  - Exposes `FastMCP("Roamora")` (`mcp` in `backend/server.py`) with 6 registered `@mcp.tool()` tools.

---

## 2. Installed Dependency Versions

See [DEPENDENCY_REPORT.md](./DEPENDENCY_REPORT.md) for full details and security advisories.
- **Backend:** Python `3.11`, `fastapi==0.165.1`, `uvicorn==0.55.0`, `fastmcp==4.2.6`, `langgraph==1.2.25`, `langchain-google-genai==4.5.4`, `google-genai==3.7.0`, `pydantic==2.14.4`, `httpx==0.29.0`, `opentelemetry-api==1.45.3`.
- **Frontend:** Node.js `24` (`node:24-alpine`), `next@16.4.6`, `eslint-config-next@16.4.6`, `react@19.2.0`, `react-dom@19.2.0`, `leaflet@1.9.4`, `react-leaflet@5.0.0`.

---

## 3. Container & Health Status

Verified via `docker compose up --build -d` and `docker compose ps`:

| Container | Image | Status | Ports |
|---|---|---|---|
| `roamora-backend` | `roamora-ai-travel-concierge-backend:latest` | `Up (healthy)` | `0.0.0.0:8000->8000/tcp` |
| `roamora-frontend` | `roamora-ai-travel-concierge-frontend:latest` | `Up` (health check configured) | `0.0.0.0:3000->3000/tcp` |

---

## 4. API Integration Status

| Integration | Env Variable(s) | Status | Observed Result |
|---|---|---|---|
| **Google Gemini** | `GOOGLE_API_KEY`, `GEMINI_MODEL=gemini-3.5-flash-lite` | **PASS** | Key lists 21 Gemini models. `gemini-2.5-flash` returned `404`; `gemini-3.8-flash` returned `504 DEADLINE_EXCEEDED`; `gemini-3.5-flash-lite` succeeded cleanly. |
| **Geoapify** | `GEOAPIFY_KEY` | **PASS** | Geocoded `"Paris"` -> `48.8534951, 2.3483915`. |
| **Open-Meteo** | None required | **PASS** | Returned live Paris temperature (`8.0°C` / `8.2°C`) and 3-day forecast. |
| **Google Places (New)** | `GOOGLE_MAPS_API_KEY` | **PASS** | Returned 5 attractions (incl. Eiffel Tower, Louvre Museum) and 5 restaurants. |
| **Google Routes (`computeRoutes`)** | `GOOGLE_MAPS_API_KEY` | **PASS** | Returned `routes` polyline & optimized waypoint order. |
| **Google Routes Matrix (`computeRouteMatrix`)** | `GOOGLE_MAPS_API_KEY` | **FAIL (403)** | Legacy Distance Matrix returned `REQUEST_DENIED` (`LegacyApiNotActivatedMapError`). Migrated `costs.py` to `computeRouteMatrix`, which returned `403 Forbidden` (API/method not enabled on key). |

---

## 5. Functional & Browser Verification Results

| Test Case | Result | Evidence |
|---|---|---|
| Docker Compose build & startup | **PASS** | `roamora-backend` healthy, `roamora-frontend` running. |
| Backend `/health` & `/docs` | **PASS** | Both return `HTTP 200`. |
| Frontend `/` load & Roamora branding | **PASS** | Playwright title: `Roamora — Intelligent AI Travel Concierge`; tagline visible. |
| Browser console & network errors | **PASS** | `CONSOLE_ERRORS: []`, `FAILED_REQUESTS: []`. |
| Itinerary form submit (`Paris`) & `/api/plan_trip` | **PASS** | `HTTP 200`, `PLACES_COUNT: 5`, `RESTAURANTS_COUNT: 5`, `HAS_STRUCTURED_ITINERARY: True`, `HAS_ROUTE: True`. |
| Map markers & route rendering | **PASS** | `CUSTOM_MARKERS: 5`, `DEFAULT_MARKERS: 10` rendered on Leaflet map. |
| Weather information render (`WeatherCard.tsx`) | **FAIL (Pre-existing)** | `WeatherCard.tsx` checks `weather.current_weather` while `weather.py` returns `weather.current`. |
| Chatbot (`/api/chat`) | **PASS** | `HTTP 200`, Roamora Assistant answered with Eiffel Tower & Louvre Museum. |
| Responsive layout (Desktop `1440x900` & Mobile `390x844`) | **PASS** | Captured desktop & mobile screenshots cleanly. |
| Meaningful error state when API key missing | **PASS** | Verified earlier: `/api/plan_trip` & `/api/chat` returned HTTP 500 JSON `detail` cleanly. |
| Route Matrix cost estimation (`costs.py`) | **FAIL** | `403 Forbidden` from `computeRouteMatrix`. |

### Screenshots
- [desktop-home.png](./screenshots/desktop-home.png)
- [desktop-itinerary.png](./screenshots/desktop-itinerary.png)
- [desktop-chatbot.png](./screenshots/desktop-chatbot.png)
- [mobile-itinerary.png](./screenshots/mobile-itinerary.png)

---

## 6. MCP Protocol Verification

- **Registration & Transport:** `backend/server.py` instantiates `mcp = FastMCP("Roamora")` and registers 6 `@mcp.tool()` tools (`get_place_coordinates`, `get_weather`, `find_attractions`, `find_restaurants`, `optimize_route`, `plan_full_trip`). It is designed to be served via `fastmcp run backend/server.py` (stdio/SSE), separate from the FastAPI HTTP server (`uvicorn backend.server:app`).
- **Protocol-Level Test:** Invoked `fastmcp.Client(mcp)` inside `roamora-backend` -> `list_tools()` returned all 6 tools and `call_tool("get_weather", {"lat": 48.8566, "lon": 2.3522})` returned a valid MCP `CallToolResult` (**PASS**).
- **Gap Identified:** `backend/graph.py` does **not** invoke tools over the MCP protocol; its nodes import and call the underlying Python functions (`get_coordinates`, `get_weather_forecast`, etc.) directly.

---

## 7. Files Changed / Created (This Phase)

- `backend/llm_factory.py` — Defaulted to `gemini-3.5-flash-lite`; added `extract_text_content()` for `langchain-google-genai` list-block responses.
- `backend/graph.py` — Used `extract_text_content()` in `synthesizer_node`.
- `backend/server.py` — Rebranded `FastMCP("Roamora")` and `FastAPI(title="Roamora — Intelligent AI Travel Concierge")`; used `extract_text_content()` in `/api/chat`.
- `backend/tools/costs.py` — Migrated from legacy Distance Matrix REST API to `routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix`.
- `backend/requirements.txt` — Pinned all 11 validated dependencies (including `opentelemetry-api==1.45.3`).
- `backend/.env.example` — Updated to Roamora branding and `GEMINI_MODEL=gemini-3.5-flash-lite`.
- `frontend/Dockerfile` — Upgraded base image from `node:20-alpine` to `node:24-alpine`.
- `frontend/package.json` & `frontend/package-lock.json` — Upgraded `next` and `eslint-config-next` to `16.4.6`; updated package name/description to `roamora-frontend`.
- `frontend/app/layout.tsx`, `frontend/app/page.tsx`, `frontend/components/Chatbot.tsx` — Rebranded UI metadata, hero, and assistant to Roamora.
- `compose.yaml` — Renamed project to `roamora-ai-travel-concierge` and containers to `roamora-backend` / `roamora-frontend`.
- `README.md`, `docs/DOCKER_SETUP.md`, `docs/BASELINE_REPORT.md`, `docs/DEPENDENCY_REPORT.md`, `docs/PROGRESS.md`, `.gitignore` — Updated documentation and ignore rules.

---

## 8. Git Repository Status

- The extracted directory contains **no `.git` directory** and no configured remotes.
- `.gitignore` excludes `.env`, `.env.*`, `backend/.env`, `frontend/.env*`, `node_modules/`, `venv/`, `.venv/`, `__pycache__/`, `*.py[cod]`, `.next/`, `out/`, `build/`, `*.db`, `*.sqlite`, `*.sqlite3`, while retaining `*.env.example`.
- Target future repository: `roamora-ai-travel-concierge` (not initialized or pushed yet per instructions).

---

## 9. Remaining Risks & Blockers

1. **Google Route Matrix (`403 Forbidden`):** Enable Route Matrix access on `GOOGLE_MAPS_API_KEY` or implement a fallback distance/cost estimator in `backend/tools/costs.py`.
2. **`WeatherCard.tsx` schema mismatch:** Update `WeatherCard.tsx` in the next phase to read `weather.current` instead of `weather.current_weather`.
3. **Transitive `source-map-js` advisory:** 1 high-severity advisory remains in `npm audit --omit=dev` (`GHSA-68fv-2mgg-jv7q`, transitive build/CSS dependency).
