# Roamora Database Reliability — Phase 10

## 1. Schema & Migration Integrity

- **Alembic Migrations:**
  - `0001_initial_schema`: `chat_sessions`, `chat_messages`, `itinerary_versions`, `session_memory`
  - `0002_turn_lease_reservation`: adds `turn_reservation_token`, `turn_lease_acquired_at`, and `turn_lease_expires_at` to `chat_sessions` (`backend/db/models.py`, `backend/migrations/versions/0002_turn_lease_reservation.py`).
- **PostgreSQL Runtime Compatibility:**
  - Pinned `asyncpg==0.32.0` and `psycopg[binary]==3.3.9` in `backend/requirements.txt`.
  - `backend/db/session.py` scopes SQLite PRAGMAs strictly under `if url.startswith("sqlite")`.
  - Verified `0001_initial_schema` -> `0002_turn_lease_reservation` Alembic upgrade and session CRUD against a disposable `postgres:16-alpine` container (`POSTGRESQL_RUNTIME_VERIFIED`).

## 2. Concurrency, Lease Locking & Idempotency

- **Atomic Lease Reservation (`backend/services/chat_service.py`):**
  - Conditional `UPDATE` acquires turn lock only when `is_processing == False OR turn_lease_expires_at < now OR turn_lease_expires_at IS NULL`, using `.execution_options(synchronize_session=False)` to avoid SQLite naive-vs-aware `TypeError`.
  - Default `TURN_LEASE_SECONDS = 120` prevents indefinite wedged sessions if a worker crashes mid-turn.
  - Fencing check (`turn_reservation_token == reservation_token`) guards final commit and `finally` release so an expired worker cannot overwrite a newer turn's lock or state.
- **Concurrent Turn & Variant Contention:**
  - Same-session concurrent `POST /api/chat/sessions/{id}/messages` returns HTTP `409` (`SESSION_BUSY`) for the contending request.
  - `select_session_variant` enforces a `409` guard while a turn is processing.
- **Request Idempotency:**
  - Duplicate `client_request_id` with differing message content is rejected with `REQUEST_ID_CONFLICT` (`test_stale_lock_recovery_and_request_id_conflict`).

## 3. Container Recreation Persistence Verification

- Created an isolated session (`sess-6b253779e93c454d`) via `http://localhost:3000/api/chat/sessions`, generated a 5-day Kerala itinerary (`msgs=2`), and selected the `budget` variant.
- Recreated `roamora-backend` with `docker compose up -d --force-recreate --no-deps backend` (preserving `roamora_db_data` volume) and waited for `(healthy)`.
- Verified `GET /api/chat/sessions/sess-6b253779e93c454d` with the original owner cookie returned intact `msgs=2`, `selected_variant=budget`, and `days=5`, then cleaned up the test session (`DELETE` -> `204`).
