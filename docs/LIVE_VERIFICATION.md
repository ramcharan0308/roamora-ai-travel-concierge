# Roamora — Live Production Verification Report

**Verification Date:** December 5, 2026  
**Public Frontend URL (Vercel Hobby):** https://roamora-ai-travel-concierge.vercel.app  
**Backend API URL (Render Free, proxy-protected):** https://roamora-backend.onrender.com (`GET /health` public; `/api/*` requires `X-Roamora-Proxy-Secret`)  
**Database:** Neon Free PostgreSQL (TLS/SSL `require`, `pool_size=3`, `pool_pre_ping=True`)  
**GitHub Repository:** https://github.com/ramcharan0308/roamora-ai-travel-concierge  
**Deployed Commit Baseline:** `bb77238` (Phase 12.1 stabilization; tagged `v1.0.1`)

---

## 1. Production Health, Security & Proxy Verification

| Check | Endpoint / Target | Observed Result |
|---|---|---|
| **Render Backend Health** | `GET https://roamora-backend.onrender.com/health` | `200 {"status":"healthy"}` (`2,137.3 ms`) |
| **Direct Backend API Block** | `GET https://roamora-backend.onrender.com/api/chat/sessions` (no proxy secret) | `403 {"detail":"Direct backend access is not permitted."}` |
| **Vercel Frontend Home** | `GET https://roamora-ai-travel-concierge.vercel.app/` | `200` (`61,415` bytes), `landing_load_ms = 1,821.6 ms` |
| **Ownership Cookie & Cache** | `GET .../api/chat/sessions` via Vercel proxy | `200`, `Cache-Control: no-store`, `Set-Cookie: roamora_owner=...; HttpOnly; Max-Age=2592000; Path=/; SameSite=lax; Secure` |
| **Legacy Endpoint Disabled** | `POST .../api/plan_trip` | `404 {"detail":"Legacy endpoint is disabled in production."}` |
| **CSRF Origin Rejection** | `POST .../api/chat/sessions` with `Origin: https://evil.example.com` | `403 {"detail":"Cross-origin state-changing request rejected."}` |
| **Cross-Owner Isolation** | Owner B `GET /api/chat/sessions/{owner_a_session}` | `404 {"detail":"Session not found."}` |

---

## 2. Live SSE Streaming & 6-Turn Kerala Demonstration (`e2e_prod_live.py`)

### Live API SSE Probe (`sess-6355bde553c749b9`, cleaned up `204`)
- **Turn 1 SSE Events:** `['status', 'status', 'status', 'status', 'status', 'clarification', 'memory', 'token', 'done']`
- **Time to First Status Event:** `5,537.9 ms` *(includes Vercel → Render → Neon → Groq round-trip)*
- **Turn 1 SSE Total:** `12,229.5 ms`

### Full Browser 6-Turn Kerala Flow (`https://roamora-ai-travel-concierge.vercel.app`)
Executed end-to-end via Playwright (`PROD_E2E_ALL_PASSED`, **exit code 0**, `console_errors: []`, `failed_api_requests: []`):

| Turn | Prompt | Duration (ms) | Observed Result |
|---|---|---|---|
| **Turn 1** | *"Plan a 5-day family trip to Kerala under ₹50,000."* | `4,711.3 ms` | Clarification questions rendered (`clarification-state.png`) |
| **Turn 2 (`v1`)** | *"Two adults and two children aged 8 and 11. Start and finish in Kochi. The budget covers expenses within Kerala."* | `22,598.1 ms` | Validated 5-day `Kochi → Munnar → Alleppey` itinerary (`Balanced`: **₹48,921**) |
| **Turn 3 (`v2`)** | *"Find a cheaper hotel."* | `13,085.1 ms` | Updated itinerary (**₹47,196**, `-₹1,725` stay reduction) |
| **Turn 4 (`v3`)** | *"Make day 3 more relaxed."* | `12,822.4 ms` | Updated itinerary (**₹46,506**, `-₹690`), **`Accepted accommodation selections preserved`** verified (`itinerary-edit-summary.png`) |
| **Turn 5** | *"How much are we spending on transport?"* | `10,614.5 ms` | Grounded transport cost Q&A without unnecessary regeneration |
| **Turn 6** | *"Do not include the houseboat."* | `17,133.8 ms` | Houseboat excluded & persisted in `TripMemory` |

---

## 3. Functional, Persistence & Responsive Verification

- **Variant Switch & Reload Persistence:** Switched to `Budget` variant (**₹40,618**), reloaded page (`networkidle`), confirmed **₹40,618** persisted in Neon PostgreSQL.
- **Dialogs & Exports:** `Copy summary` (`Roamora Travel Plan` + indicative disclaimer), `Preferences` dialog, `Itinerary Version History` dialog (`history_dialog_ok: true`), and A4 `/chat/[sessionId]/print` (`print_route_ok: true`) all verified.
- **Session Lifecycle & Isolation:** Created Session B (`sess-b != sess-a`), verified Session A intact upon return, renamed Session B (`200`), and deleted both disposable sessions (`[204, 204]`).
- **Responsive Layouts:** Landing nav order `["Explore", "Features", "How it works"]`, `Start planning` composer scroll visibility verified at `390px` and `1440px`, mobile `/chat` overflow `false`, and all 14 production screenshots captured in `docs/screenshots/production/`.
- **Aborted Prefetch Requests:** Browser navigation between `/chat/sess-*` routes produced 3 expected `net::ERR_ABORTED` cancellations on background `GET /api/chat/sessions*` prefetches; `0` HTTP `>=400` or genuine network errors occurred.

---

## 4. Phase 12.1 Post-Release Stabilization Verification (`bb77238`)

| Scenario / Check | Observed Production Result |
|---|---|
| **4 Adults, 5-Day Kerala under ₹40,000** | Solved feasibly via SSE (`itinerary` + `variants` + `done`): **₹39,606** (`<= ₹40,000`) |
| **4 Adults, 5-Day Kerala under ₹12,000 (Infeasible)** | Clean SSE completion: `['status', ..., 'memory', 'error', 'token', 'done']`, `code = PROVEN_BUDGET_INFEASIBLE` (no connection drop) |
| **6-Turn ₹50,000 Kerala E2E (`e2e_prod_live.py`)** | **Exit code 0** (`PROD_E2E_ALL_PASSED`): `v1` **₹48,921** → `v2` **₹47,196** → `v3` **₹46,506** (`Budget` **₹40,618**), `console_errors: []`, `failed_api_requests: []` |
| **Open-Meteo HTTP 429 & Cache** | 30-min TTL cache, in-flight deduplication, `Retry-After` / cooldown (`data_status: live \| cached \| unavailable`), MCP candidate reuse |

- **Render 15-Min Sleep:** Render Free Web Services spin down after 15 minutes of inactivity (~30–50s wake-up on next request, handled by `"Connecting to your travel concierge..."` + idempotent retry).
- **Neon 5-Min Auto-Suspend:** Neon Free suspends compute after 5 minutes of inactivity (~1–2s wake-up; `pool_pre_ping=True` recovers cleanly).
- **Single-Instance Limiter:** `SlidingWindowLimiter` is process-local (`1` Render instance / `1` uvicorn worker).
- **Curated Demo Data:** Indicative INR pricing across 93 Kerala candidates (`Kochi–Munnar–Alleppey`), not live supplier booking inventory.

---

## 5. Known Free-Tier Limitations
