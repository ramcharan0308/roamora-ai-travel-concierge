# Frontend Architecture — Roamora (Phase 7)

## 1. Route Structure (`frontend/app/`)
| Route | Rendering | Purpose |
|---|---|---|
| `/` | Static Server Component (`page.tsx` → `LandingShell`) | Contemporary Travel Editorial landing page with functional prompt composer, curated Kerala regions, illustrative workspace preview, feature bento, and how-it-works. |
| `/chat` | Client Page (`app/chat/page.tsx`) | Anonymous owner's saved trip sessions list (`listSessions`, `createSession`, `deleteSession`). |
| `/chat/[sessionId]` | Dynamic Client Page (`app/chat/[sessionId]/page.tsx`) | Minimal working chat foundation: loads `getSession`, consumes one-time `sessionStorage` prompt handoff, streams SSE events (`sendSessionMessageStream`), renders clarification & compact itinerary summary. |
| `/legacy` | Client Page (`app/legacy/page.tsx`) | Preserved pre-Phase-7 itinerary + `WeatherCard` + Leaflet map view for regression continuity until Phase 8 replaces it. |
| `/api/[...path]` | Dynamic Route Handler (`app/api/[...path]/route.ts`) | Same-origin Next.js proxy forwarding cookies, origins, `set-cookie`, `GET`/`POST`/`PATCH`/`DELETE`, and unbuffered SSE streams to `http://backend:8000`. |

## 2. Client/Server Boundaries & Landing Hierarchy
- `app/layout.tsx` (Server): Configures self-hosted `Fraunces`, `Plus_Jakarta_Sans`, and `JetBrains_Mono`, metadata, and wraps children in `MotionProvider` + `ToastProvider`.
- `app/page.tsx` (Server) renders `LandingShell` (Client) solely to coordinate composer focus/value between `HeroSection`, `SuggestedJourneys`, and `FinalCTA`.
- Static sections (`FeatureBento`, `HowItWorks`, `Footer`) have zero client state.

## 3. Session Handoff & SSE Foundation (`frontend/lib/`)
- **`sessionHandoff.ts`:** Stores `{ content, clientRequestId, createdAt }` in `sessionStorage` under `roamora:pending_prompt:<sessionId>` (5-minute TTL) so sensitive prompts are never placed in URL query strings.
- **`chatApi.ts`:** Typed CRUD + `fetch()` `ReadableStream` SSE client supporting `status`, `clarification`, `token`, `itinerary`, `variants`, `memory`, `error`, and `done`.
- **StrictMode Safe Consumption:** `app/chat/[sessionId]/page.tsx` guards `consumePendingPrompt` behind `handoffStartedRef` and separates unmount `AbortController` cleanup so React 19 StrictMode does not abort or duplicate the first turn.

## 4. Phase 8 Extension Strategy
Phase 8 will expand `/chat/[sessionId]` into the full 3-panel travel workspace (`SessionSidebar`, `ConversationPanel`, and `TravelDashboardPanel` with segmented tabs, interactive Leaflet route map, SVG budget donut, and variant switcher) reusing all Phase 7 `ui/`, `shared/`, and `brand/` primitives without modifying backend contracts.
