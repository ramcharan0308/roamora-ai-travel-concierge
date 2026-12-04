# Roamora Database Design

**Engine:** SQLAlchemy 2.0 (async) + Alembic  
**Local Dev:** SQLite (`sqlite+aiosqlite:///./data/roamora.db` via persistent Docker volume `roamora_db_data`)  
**Production Compatibility:** PostgreSQL (`postgresql+psycopg://...` via `DATABASE_URL`)

---

## 1. Entity Relationship Diagram

```mermaid
erDiagram
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : has
    CHAT_SESSIONS ||--o{ ITINERARIES : produces

    CHAT_SESSIONS {
        string id PK
        string owner_id
        string title
        datetime created_at
        datetime updated_at
        json memory_json
        string status
        string selected_itinerary_id
    }

    CHAT_MESSAGES {
        string id PK
        string session_id FK
        string role
        text content
        datetime created_at
        int token_estimate
        bool is_summarized
        string client_message_id
    }

    ITINERARIES {
        string id PK
        string session_id FK
        int version
        string variant
        json itinerary_json
        datetime created_at
    }
```

---

## 2. Table Specifications

### `chat_sessions`
- `id`: UUID string primary key.
- `owner_id`: Indexed string (`roamora_owner` signed cookie subject) for strict session isolation.
- `title`: String (default `"New Trip"`, auto-updated from destination/prompt, user-renamable).
- `memory_json`: JSON column storing validated `TripMemory`.
- `status`: Enum string (`active | archived`).
- `selected_itinerary_id`: Nullable FK/reference to active `itineraries.id`.
- `created_at`, `updated_at`: UTC timestamps.

### `chat_messages`
- `id`: UUID string primary key.
- `session_id`: FK -> `chat_sessions.id` (`ON DELETE CASCADE`), indexed.
- `role`: `user | assistant | system`.
- `content`: Text message body.
- `token_estimate`: Integer approximate token count for `CONTEXT_SOFT_LIMIT_TOKENS` checks.
- `is_summarized`: Boolean indicating whether folded into `memory_json.summary_notes` (full message always retained in DB).
- `client_message_id`: Nullable unique-per-session idempotency key to prevent duplicate persistence on retries.

### `itineraries`
- `id`: UUID string primary key.
- `session_id`: FK -> `chat_sessions.id` (`ON DELETE CASCADE`), indexed.
- `version`: Integer (`1, 2, ...` monotonically incremented per session edit/generation).
- `variant`: `budget | balanced | comfort`.
- `itinerary_json`: Validated `Itinerary` Pydantic JSON.
- `created_at`: UTC timestamp.

---

## 3. Docker Volume & Migration Strategy

- `compose.yaml` mounts `roamora_db_data:/app/data` on `roamora-backend` so SQLite data persists across container recreations.
- `alembic upgrade head` runs automatically in backend entrypoint (or startup hook) before `uvicorn` serves requests.
