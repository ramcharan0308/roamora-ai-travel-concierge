# Roamora — Hosting Platform Evaluation & Free-Tier Decision (`Phase 12`)

**Decision:** **₹0 Free-Tier Stack (`Vercel Hobby` + `Render Free Web Service` + `Neon Free PostgreSQL`)** — replacing the earlier Railway 4-service proposal after Railway trial credits expired.

---

## 1. Platform Comparison & Official Free-Tier Limits

| Component | Chosen Free Platform | Verified Official Limits | Key Trade-Offs & Mitigations |
|---|---|---|---|
| **Source & CI** | **GitHub (`ramcharan0308/roamora-ai-travel-concierge`)** | Public repo + GitHub Actions CI (`2,000` free mins/mo) | Already live and passing (`Roamora CI`) |
| **Frontend (Public HTTPS)** | **Vercel Hobby** *(personal/non-commercial assessment)* | Node.js runtime; **`maxDuration = 300`** with Fluid Compute; SSE streaming supported; built-in HTTPS | No commercial SaaS traffic on Hobby; `BACKEND_INTERNAL_URL` & `ROAMORA_PROXY_SECRET` stay server-side only |
| **Backend + MCP** | **Render Free Web Service** | **512 MB RAM**, **750 free instance hrs/mo**, **15-min idle spin-down** (30–50s cold-start wake-up) | Single Docker container (`backend/render_entrypoint.py`) runs FastAPI (`0.0.0.0:$PORT`, 1 worker) + credential-isolated loopback FastMCP (`127.0.0.1:8001`). Measured RAM: **239.9 MiB idle / 252.7 MiB post-planning** (**49.35%** of 512 MiB). |
| **Database** | **Neon Free PostgreSQL** | **1 GB storage/project**, **100 CU-hrs/mo**, **auto-suspend after 5 min** inactivity, 104+ connections at 0.25 CU | `backend/db/config.py` & `session.py` strip `asyncpg`-incompatible `sslmode`/`channel_binding` query params, pass `ssl="require"`, and use `pool_size=3, max_overflow=2, pool_pre_ping=True, pool_recycle=300` |

---

## 2. Revised Free-Tier Production Topology

```text
Browser (HTTPS)
   │
   ▼
[Vercel Hobby]  Next.js 16.4.6 (ONLY public user-facing app)
   │  Server-side proxy (/api/*, runtime=nodejs, maxDuration=300)
   │  Injects X-Roamora-Proxy-Secret (strips client-supplied value)
   ▼
[Render Free Web Service]  Single Docker Container (512 MB RAM, 1 worker)
   ├── FastAPI + 11-Node LangGraph (0.0.0.0:$PORT)
   ├── Loopback FastMCP Child Process (127.0.0.1:8001/mcp, allowlisted env only)
   ├──▶ [Neon Free PostgreSQL] (TLS/SSL, pool_size=3, pool_pre_ping=True)
   └──▶ External Groq / Google Gemini APIs
```

### Security & Cost Protection
- **No Direct Unauthorized Backend Access:** `verify_proxy_secret_middleware` in `backend/server.py` validates `X-Roamora-Proxy-Secret` via `hmac.compare_digest` on all `/api/*` routes (returning `403` otherwise), while `/health` remains minimal (`{"status": "healthy"}`).
- **MCP Credential Isolation:** `backend/render_entrypoint.py` launches `backend.mcp_server` with an explicit env allowlist (`GEOAPIFY_KEY`, `GOOGLE_MAPS_API_KEY`, `TRAVEL_DATA_MODE`)—never passing `GROQ_API_KEY`, `GOOGLE_API_KEY`, `DATABASE_URL`, `SESSION_SIGNING_SECRET`, or `ROAMORA_PROXY_SECRET`.
- **Cold-Start UX:** `frontend/lib/chatApi.ts` surfaces `"Connecting to your travel concierge..."` after 2.5s and performs one idempotent retry on `502/503/504` wake-up errors without duplicating user messages.
