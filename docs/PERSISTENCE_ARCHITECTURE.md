# Persistence Architecture

## Overview
Phase 6 introduces durable SQLite persistence for Roamora conversational sessions, messages, structured memory, and versioned itineraries using async SQLAlchemy (`sqlalchemy==2.0.58`, `aiosqlite==0.22.1`) and Alembic (`alembic==1.20.1`).

## Storage & Docker Volume
- **Database URL:** `sqlite+aiosqlite:////app/data/roamora.db` in Docker (`backend/db/config.py`).
- **Docker Volume:** Named volume `roamora_db_data` mounted exclusively on `roamora-backend` at `/app/data` (owned by `appuser:appgroup`). `roamora-mcp` and `roamora-frontend` do not mount the database volume.
- **SQLite Pragmas (`backend/db/session.py`):**
  - `PRAGMA foreign_keys = ON`
  - `PRAGMA busy_timeout = 5000`
  - `PRAGMA journal_mode = WAL`

## Schema (`backend/db/models.py`, `backend/migrations/versions/0001_initial_schema.py`)
1. **`chat_sessions`**: `id` (`sess-<hex16>`), `owner_id`, `title`, `status`, `selected_variant`, `memory_json`, `context_summary`, `summary_version`, `revision` (optimistic locking), `is_processing` (concurrent turn lock), `created_at`, `updated_at`.
2. **`chat_messages`**: `id` (`msg-<hex16>`), `session_id` (FK `ON DELETE CASCADE`), `role`, `content`, `intent`, `client_request_id` (unique per `(session_id, client_request_id)` for idempotency), `itinerary_version`, `metadata_json`, `created_at`.
3. **`itinerary_records`**: `id` (`itin-<variant>-<hex8>`), `session_id` (FK `ON DELETE CASCADE`), `version`, `variant`, `itinerary_json`, `total_estimated_inr`, `validation_status`, `created_at`.

## Startup Migrations & Transaction Pattern
- `backend/db/migrate.py` runs `alembic upgrade head` in FastAPI `lifespan` (`backend/server.py`) protected by `fcntl.flock` on POSIX.
- `backend/services/chat_service.py` uses **short DB transactions**:
  1. Acquire lock / check idempotency and commit (`is_processing = True`).
  2. Release DB session before invoking `process_travel_message` (LangGraph + MCP + LLM).
  3. Re-open a single atomic DB transaction to persist user/assistant messages, updated `memory_json`, `context_summary`, `summary_version`, and all generated itinerary variants, releasing `is_processing = False` in `finally` on error.

## Ownership & CSRF Protection (`backend/services/session_ownership.py`)
- Browser ownership uses an HMAC-SHA256 signed `HttpOnly`, `SameSite=Lax` cookie (`roamora_owner`).
- Cross-owner requests return `404` without leaking session existence.
- State-changing requests verify `Origin` / `Referer` against allowed origins (`http://localhost:3000`, `http://127.0.0.1:3000`) when present.
