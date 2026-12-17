# Phase 14 — Accessibility QA Report

**Date:** 16 December 2026

## Verified accessibility controls

- **Skip link & landmark focus:** Pressing `Tab` on initial load focuses `.skip-link` (`Skip to content`), jumping to `<main id="main-content" tabIndex={-1}>`. Page transitions restore focus to `#main-content` without scrolling past the top.
- **Navigation semantics:** Primary navigation uses `<nav aria-label="Primary" id="primary-nav">` with `aria-current="page"` on the active route, `aria-expanded` / `aria-controls` on the mobile menu button, and `Escape` key + backdrop dismissal.
- **Collapsible sidebar & theme controls:** Sidebar collapse button exposes `aria-label` and `aria-pressed`; theme selector uses `role="group" aria-label="Color theme"` with `aria-pressed` on Light, Dark, and System buttons.
- **Auth password toggle:** Password visibility button exposes `aria-label="Show password"` / `"Hide password"` and `aria-pressed`.
- **Live regions & alerts:** Loading states (`Loading`, `SkeletonBlock`, `.boot`) announce `role="status"`, `aria-live="polite"`, and `aria-busy="true"`; errors use `role="alert"`.
- **Charts & progress:** `Radar`, `Ring`, `Sparkline`, and `Bar` include `role="img"` / `role="progressbar"` with descriptive `aria-label` and `aria-valuenow` attributes alongside visible text values.
- **Reduced motion:** `@media (prefers-reduced-motion: reduce)` collapses all CSS transitions/animations and `CountUp` skips frame interpolation.

## Scope & remaining manual checks

- Automated checks verified DOM semantics, keyboard focus order, and zero console/page errors in headless Chrome. Full screen-reader matrix testing (NVDA/JAWS/Narrator) and 400% browser zoom testing remain recommended manual checks.
