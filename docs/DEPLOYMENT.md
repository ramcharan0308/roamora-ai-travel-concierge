# Roamora — Production Deployment Guide (Free-Tier Stack)

**Target Stack:** GitHub + **Vercel Hobby** (`frontend`) + **Render Free Web Service** (`backend` + loopback `mcp`) + **Neon Free** (`PostgreSQL`)  
**Total Hosting Subscription Cost:** **₹0 / \$0**

---

## 1. Local vs. Cloud Topology

- **Local Development (`compose.yaml`):** 3 separate containers (`roamora-frontend`, `roamora-backend`, `roamora-mcp`) + local SQLite volume (`roamora_db_data`). Unchanged.
- **Free Cloud Production (`render.yaml` + Vercel + Neon):**
  1. **Neon Free:** Managed PostgreSQL 16 database (`sslmode=require`).
  2. **Render Free Web Service:** Builds `backend/Dockerfile` (`rootDir: backend`), runs `python -m backend.render_entrypoint` (FastAPI on `0.0.0.0:$PORT` with 1 worker + credential-isolated FastMCP on `127.0.0.1:8001/mcp`).
  3. **Vercel Hobby:** Builds `frontend/` (`Next.js 16.4.6`), proxies `/api/*` via Node.js serverless function (`maxDuration = 300`) with `X-Roamora-Proxy-Secret` authentication.

---

## 2. Environment Variables (Names Only — Never Commit Secrets)

### A. Render Web Service (`roamora-backend`)
- `ROAMORA_ENV=production`
- `LLM_MODE=auto`
- `TRAVEL_DATA_MODE=auto`
- `SESSION_COOKIE_SECURE=true`
- `TURN_LEASE_SECONDS=120`
- `MCP_INTERNAL_PORT=8001`
- `MCP_SERVER_URL=http://127.0.0.1:8001/mcp`
- `DATABASE_URL` *(Neon PostgreSQL connection string)*
- `SESSION_SIGNING_SECRET` *(cryptographically random 32+ char secret)*
- `ROAMORA_PROXY_SECRET` *(shared 32+ char proxy secret matching Vercel)*
- `CORS_ALLOWED_ORIGINS` *(exact Vercel HTTPS origin, e.g. `https://roamora-ai-travel-concierge.vercel.app`)*
- `GROQ_API_KEY`, `GOOGLE_API_KEY`, `GEOAPIFY_KEY`, `GOOGLE_MAPS_API_KEY`

### B. Vercel Project (`frontend` root directory)
- `BACKEND_INTERNAL_URL` *(Render service HTTPS URL, e.g. `https://roamora-backend.onrender.com`)*
- `ROAMORA_PROXY_SECRET` *(exact match to Render's `ROAMORA_PROXY_SECRET`)*
- *(Do NOT set `GROQ_API_KEY`, `GOOGLE_API_KEY`, `DATABASE_URL`, or `NEXT_PUBLIC_*` secrets on Vercel.)*

---

## 3. Database & Migration Procedure

- Alembic migrations (`0001_initial_chat_tables` → `0002_turn_lease_reservation`) run automatically at FastAPI startup (`RUN_MIGRATIONS_ON_STARTUP=true` with single worker, avoiding multi-worker migration races).
- `backend/db/config.py` normalizes `postgres://` and `postgresql://` URLs to `postgresql+asyncpg://` (stripping `sslmode`/`channel_binding` query params and passing `ssl="require"` in `connect_args` for `asyncpg`) and `postgresql+psycopg://` for Alembic sync migrations.

---

## 4. Runtime Memory & Free-Tier Limitations

- **Measured 512 MB Container Footprint (`roamora-render-sim`):** **239.9 MiB** idle (**46.87%**) and **252.7 MiB** post-planning (**49.35%**).
- **15-Minute Sleep:** Render Free Web Services spin down after 15 minutes of inactivity (~30–50s cold-start on next request). Neon Free suspends compute after 5 minutes of inactivity (~1–2s wake-up). `frontend/lib/chatApi.ts` handles cold starts with `"Connecting to your travel concierge..."` and one idempotent retry.
- **Process-Local Rate Limiter:** `SlidingWindowLimiter` runs in-memory; Render must remain at **1 instance / 1 worker**.
