# Product Refinements — Roamora Phase 9

## 1. Navigation Order Correction
- **Defect:** Landing-page navigation previously ordered links as `Explore → How it works → Features`, which did not match the vertical order of sections (`#explore` → `#features` → `#how-it-works`).
- **Fix:** Consolidated navigation links in `frontend/lib/landingNav.ts` (`LANDING_NAV_LINKS`) in exact vertical order: **Explore → Features → How it works**, shared across desktop `Navbar`, mobile navigation drawer, and `Footer`.
- **Verification:** Playwright verified progressive scroll positions (`727px < 2420px < 3717px`).

## 2. Start Planning Anchor-Scroll Bug
- **Root Cause:** Clicking `Start planning` (`href="#plan-composer"`) scrolled `#plan-composer` to `y = 0`, placing the `<textarea>` (`y = 17.16px`) directly behind the `64px` sticky navbar (`phase9-scroll-before.png`). On narrow mobile (`320px`), collapsing the static-flow mobile nav drawer simultaneously with scrolling shifted document height by ~280px.
- **Fix:**
  - Added `scroll-padding-top: 5.5rem` in `frontend/app/globals.css` and `scroll-mt-24` / `scroll-mt-20` on section anchors.
  - Added `scrollToPlanComposer()` in `frontend/lib/landingNav.ts` measuring `<header>` height dynamically, honoring `prefers-reduced-motion`, and calling `textarea.focus({ preventScroll: true })`.
  - Changed `#mobile-nav-panel` in `Navbar.tsx` to `absolute inset-x-0 top-full` so opening/closing the mobile menu never shifts document scroll coordinates.
- **Verification:** Across `320px`, `390px`, `768px`, `1024px`, `1440px`, and `1920px`, `textarea_y` landed cleanly at `102px–106.2px` below the `65px` sticky header (`phase9-scroll-after.png`).

## 3. Hero & Workspace Polish
- Lightened the hero backdrop gradient (`from-[#122F29]/70 via-[#122F29]/55 to-[#122F29]/88`) to reveal more of the Kerala backwaters imagery while preserving high text contrast.
- Switched the workspace shell to `h-[100dvh]` for mobile browser viewport stability.
