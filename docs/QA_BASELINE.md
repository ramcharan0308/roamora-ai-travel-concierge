# Phase 10 QA Baseline Audit

**Date:** 2026-12-05  
**Branch:** `feat/production-hardening-and-qa` (branched from `main` at `b0fb26e`)

## 1. Baseline Command Results
| Check | Result | Details |
|---|---|---|
| `docker compose ps` | PASS | `roamora-backend`, `roamora-frontend`, `roamora-mcp` all `(healthy)` |
| `docker exec roamora-backend pip check` | PASS | `No broken requirements found.` |
| `docker exec roamora-backend pytest -p no:cacheprovider -q backend/tests` | **FAIL (69/71)** | 2 failures: `test_cheaper_hotel_preserved_across_relax_day_3_even_if_llm_misclassifies_intent` and `test_sse_streaming_incremental_idempotency_and_variants` |
| `cd frontend && node --test tests/workspace.test.ts` | PASS (7/7) | All 7 unit tests passed |
| `cd frontend && npx tsc --noEmit` | PASS | 0 TypeScript errors |
| `cd frontend && npm audit --omit=dev` | **1 High** | 1 high-severity production dependency vulnerability (under investigation) |
| Legacy `eslint` (Phase 0 files) | 23 pre-existing errors | Phase 7–9 files have 0 ESLint errors/warnings |

## 2. Root Causes & Prioritized Remediation Plan
1. **[P0 — Regression Fix] Weather-triggered `Day 2: Travel duration 301 min exceeds limit (300 min)`:**
   - When live/fixture weather triggers indoor prioritization in `backend/planner/solver.py`, an indoor activity on transfer Day 2 pushed total daily travel to `301 min` (1 min over `300 min` limit), and `solver.py`'s repair loop only repaired budget violations, not daily travel-duration violations.
2. **[P0 — Mandatory Hardening] Atomic DB Turn Reservation, Stale-Lock Recovery & Idempotency:**
   - Current `is_processing` in `backend/services/chat_service.py` lacks a lease token (`turn_reservation_token`), lease expiration (`turn_lease_expires_at`), atomic conditional `UPDATE ... WHERE is_processing = False OR turn_lease_expires_at < now`, fencing against stale workers, and content-mismatch rejection when reusing `client_request_id`.
3. **[P0 — PostgreSQL Runtime Compatibility]:**
   - Install pinned async/sync PostgreSQL driver (`asyncpg`, `psycopg2-binary` or `psycopg`) and verify Alembic migrations, SQLite-vs-PostgreSQL pragma guarding, session CRUD, and SSE against a real PostgreSQL container.
4. **[P1 — Incremental SSE & Rate Limiting / Security]:**
   - Stream `status` progress events incrementally as LangGraph nodes execute (`astream` / `asyncio.Queue`) rather than emitting all node statuses after `await task` completes.
   - Add configurable rate limiting (HTTP `429`), harden client-provided `llm_mode` / `travel_data_mode` in production, add `GET /` public-safe backend root endpoint, add `Cache-Control: no-store` on private session/print responses, and investigate `npm audit --omit=dev` + `source-map-js@1.2.1`.
5. **[P1 — Container Recreation, Git-History Secret Scan & CI]:**
   - Verify full session persistence across `docker compose up -d --force-recreate backend`, scan full Git history for secrets, and author `.github/workflows/ci.yml`.
