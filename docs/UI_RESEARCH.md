# UI/UX Research — Roamora Phase 7

## 1. Visual References & Baseline Audit
- **Baseline Capture:** `docs/screenshots/phase7-baseline-desktop.png` (1440×900) and `docs/screenshots/phase7-baseline-mobile.png` (390×844) show the pre-Phase 7 single-input search page with a generic blue/indigo-to-cyan gradient, minimal whitespace structure, no top navigation, no editorial photography, and no product preview.
- **Dashboard Reference (`media_1796406793367_8b455e65.jpg` / `docs/DESIGN_SYSTEM.md`):** Three-column bento travel workspace with segmented top pills, prominent destination showcase, donut budget breakdown with category legend and dark pill CTA, numbered day-selector pills, and time-stamped activity rows. This directly informs the **Product Preview** section on `/` and the full **Phase 8** workspace, while the Phase 7 landing page adopts a distinct **Contemporary Travel Editorial** identity.

## 2. Design Intelligence (`ui-ux-pro-max` & `landing-page-design`)
- **UI/UX Pro Max Queries Executed:**
  - `travel concierge editorial itinerary --design-system -p "Roamora"` -> Recommended editorial serif (`Playfair Display`), scroll-triggered storytelling with reduced-motion fallback, 4.5:1 light-mode contrast, visible focus states, and SVG icons. (Note: `ui-ux-pro-max` suggested a generic sky-blue Aurora palette, which was **overridden** by Roamora's approved `DESIGN_SYSTEM.md` Deep Forest / Warm Ivory / Terracotta palette per `ui-guidance.md` precedence rules.)
  - `focus visible keyboard accessible --domain ux` -> Native `<button>` with `aria-pressed` for interactive chips/pills, visible focus rings on every interactive control (including modal controls), and unobscured focus.
  - `nextjs image font performance --stack nextjs` -> `next/font/google` variable fonts applied at root layout for zero external runtime font requests and zero CLS.

## 3. UI Libraries & Component Evaluation
- **Inspected Libraries:**
  - **shadcn/ui (`https://ui.shadcn.com/`):** Selected as the foundational component system (`Button`, `Badge`, `Card`, `Tabs`, `Separator`, `ScrollArea`, plus new `Input`, `Textarea`, `Dialog`, `DropdownMenu`, `Tooltip`, `Skeleton`, `Toast`). Uses existing `class-variance-authority`, `clsx`, `tailwind-merge`, and Radix primitives.
  - **Motion / Framer Motion (`https://motion.dev/`, installed `framer-motion@12.23.24`):** Selected for restrained editorial entrances, hero image reveal, and `<MotionConfig reducedMotion="user">` global reduced-motion support.
  - **React Bits (`https://reactbits.dev/`):** Evaluated editorial split-text / blur-reveal & bento hover patterns. Adopted lightweight CSS/Motion equivalents (editorial word reveal, subtle surface border highlight) directly without installing heavy shader/WebGL/GSAP packages.
  - **Aceternity UI (`https://ui.aceternity.com/`):** Evaluated Bento Grid and Spotlight cards. Adopted editorial asymmetric Bento proportions; **rejected** heavy 3D perspective cards, aurora/neon glows, and particle backgrounds as incompatible with Contemporary Travel Editorial calm.
  - **21st.dev (`https://21st.dev/`):** Evaluated travel prompt composer & segmented pill navigation patterns; adapted clean multi-line composer with starter prompt chips and accessible submit states.

## 4. Typography Exploration
- **Evaluated Pairings:**
  1. `Playfair Display` + `Source Serif 4` — Too literary/monochrome for financial/budget UI.
  2. `Cormorant Garamond` + `Manrope` — High contrast, slightly thin hairlines at smaller mobile sizes.
  3. **`Fraunces` (Variable Display Serif) + `Plus Jakarta Sans` (UI Sans) + `JetBrains Mono` (Tabular/Financial & Code):** **Selected.** `Fraunces` provides warm, contemporary editorial character for hero and destination headlines; `Plus Jakarta Sans` ensures crisp legibility at 14–16px; `tabular-nums` keeps `₹` budget figures aligned. Loaded via `next/font/google` (self-hosted at build time by Next.js 16.4.6 so Docker runtime has zero external font dependencies).

## 5. Color Palette & Semantic Tokens
Anchored to the approved palette:
- **Deep Forest (`#122F29`):** Primary brand action, dark editorial contrast surfaces, primary CTAs.
- **Pine Green (`#164E43`):** Secondary brand accent, hover states, active route markers.
- **Warm Ivory (`#F6F4EE`):** Primary canvas background.
- **Terracotta (`#C97652`):** Editorial accent, active day ring, budget highlight.
- **Soft Sage (`#DCE8DC`):** Verified-within-budget badges, secondary tinted surfaces.
- **Charcoal (`#172522`):** Primary foreground text (contrast > 13:1 on `#F6F4EE` and `#FFFFFF`).
- **Muted Slate-Forest (`#4E5F5A`):** Secondary/supporting text (contrast > 5.8:1 on `#F6F4EE`).

## 6. Dependency & Security Audit (`source-map-js`)
- `npm ls source-map-js` confirmed `source-map-js@1.2.1` (`GHSA-68fv-2mgg-jv7q`, high severity ReDoS) enters solely through `@tailwindcss/postcss@4.1.17` -> `@tailwindcss/node@4.1.17` and `postcss@8.5.23` (build-time CSS compilation only; never bundled into browser JS or Next.js standalone runtime).
- Remediation: `source-map-js@>=1.2.2` resolves the advisory (`fixAvailable: true`); deferred to dependency-upgrade hardening rather than running `npm audit fix --force`.
- Zero new npm packages added in Phase 7.

## 7. Accessibility & Structure Plan
- **WCAG 2.2 AA Targets:** Semantic landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`), single `<h1>` per page, native `<button>`/`<a>` elements with `focus-visible` rings, `aria-label`/`aria-describedby` on prompt composer, `prefers-reduced-motion` honoured via CSS and MotionConfig.
- **Landing Page (`/`) Architecture:**
  1. `Navbar` (Roamora mark + wordmark, Explore, How it works, Features, My trips `/chat`, Start planning CTA, accessible mobile drawer).
  2. `HeroSection` + `TravelPromptComposer` (Full-bleed editorial Kerala backwaters photography with protective Deep Forest scrim, Fraunces headline *"Less planning. More exploring."*, multiline composer, 4 editable starter prompt chips, real session creation + safe `sessionStorage` one-time handoff to `/chat/[sessionId]`).
  3. `SuggestedJourneys` (*"Find your kind of adventure"* — asymmetric editorial grid for Kochi, Munnar, Alleppey, plus clearly labeled inspiration teasers).
  4. `ProductPreview` (Sanitized `demo_kerala_50k` 5-day ₹46,805 itinerary preview with interactive day selector, SVG budget donut, and route preview — clearly labeled as an illustrative verified example).
  5. `FeatureBento` (6-tile asymmetric editorial bento highlighting conversational planning, budget validation, companion personalization, connected travel intelligence, adaptable itineraries, and saved trips).
  6. `HowItWorks` (3 consumer-friendly steps without internal framework jargon).
  7. `FinalCTA` & `Footer` (Working navigation, transparent data/privacy notes for anonymous cookie sessions, no fake testimonials/socials).
- **Minimal Chat Foundation (`/chat` & `/chat/[sessionId]`):** Real session list, new session creation, one-time prompt handoff via `sessionStorage` (`client_request_id` idempotency), SSE status/clarification/itinerary/token rendering, and session persistence across refresh. Legacy itinerary & `WeatherCard` view preserved at `/legacy` for regression verification.
