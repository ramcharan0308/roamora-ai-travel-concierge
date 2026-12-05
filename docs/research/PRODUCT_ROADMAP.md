# Roamora — Product Roadmap (Phase 12 & Commercialization)

**Document Status:** Phase 11 Strategic Roadmap Deliverable  
**Boundary:** Clearly separates **Completed Verified Prototype (Phases 0–10)** from **Phase 12 Release Readiness** and **Post-Assessment Commercial Phases**.

---

## 1. Completed Foundation (Verified Phases 0–10)
- **Core AI & Deterministic Engine:** 11-node conditional LangGraph (`conversational_graph.py`), 11 MCP tools on `roamora-mcp`, integer INR budget & route-feasibility solver, weather-adaptive indoor prioritization, 93-item curated Kerala catalog.
- **Persistence & Security:** Async SQLAlchemy + Alembic (`0001` + `0002`), PostgreSQL/SQLite runtime compatibility, atomic turn lease locking (`TURN_LEASE_SECONDS=120`), HMAC `HttpOnly` session cookies, CSRF origin verification, `~27–37 ms` SSE streaming.
- **UI & Verification:** Editorial Next.js 16.4.6 workspace, Leaflet map, SVG budget donut, `ChangeSummaryCard`, A4 `/print` export, **75/75** backend `pytest`, **7/7** frontend unit tests, **0** `npm audit` vulnerabilities.

---

## 2. Phase 12 — Public Repo & Cloud Deployment Readiness (Immediate Next Milestone)
Carry-over hardening items explicitly identified in Phase 10 (`INT-06`):
1. **Distributed Rate Limiting:** Replace single-instance in-memory `SlidingWindowLimiter` with Redis-backed sliding-window limiter for multi-replica deployments.
2. **Supply-Chain & Legacy Lint Hygiene:** Run `pip-audit` in CI alongside `pip check`, and resolve the 23 pre-existing legacy ESLint errors outside Phase 7–10 files.
3. **Production Deployment & Public GitHub Release:** Finalize cloud deployment (`PostgreSQL`, HTTPS/TLS reverse proxy, secret management, CI/CD checks) and publish clean GitHub repository.

---

## 3. Commercial Roadmap (Months 1–12 Post-Assessment)

| Horizon | Milestone | Key Capabilities *(Proposed Future)* | Commercial Objective |
|---|---|---|---|
| **Q1 (Months 1–3)** | **Pilot-Ready B2B Agency Copilot** | Multi-tenant organization & RBAC workspaces; custom agency branding on `/print` PDFs; pilot onboarding for 3–5 Kerala/South India agencies & DMCs | Validate 45→15 min quoting workflow & paid pilot conversion |
| **Q2 (Months 4–6)** | **Live Supplier & Multi-Corridor Expansion** | Live hotel/activity MCP adapters (rate-sheet + OTA/PMS connectors); expand curated + live coverage to Goa, Rajasthan, Himachal, and Golden Triangle | Unlock live availability/pricing & ₹625 Cr India SAM |
| **Q3 (Months 7–9)** | **Vernacular Voice & Corporate Policy** | Hindi/Malayalam/Tamil conversational support; corporate per-diem/policy rule engine inside `feasibility.py`; Redis multi-worker lease & rate-limit scaling | Enter regional tier-2/3 market & corporate TMC pilots |
| **Q4 (Months 10–12)** | **White-Label Widget & Booking Handoff** | Embeddable JS/React concierge widget for regional OTAs & boutique hotel websites; deep-linked checkout & affiliate attribution tracking | Scale recurring B2B ARR toward Year 3 500-account SOM |
