# Itinerary Export & Summary Sharing — Roamora Phase 9

## 1. Printable / Save-as-PDF Itinerary (`/chat/[sessionId]/print`)
- **Route:** `frontend/app/chat/[sessionId]/print/page.tsx`, linked from `WorkspaceHeader` as **"Print / Save as PDF"** when a validated itinerary exists.
- **Privacy & Ownership:** Fetches `getSession(sessionId)` using the user's `HttpOnly` `roamora_owner` cookie (same-origin `/api/chat/sessions/{id}`), never exposing private sessions publicly and never exporting internal memory JSON, prompts, or credentials.
- **Document Contents:** Roamora branding, trip title, destination, duration, travelers, selected variant, budget scope, category budget summary (`total_estimated_inr`, `max_budget_inr`, `remaining_budget_inr`, `contingency_inr`), day-by-day schedule with `break-inside-avoid`, grouped stays, transport legs, source attribution, and indicative-estimate disclaimer.

## 2. Copy Trip Summary
- **Action:** **"Copy summary"** button in `WorkspaceHeader` calls `formatTripSummaryText(itinerary, title)` (`frontend/lib/workspaceHelpers.ts`) and writes clean plain text to `navigator.clipboard` with accessible toast feedback.
- **Limitation:** Browser `Save as PDF` relies on the user's browser print dialog (`window.print()`) and is labeled accurately as **"Print / Save as PDF"**.
