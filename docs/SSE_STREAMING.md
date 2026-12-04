# SSE Streaming Architecture

## Endpoint & Proxy Path
- **Backend endpoint:** `POST /api/chat/sessions/{session_id}/messages` (`backend/api/chat_sessions.py`).
- **Frontend proxy:** `frontend/app/api/[...path]/route.ts` forwards `GET`, `POST`, `PATCH`, `DELETE`, `cookie`, `origin`, `referer`, `set-cookie`, and `request.signal` directly to `http://backend:8000`, returning `upstream.body` unbuffered with `Cache-Control: no-cache, no-transform` and `X-Accel-Buffering: no`.
- **Frontend client:** `frontend/lib/chatApi.ts` uses `fetch()` with `ReadableStream` SSE parsing and `AbortController` (`sendMessageStream`).

## Event Protocol (`backend/services/chat_service.py`)
Every SSE frame uses standard `event: <type>\ndata: <json>\n\n` format, with `: heartbeat\n\n` comments every `SSE_HEARTBEAT_SECONDS` (default `15s`) while waiting for long-running turns.

| Event | Payload Summary | When Emitted |
|---|---|---|
| `status` | `{stage, message, ts, ...}` | Real-time progress from LangGraph/MCP execution (`saving_user_message`, `summarizing_context`, `intent_classified`, `mcp_tool_call`, `mcp_tool_result`, `solving_variants`, `persisting`) |
| `clarification` | `{clarification_question, missing_fields}` | When required trip details are missing |
| `itinerary` | Full `Itinerary` object for `selected_variant` | After deterministic budget/feasibility validation |
| `variants` | `{selected_variant, variants, itinerary_versions}` | Alongside `itinerary` when variants are generated/retained |
| `memory` | Full `ConversationMemory` + `summary_version` | Every completed turn |
| `token` | `{delta, index}` | Streamed chunks of the assistant reply |
| `error` | `{code, message}` | On validation/timeout/processing failure |
| `done` | `{session_id, user_message_id, assistant_message_id, intent, revision, summary_version}` | Terminal event once DB persistence completes |

## Idempotency & Concurrency
- Sending the same `client_request_id` replays the persisted assistant turn as `itinerary`/`variants`/`memory`/`token`/`done` without re-running the planner.
- Concurrent turns on the same `session_id` while `is_processing=True` return HTTP `409 Conflict`.
