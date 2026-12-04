# Asset Provenance & Optimization

## 1. Brand Assets (`frontend/public/brand/`, `frontend/app/icon.svg`)
| Asset | Authoring Method | License / Ownership | Notes |
|---|---|---|---|
| `roamora-mark.svg` | Original SVG authored for Roamora | Project-owned | Deep Forest `#122F29` rounded square, Warm Ivory `#F6F4EE` geometric R, Terracotta `#C97652` compass point. |
| `roamora-wordmark.svg` | Original SVG authored for Roamora | Project-owned | Brand mark paired with editorial serif wordmark. |
| `frontend/app/icon.svg` | Original SVG authored for Roamora | Project-owned | Browser favicon served by Next.js App Router metadata. |

## 2. Destination Visuals (`frontend/public/destinations/`)
All destination visuals below are **AI-generated editorial travel illustrations/renders** created specifically for the Roamora prototype using the workspace `image-generator` tool. They are **not** documentary photographs and are clearly labeled as illustrative destination visuals.

| Asset | Dimensions | Format & Optimization | Usage |
|---|---|---|---|
| `kerala-hero.webp` | 1600×900 (16:9) | WebP (quality 84, LANCZOS resize) | Hero backdrop (`priority` loading via `next/image`) |
| `kerala-hero.png` | 1200×675 (16:9) | Optimized PNG | Open Graph social preview image in `app/layout.tsx` |
| `kochi-heritage.webp` | 1000×750 (4:3) | WebP (quality 84) | Kochi destination card (lazy-loaded below the fold) |
| `munnar-tea.webp` | 1000×750 (4:3) | WebP (quality 84) | Munnar destination card (lazy-loaded below the fold) |
| `alleppey-backwaters.webp` | 1000×750 (4:3) | WebP (quality 84) | Alleppey destination card (lazy-loaded below the fold) |

## 3. Icons & Fonts
- **Icons:** `lucide-react` (`^0.554.0`, ISC license) — single consistent icon library across landing and workspace UI.
- **Fonts:** `Fraunces`, `Plus Jakarta Sans`, and `JetBrains Mono` loaded via `next/font/google` (self-hosted by Next.js 16.4.6 at build time; zero external runtime font requests).
