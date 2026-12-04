# Roamora Design System & UI Wireframes

**Direction:** Contemporary Travel Editorial — tactile, serene, destination-focused, and transparent.  
**Visual Reference:** Inspired by the uploaded 3-column bento travel workspace (`media_1796406793367_8b455e65.jpg`) — clean white/ivory rounded cards, top segmented navigation pills, prominent visual map/destination showcase, donut budget breakdown with category legend and dark pill CTA, numbered day-selector pills, and time-stamped itinerary rows — adapted to Roamora's editorial palette and Indian Rupee (₹) travel concierge workflow.

---

## 1. Design Tokens

### Color Palette
| Token | Hex | Usage |
|---|---|---|
| `--bg-canvas` | `#F6F4EE` | Warm Ivory page background |
| `--bg-surface` | `#FFFFFF` | Elevated bento cards & chat bubbles |
| `--brand-forest` | `#122F29` | Deep Forest primary CTAs, active nav pills, dark headings |
| `--brand-pine` | `#164E43` | Pine Green secondary accents & active states |
| `--accent-terracotta` | `#C97652` | Terracotta active day ring, highlights, budget alert accents |
| `--surface-sage` | `#DCE8DC` | Soft Sage chips, verified-within-budget badges |
| `--text-primary` | `#172522` | Charcoal body & heading text (high contrast on `#F6F4EE` / `#FFFFFF`) |
| `--text-muted` | `#52635E` | Secondary metadata & timestamps |

### Typography & Elevation
- **Editorial Display:** `Fraunces` or `Playfair Display` (via `next/font/google`) for hero headlines and destination titles.
- **UI & Data Sans:** `Plus Jakarta Sans` or `Geist` with `tabular-nums` for INR (`₹`) figures, budgets, and timelines.
- **Radii & Borders:** `rounded-2xl` (`16px`) / `rounded-3xl` (`24px`) bento cards with subtle `1px solid rgba(23, 37, 34, 0.08)` borders; minimal shadows; `prefers-reduced-motion` respected on all Framer Motion transitions.

---

## 2. Landing Page (`/`) Wireframe

```text
+-----------------------------------------------------------------------+
| [Roamora Logo]   Destinations   How It Works   [Start Planning ->]    |
+-----------------------------------------------------------------------+
|  "Less planning. More exploring." (Editorial Serif Hero)              |
|  Natural-language input: ["Plan a 5-day family trip to Kerala..."]    |
|  Quick chips: [Kerala ₹50k] [Goa Weekend] [Jaipur Heritage]           |
+-----------------------------------------------------------------------+
|  3-Card Interactive Preview: Budget Solver | Map & Route | MCP Tools  |
+-----------------------------------------------------------------------+
|  Featured Destinations (Kochi · Munnar · Alleppey) & Trust Provenance |
+-----------------------------------------------------------------------+
```

---

## 3. Chat Workspace (`/chat/[sessionId]`) Wireframe

### Desktop (`>= 1280px` 3-Panel Layout)
```text
+------------------+----------------------------+------------------------------+
| LEFT SIDEBAR     | CENTRAL CONVERSATION       | RIGHT TRAVEL DASHBOARD       |
| (Collapsible)    |                            | [Overview|Itinerary|Stays|   |
|                  | [Header: Trip Title/Badge] |  Transport|Budget|Map]       |
| [+ New Trip]     |                            |                              |
| [Search trips..] | User: "Plan 5-day Kerala   | +--------------------------+ |
|                  |  family trip under ₹50k"   | | Variant: [Budget|Bal|Com]| |
| Recent Trips:    |                            | | Budget Donut (₹46,800)   | |
| > Kerala Family  | Roamora: [Tool status]     | | Remaining: ₹3,200 (Sage) | |
|   Goa Weekend    |  Clarification / Editable  | +--------------------------+ |
|                  |  Assumptions Card          | | Day Pills: (1) 2 3 4 5   | |
| [Rename][Delete] |  Grounded Narrative        | | 09:00 Fort Kochi Walk    | |
|                  |                            | | 13:00 Malabar Kitchen    | |
|                  | [Quick edit chips]         | +--------------------------+ |
|                  | [Ask or edit itinerary...] | | Interactive Leaflet Map  | |
+------------------+----------------------------+------------------------------+
```

### Mobile (`< 1024px`)
- Sticky top bar with session drawer toggle + segmented **`Chat` | `Dashboard`** switcher so users can toggle seamlessly between conversation and the full itinerary/budget/map dashboard without cramped horizontal scrolling.
