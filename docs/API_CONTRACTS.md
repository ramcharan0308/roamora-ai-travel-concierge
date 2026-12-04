# Roamora API Contracts & Shared Schemas

All endpoints are served under `/api` by FastAPI (`backend:8000`) and proxied same-origin by Next.js (`/api/[...path]/route.ts`).

---

## 1. Session Ownership & Isolation

- Anonymous demonstration ownership uses an HMAC-SHA256 signed `HttpOnly`, `SameSite=Lax` cookie (`roamora_owner`).
- If absent on `POST /api/chat/sessions`, the backend issues a new `owner_id` cookie.
- Every `GET / PATCH / DELETE / POST .../messages` verifies `session.owner_id == request_owner_id`, returning `404` on mismatch.

---

## 2. REST & SSE Endpoints

| Method & Path | Purpose | Request Body | Response |
|---|---|---|---|
| `GET /health` | Container health check | — | `{"status": "healthy"}` |
| `POST /api/chat/sessions` | Create new trip session | `{"title"?: string}` | `ChatSessionSummary` (`201`) |
| `GET /api/chat/sessions` | List owner's sessions | `?q=search` | `ChatSessionSummary[]` |
| `GET /api/chat/sessions/{sessionId}` | Get session, messages, memory, active itinerary & variants | — | `ChatSessionDetail` |
| `PATCH /api/chat/sessions/{sessionId}` | Rename session | `{"title": string}` | `ChatSessionSummary` |
| `DELETE /api/chat/sessions/{sessionId}` | Delete session & cascades | — | `204 No Content` |
| `POST /api/chat/sessions/{sessionId}/messages` | Send turn & stream orchestration | `{"content": string, "assumptions_override"?: object}` | `text/event-stream` (SSE) |
| `POST /api/chat/sessions/{sessionId}/variants/select` | Switch active variant (`budget \| balanced \| comfort`) | `{"variant": string}` | `Itinerary` |

*(Legacy `POST /api/plan_trip` and `POST /api/chat` remain preserved during migration until Phase 8 cutover.)*

---

## 3. SSE Event Schema (`POST .../messages`)

Each SSE frame emits `event: <type>\ndata: <json>\n\n`:

| Event Type | Payload Schema | Description |
|---|---|---|
| `status` | `{"step": string, "message": string}` | Node/tool progress (`parse_intent`, `gather_candidates`, `validate_itinerary`). |
| `clarification` | `ClarificationRequest` | Questions + editable default assumptions when essentials are missing. |
| `token` | `{"text": string}` | Streamed assistant narrative chunks. |
| `itinerary` | `Itinerary` | Validated active itinerary JSON. |
| `variants` | `{"variants": Record<"budget"\|"balanced"\|"comfort", VariantSummary>}` | Feasible variants & unavailability reasons. |
| `memory` | `TripMemory` | Updated structured session memory. |
| `error` | `{"code": string, "message": string, "failure"?: StructuredPlanningFailure}` | Safe error or infeasibility alternatives. |
| `done` | `{"message_id": string, "itinerary_version": number \| null}` | Stream completion marker. |

---

## 4. Core Pydantic Contracts (`backend/schemas/`)

- **`TripRequest`:** `destination`, `departure_city`, `duration_days`, `start_date`, `end_date`, `adults`, `children`, `child_ages`, `seniors`, `budget_inr` (int), `interests`, `pace` (`relaxed|moderate|packed`), `accommodation_pref`, `transport_pref`, `dietary_restrictions`, `mobility_requirements`, `must_visit`, `avoid`, `assumptions`, `budget_scope` (`destination_only|door_to_door`).
- **`TravelCandidate`:** `candidate_id`, `category` (`stay|activity|dining|local_transport|intercity_transport`), `name`, `destination`, `lat`, `lon`, `estimated_price_inr` (int), `pricing_unit` (`per_person|per_room|per_night|per_vehicle|per_group`), `availability_status`, `opening_hours`, `source`, `source_url`, `price_confidence` (`verified|estimated|curated_fixture`), `dietary_tags`, `accessibility_tags`, `companion_suitability`, `weather_sensitive`, `data_freshness`.
- **`Itinerary`:** `itinerary_id`, `version`, `session_id`, `variant` (`budget|balanced|comfort`), `duration_days`, `days` (list of `ItineraryDay` with timed `ScheduledItem`s referencing `candidate_id`, `lat`, `lon`, `start_time`, `end_time`, `travel_duration_min`, `cost_inr`), `category_totals_inr`, `contingency_inr`, `total_estimated_inr`, `user_budget_inr`, `remaining_budget_inr`, `within_budget` (bool), `feasibility_warnings`, `explanations`, `provenance`.
- **`TripMemory`:** `trip_request`, `accepted_decisions`, `rejected_candidates`, `constraints`, `open_questions`, `selected_variant`, `last_itinerary_ref`, `summary_notes`, `version`.
