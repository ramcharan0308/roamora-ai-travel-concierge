# Roamora — Hosting Platform Evaluation & Decision (`Phase 12`)

**Decision:** **Railway (Single Project, 4 Services)** — `frontend` (public HTTPS), `backend` (private), `mcp` (private), and managed `PostgreSQL` (private), pending user account login (`railway login`) and credit/plan confirmation.

---

## 1. Platform Comparison

| Criterion | **Railway (Recommended)** | **Vercel (Frontend) + Render (Backend/MCP/DB)** | **Render (All-in-One)** |
|---|---|---|---|
| **Architecture Fit** | Single project with 4 services (`frontend`, `backend`, `mcp`, `PostgreSQL`) | Split control plane; public backend URL needed for Vercel proxy | Supports private services only on paid plans |
| **Private Networking** | Native `*.railway.internal` private DNS between `frontend ↔ backend ↔ mcp ↔ PostgreSQL` | Cross-cloud call requires public `backend` HTTPS endpoint + shared secret | Private services require paid Starter+ tier (\$7+/mo per service) |
| **Dockerfile Support** | Native multi-stage `backend/Dockerfile` & `frontend/Dockerfile` with distinct start commands | Vercel uses Next.js build; Render uses Dockerfiles | Native Dockerfiles |
| **SSE Streaming** | Long-lived HTTP/SSE streams supported without 10s–60s serverless timeouts | Vercel Hobby serverless functions have strict execution limits for long-lived SSE | Supported on paid web services; free tier sleeps |
| **Sleep / Cold Start** | No sleep on active Hobby/usage plan (serverless sleep optional) | Render Free web services spin down after **15 min** inactivity (30–60s cold start) | Free tier sleeps after 15 min; free PostgreSQL expires after 30 days |
| **PostgreSQL Persistence** | Managed PostgreSQL volume persistence | Managed PostgreSQL (Render Free expires after 30 days) | Managed PostgreSQL (Free expires after 30 days) |
| **Pricing / Credits** | Trial credits (limited window) → **Hobby Plan \$5/mo** (includes \$5 usage credit) + pay-as-you-go CPU/RAM | Vercel Hobby free (non-commercial) + Render paid services \$7+/service | \$7/mo per web/private service + \$7/mo DB (~$28/mo for 4 services) |

---

## 2. Recommended Production Topology on Railway

```text
Browser (HTTPS)
   │
   ▼
[frontend]  Next.js 16.4.6 (ONLY public HTTPS domain)
   │  (Private network: http://backend.railway.internal:8000)
   ▼
[backend]   FastAPI + LangGraph (1 replica, 1 uvicorn worker)
   ├──▶ (Private network: http://mcp.railway.internal:8001/mcp) ──▶ [mcp] FastMCP (11 tools)
   ├──▶ (Private network: PostgreSQL) ──▶ [Postgres] Managed PostgreSQL 16
   └──▶ (External HTTPS) ──▶ Groq / Google Gemini APIs
```

### Cost & Resource Protection Guardrails
- **Single Replica / Single Worker:** Required while `SlidingWindowLimiter` is process-local (`backend/services/rate_limit.py`), keeping RAM footprint minimal (~512 MB–1 GB total across services).
- **Rate Limits & Lease Cap:** `RATE_LIMIT_CHAT_MESSAGE`, `RATE_LIMIT_CREATE_SESSION`, `MAX_MESSAGE_LENGTH=2000`, and `TURN_LEASE_SECONDS=120` protect Groq/Gemini API quotas and compute.
- **No Paid Purchases Without Approval:** Deployment will pause if the Railway account requires upgrading from trial credits to a paid Hobby plan (\$5/mo).
