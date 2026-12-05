# Docker Setup Guide

This guide explains how to build, configure, and run **Roamora — Intelligent AI Travel Concierge** (*Less planning. More exploring.*) using Docker Compose.

---

## 1. Prerequisites

- **Docker** (24+ recommended; verified with Docker `29.9.3`)
- **Docker Compose** (v2.24+ / v5.x recommended; verified with `v5.7.0`)
- API keys for external services (see Section 2)

---

## 2. Environment Variable Setup

1. Copy the example environment file:
   ```bash
   cp backend/.env.example backend/.env
   ```
   *(On Windows PowerShell: `Copy-Item backend/.env.example backend/.env`)*

2. Populate `backend/.env` with your actual credentials:
   - `GOOGLE_API_KEY`: Google Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey).
   - `GEMINI_MODEL` *(optional)*: Gemini model ID (defaults to `gemini-3.5-flash-lite`).
   - `GEOAPIFY_KEY`: Geoapify API key from [Geoapify](https://www.geoapify.com/) (`GEOAPIFY_API_KEY` is also accepted as a fallback).
   - `GOOGLE_MAPS_API_KEY`: Google Cloud API key with **Places API (New)** and **Routes API** enabled.
   - `SESSION_SIGNING_SECRET`: Random secret used to sign the `roamora_owner` `HttpOnly` session cookie (never commit to Git).
   - `DATABASE_URL` *(optional in Docker)*: Defaults to `sqlite+aiosqlite:////app/data/roamora.db` backed by the named volume `roamora_db_data` mounted only on `roamora-backend`.

> **Security & Data Note:** Never commit `backend/.env` or expose backend API keys in `NEXT_PUBLIC_*` frontend variables. Avoid `docker compose down -v` unless you intentionally want to wipe the `roamora_db_data` SQLite volume.

---

## 3. Docker Startup Commands

### Build and Start (Detached)
```bash
docker compose up --build -d
```

### View Container Status
```bash
docker compose ps
```

### View Logs
```bash
docker compose logs -f
```

### Stop Services
```bash
docker compose down
```

---

## 4. Development & API URLs

| Service | URL | Notes |
|---|---|---|
| **Frontend (Next.js 16.4.6)** | `http://localhost:3000` | Proxies `/api/*` requests to `http://backend:8000` |
| **Backend API (FastAPI)** | `http://localhost:8000` | Exposed locally for direct testing |
| **Backend OpenAPI Docs** | `http://localhost:8000/docs` | Swagger UI |
| **Backend Health Check** | `http://localhost:8000/health` | Returns `{"status": "healthy"}` |
| **MCP Server (Streamable HTTP)** | `http://mcp:8001/mcp` *(internal only)* | Private Docker network (`roamora-mcp`), not exposed to host |

---

## 5. Health-Check Commands

```bash
# Backend health
curl -i http://localhost:8000/health

# Frontend availability
curl -I http://localhost:3000/

# Container health status
docker compose ps
```

---

## 6. Test & Verification Commands

### Backend Live Graph Script
```bash
docker exec roamora-backend python -m backend.test_graph
```

### Credential-Independent Weather Check (Open-Meteo)
```bash
docker exec roamora-backend python -c "import asyncio; from backend.tools.weather import get_weather_forecast; print(asyncio.run(get_weather_forecast(48.8566, 2.3522)))"
```

### FastMCP Protocol Verification
```bash
docker exec roamora-backend python -c "import asyncio; from fastmcp import Client; from backend.server import mcp; asyncio.run((lambda: Client(mcp).__aenter__())())"
```

### Frontend Production Build (Standalone Check)
```bash
cd frontend && npm run build
```

### Phase 10 Hardening & Persistence Verification
- **Persistence across container recreation:** `docker compose up -d --force-recreate --no-deps backend` preserves SQLite state in the `roamora_db_data` Docker volume.
- **PostgreSQL compatibility:** Set `DATABASE_URL=postgresql+asyncpg://...` (with `asyncpg` and `psycopg[binary]` installed); `alembic upgrade head` applies `0001_initial_schema` and `0002_turn_lease_reservation`.
- **Production security toggles:** Set `ROAMORA_ENV=production`, `ALLOW_CLIENT_MODE_OVERRIDE=false`, `CORS_ALLOWED_ORIGINS`, `TRUSTED_PROXY_IPS`, and `RUN_MIGRATIONS_ON_STARTUP`.

---

## 7. Troubleshooting

- **`GOOGLE_API_KEY not found in environment variables` (HTTP 500 on `/api/plan_trip` or `/api/chat`):**
  Ensure `backend/.env` exists and contains a valid `GOOGLE_API_KEY`, then recreate containers:
  ```bash
  docker compose up -d --force-recreate
  ```
- **Frontend cannot reach backend:**
  Check `docker compose ps` to confirm `roamora-backend` is `(healthy)`. The frontend container uses `BACKEND_INTERNAL_URL=http://backend:8000` internally via `frontend/app/api/[...path]/route.ts`.
- **Geocoding or Places/Routes returning empty results:**
  Verify `GEOAPIFY_KEY` and `GOOGLE_MAPS_API_KEY` are set in `backend/.env` and that Places API (New) and Routes API are enabled in your Google Cloud project.
