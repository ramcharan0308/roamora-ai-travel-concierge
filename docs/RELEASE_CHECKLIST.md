# Roamora — Phase 12 Pre-Publication Release Checklist

**Branch:** `feat/production-deployment`  
**Status:** All local release-blocker gates **PASSED**; ready for GitHub authentication (`gh auth login`) and Railway login (`railway login`) to execute public push & cloud deployment.

---

## Mandatory Release-Gate Verification (Sections 3A–3G)

| Gate | Requirement | Investigation & Resolution | Verification Evidence | Verdict |
|---|---|---|---|---|
| **3A. Playwright E2E Failure** | Investigate Phase 10 `e2e_phase9.py` exit code 1 | Root cause was a test-script navigation timing defect in `e2e_phase9.py` (navigating from Session B back to Session A before Session B's initial fetch completed, triggering `net::ERR_ABORTED`). `e2e_phase10.py` waits for `networkidle` before switching back, verifies 320–1920px scroll clearance, 6-turn Kerala flow, mobile `/chat` overflow, and session cleanup (`[204, 204]`). | `python .../e2e_phase10.py` exited **0** (`PHASE10_E2E_ALL_PASSED`, `console_errors: []`, `failed_api_requests: []`) | **PASS** |
| **3B. Python Vulnerability Audit** | Run `pip-audit` & resolve actionable CVEs | Initial `pip-audit` flagged `pytest==8.3.5` (`PYSEC-2026-1845`, fixed in `9.0.3`). Upgraded `backend/requirements.txt` to `pytest==9.0.3` and `pytest-asyncio==1.5.0` and rebuilt Docker images. | `pip-audit -r /app/backend/requirements.txt`: **`No known vulnerabilities found`** (exit 0); `pip check` clean; `npm audit --omit=dev`: **`0` vulnerabilities** | **PASS** |
| **3C. Legacy Functionality & ESLint** | Resolve 20 legacy ESLint errors & restrict legacy endpoints | Fixed all 20 `@typescript-eslint/no-explicit-any` / `react-hooks/set-state-in-effect` errors in `Chatbot.tsx`, `ItineraryCards.tsx`, `ItineraryView.tsx`, `MapComponent.tsx`, `useMCP.ts`. Gated `/api/chat` and `/api/plan_trip` in `backend/server.py` to return `404` when `ROAMORA_ENV=production` (unless `ENABLE_LEGACY_ENDPOINTS=true`). | `npx tsc --noEmit` (0 errors), `npx eslint . --quiet` across entire frontend (0 errors), `test_legacy_endpoints_disabled_in_production` passed | **PASS** |
| **3D. Turn Lease Safety** | Verify 120s turn lease, fencing & recovery | Verified atomic `UPDATE ... WHERE is_processing == False OR turn_lease_expires_at < now` in `backend/services/chat_service.py`, `TURN_LEASE_SECONDS=120`, fencing check (`TURN_SUPERSEDED`) before persistence, and `finally` release fenced on `turn_reservation_token`. | `test_stale_lock_recovery_and_request_id_conflict` & `test_concurrent_same_session_contention_and_incremental_sse` passed (`79/79` pytest) | **PASS** |
| **3E. Rate Limiting & Proxy Trust** | Verify quotas, `429`, trusted proxy & CSRF | Verified `SlidingWindowLimiter` (single-replica/single-worker deployment), `Retry-After` on `429`, `get_client_ip` ignoring untrusted `X-Forwarded-For`, and updated `verify_csrf_origin` (`session_ownership.py`) to allow `CORS_ALLOWED_ORIGINS` hosts behind Next.js proxy. | `test_root_cache_control_csrf_and_rate_limit`, `test_csrf_allows_configured_cors_origin_behind_proxy`, `test_trusted_proxy_ip_handling` passed | **PASS** |
| **3F. PostgreSQL Compatibility** | Verify URL normalization, migrations & runtime | Normalized `postgres://` and `postgresql://` to `postgresql+asyncpg://` (async) and `postgresql+psycopg://` (Alembic sync) in `backend/db/config.py`. Phase 10 verified `0001 -> 0002` against `postgres:16-alpine`. | `test_database_url_normalization` passed; `79/79` backend `pytest` passed | **PASS** |
| **3G. Phase 11 Research Verification** | Verify citations, TAM/SAM/SOM & ROI labeling | Verified `SOURCE_REGISTER.md` separates external facts, prototype measurements, and illustrative models; Phase 9 (`₹48,921→₹47,196→₹46,506`) and Phase 10 (`₹49,473→₹47,748→₹47,748`) runs kept separate; 3.0x benefit-cost ratio distinguished from net ROI (`₹50,000/mo`). | All Phase 11 docs reviewed and link-checked | **PASS** |

---

## Repository Hygiene & Local Test Summary

- **Backend `pytest`:** `79 passed, 0 failed in 16.87s`
- **Frontend Unit Tests (`node --test`):** `7 passed, 0 failed`
- **Frontend Typecheck & Full ESLint:** `0` errors (`tsc --noEmit` + `npx eslint . --quiet`)
- **Python & Node Security Audits:** `pip-audit` (`0` vulnerabilities), `npm audit --omit=dev` (`0` vulnerabilities)
- **Git History & Tracked Files Scan:** `286` tracked files, `0` `.env`/`.db` files tracked, `0` secret hits across full Git history
