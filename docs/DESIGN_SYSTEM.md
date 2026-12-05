# Roamora Design System & UI Specification

**Direction:** Contemporary Travel Editorial — serene, destination-focused, warm, and transparent.  
**Brand Identity:** **Roamora — Intelligent AI Travel Concierge** (*Less planning. More exploring.*)  
**Visual Reference:** Landing page establishes an editorial travel presence; workspace preview and Phase 8 workspace adapt the 3-column bento reference (`media_1796406793367_8b455e65.jpg`).

---

## 1. Color Tokens (`frontend/app/globals.css`)
| Semantic Token | Hex | CSS Variable | Usage |
|---|---|---|---|
| **Warm Ivory** | `#F6F4EE` | `--roamora-ivory` (`--background`) | Primary page canvas |
| **Elevated Paper** | `#FFFFFF` | `--roamora-surface` (`--card`) | Bento cards, composer, chat surface |
| **Warm Linen** | `#EFECE3` | `--roamora-linen` (`--muted`) | Subtle alternating section bands, skeletons |
| **Deep Forest** | `#122F29` | `--roamora-forest` (`--primary`) | Primary CTAs, hero backdrop, dark contrast panels |
| **Pine Green** | `#164E43` | `--roamora-pine` (`--ring`) | Hover states, focus rings, route primary line |
| **Terracotta** | `#C97652` | `--roamora-terracotta` (`--accent`) | Eyebrow labels, active day ring, secondary accents |
| **Soft Sage** | `#DCE8DC` | `--roamora-sage` (`--secondary`) | Verified-within-budget badges, tinted bento tiles |
| **Charcoal** | `#172522` | `--roamora-charcoal` (`--foreground`) | Primary body text (> 13:1 contrast on Ivory/White) |
| **Muted Slate-Forest** | `#4E5F5A` | `--roamora-muted` | Supporting metadata (> 5.8:1 contrast on Ivory/White) |
| **Error** | `#B91C1C` | `--roamora-error` (`--destructive`) | Validation & unavailable-backend alerts |

---

## 2. Typography (`frontend/app/layout.tsx`)
Loaded via `next/font/google` (self-hosted at build time for reproducible offline/Docker builds):
- **Display Serif (`--font-fraunces`):** `Fraunces` — Hero H1 (`36px` mobile → `68px` desktop, `-0.02em`), section H2s (`30px` → `36px`), destination/card titles (`20px` → `24px`).
- **Interface Sans (`--font-jakarta`):** `Plus Jakarta Sans` — Body (`14px`–`16px`), navigation, forms, buttons, badges.
- **Numeric & Mono (`--font-jetbrains-mono`):** `JetBrains Mono` + `.tabular-nums` — Timestamps, step numbers, and INR (`₹`) financial figures.

---

## 3. Spacing, Radius, Elevation & Motion
- **Radii:** `rounded-xl` (`12px`) for inputs/dropdowns, `rounded-2xl` (`16px`) for dialogs/list rows, `rounded-3xl` (`24px`) for editorial bento cards and composer, `rounded-full` for buttons, pills, and starter chips.
- **Borders & Elevation:** Subtle `1px solid rgba(18, 47, 41, 0.12)` borders over heavy drop shadows; elevated shadow reserved for the hero prompt composer and modal dialogs.
- **Motion Rules:** Wrapped in `<MotionConfig reducedMotion="user">` (`MotionProvider.tsx`) plus `@media (prefers-reduced-motion: reduce)` CSS fallback in `globals.css`. No scroll-hijacking, WebGL, or decorative continuous animations.

---

## 4. Shared Components (`frontend/components/`)
- **Brand:** `RoamoraLogo` (`dark` / `light` / icon-only), `roamora-mark.svg`, `roamora-wordmark.svg`, `app/icon.svg`.
- **UI Primitives (`ui/`):** `Button`, `Badge`, `Card`, `Tabs`, `Separator`, `ScrollArea`, `Input`, `Textarea`, `Skeleton`, `Dialog`, `DropdownMenu`, `Tooltip`, `ToastProvider` (`useToast`).
- **Shared (`shared/`):** `SectionHeading`, `EmptyState`, `ErrorState`, `MotionProvider`.

---

## 5. Accessibility & Responsive Breakpoints
- **WCAG 2.2 AA Principles:** Single `<h1>` per page, semantic `<header>`/`<nav>`/`<main>`/`<footer>` landmarks, native `<button>`/`<a>` with `aria-pressed` on chips/day-pills, `focus-visible` ring on all interactive controls, `aria-live="polite"` on SSE status & toasts.
- **Verified Viewports:** `320px`, `375px`, `390px`, `768px`, `1024px`, `1440px`, `1920px` — zero horizontal overflow (`scrollWidth <= clientWidth`).
