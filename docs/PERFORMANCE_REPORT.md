# Roamora Performance Report — Phase 10

## 1. Backend & Proxy API Latencies

Measured over 5 samples per endpoint against the running Docker stack (`roamora-backend` + `roamora-frontend`):

| Endpoint | Min (ms) | Median (ms) | Max (ms) |
|---|---:|---:|---:|
| `GET http://localhost:8000/health` | 6.53 | 7.71 | 18.15 |
| `GET http://localhost:3000/api/chat/sessions` (Next.js proxy) | 15.26 | 27.83 | 35.35 |
| `GET http://localhost:3000/api/chat/sessions/{id}` (Next.js proxy) | 12.91 | 31.89 | 38.78 |

## 2. Incremental SSE Streaming Timings

`process_travel_message` (`backend/conversational_graph.py`) uses `conversational_app.astream(..., stream_mode="updates")` with a `progress_queue` so `backend/services/chat_service.py` emits `status` SSE frames immediately as each LangGraph node finishes.

| Path & Mode | Status Events | Time to First `status` (ms) | Time to `done` (ms) |
|---|---:|---:|---:|
| Direct FastAPI (`localhost:8000`, `mock` + `fixture`) | 5 | 36.87 | 3664.14 |
| Next.js Proxy (`localhost:3000`, `mock` + `fixture`) | 5 | 27.39 | 2522.60 |
| Next.js Proxy (`localhost:3000`, `groq` + `fixture`) | 5 | 26.85 | 975.07 |

## 3. Live LLM Provider Verification

- **Groq (`openai/gpt-oss-120b` via `llm_mode="groq"`):** Completed full SSE turn in **975.07 ms** with 5 incremental status events.
- **Gemini (`gemini-3.5-flash-lite` via `build_chat_model('gemini')`):** Completed live generation check inside `roamora-backend` in **2518.0 ms**.

## 4. Frontend Production Bundle & Load Metrics

Measured via headless Microsoft Edge (Playwright) against the production Next.js container (`http://localhost:3000`, 1440x900):

| Route | DOMContentLoaded (ms) | Load (ms) | First Contentful Paint (ms) | JS Transfer (KB) |
|---|---:|---:|---:|---:|
| `/` (Landing Page) | 288 | 798 | 384 | 204.1 |
| `/chat` (Workspace) | 45 | 123 | 184 | 204.1 |
