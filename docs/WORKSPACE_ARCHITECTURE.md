# Workspace Architecture — Roamora Phase 8

## 1. Layout Architecture (`frontend/app/chat/[sessionId]/page.tsx`)
Desktop (`>= 1024px`) renders a full-height (`h-screen overflow-hidden`) three-panel workspace:
- **Persistent Header (`WorkspaceHeader.tsx`):** `56px` height with sidebar toggle, trip title, active variant badge, read-only `History` trigger, and `Home` link.
- **Left Panel (`SessionSidebar.tsx`, `236px` collapsible):** `+ New trip` button, trip filter input, active-session highlight, rename dialog, delete confirmation dialog, and return-to-home link. On `< 1024px`, renders as a slide-over drawer.
- **Center Panel (`ConversationPanel.tsx`, `400px` default, `320px–540px` resizable):** Mouse- and keyboard-resizable (`ArrowLeft`/`ArrowRight`) divider, safe Markdown-lite message rendering (`SafeMessageText.tsx`), `PlanningProgress`, structured `ClarificationCard`, `StructuredPlanningFailure` card with clickable alternatives, contextual follow-up chips, and sticky multiline composer with `Stop` / `Retry`.
- **Right Panel (`TravelDashboardPanel.tsx`, remaining width):** Segmented accessible tabs (`Overview`, `Itinerary`, `Stays`, `Transport`, `Budget`, `Variants`, `Map`), preserving active tab across itinerary updates. On `< 1024px`, `WorkspaceHeader` switches cleanly between `Chat` and `Trip plan`.

## 2. State Management & Race-Condition Guards
- **Server-Persisted State:** `session`, `messages`, `itinerary`, `memory`, `variants`, `selectedVariant`, `itinerary_versions` loaded from `/api/chat/sessions/{sessionId}`.
- **Session Isolation (`activeSessionRef`):** Every async SSE callback (`onStatus`, `onClarification`, `onToken`, `onItinerary`, `onVariants`, `onMemory`, `onError`, `onDone`) checks `activeSessionRef.current === targetSessionId` before mutating state. Switching sessions aborts the previous `AbortController` and resets transient streaming state.
- **Ambiguous Stream Recovery:** If an SSE stream closes without `event: done`, `getSession(targetSessionId)` re-fetches persisted server state so incomplete streams never masquerade as saved turns.

## 3. Pure Derived Dashboard Helpers (`frontend/lib/workspaceHelpers.ts`)
- `extractStayGroups`: Groups repeated overnight accommodation items without double-counting costs.
- `extractTransportSegments`: Classifies `intercity_transport` vs `local_transport` and transport mode (`Private Vehicle`, `Train`, `Shared / Public`, `Local Cab / Auto`, `Walking`).
- `reconcileBudget`: Verifies `accommodation + transport + dining + activities + contingency === total_estimated_inr` and surfaces a discrepancy alert if mismatched.
- `extractMapMarkers`: Deduplicates valid non-zero coordinates (`lat`, `lon`) and filters by `All days` or `Day N`.
- `deriveContextualActions`: Generates edit chips grounded strictly in existing days/items of the active itinerary.

## 4. Map & Budget Visualization
- **Map (`WorkspaceMap.tsx` + `MapTab.tsx`):** Dynamically imported (`ssr: false`) Leaflet map with day-colored numbered markers, popups, `Fit route` bounds control, `invalidateSize()` on tab mount, tile-error banner fallback, and an accessible coordinate stop list. Dashed polylines are explicitly labeled as approximate straight-line geographic connections.
- **Budget (`BudgetTab.tsx`):** Custom interactive SVG donut chart with hover/focus segment highlighting, INR (`tabular-nums`) legend, and utilization progress bar — zero external chart library bloat.
