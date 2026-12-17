# Phase 15B.1 — Final Job Discovery UX Refinement Report

**Branch:** `feature/phase-15-jobs`
**Baseline:** `ac9e7f5`
**Date:** 2026-12-17

---

## 1. Refinements Implemented

### Job Discovery Layout
- **Reduced vertical space above job listings:** Consolidated the separate freshness banner and header tag into a single compact `.jobs-head-meta` strip in `.page-head`, and moved `More filters`, `Preferences`, and `Add opportunity` into a single compact `.jobs-toolbar-actions` bar inside the search panel.
- **Jobs as primary focus:** On desktop (`1280×900`), the first row of matched job cards (titles, match rings, tags, eligibility, descriptions, and proven/missing skills) is now immediately visible in the initial viewport.
- **Compact expandable panels:** `More filters`, `Preferences`, and `Add opportunity` (manual job import) expand inline inside `.jobs-controls` only when toggled, preserving keyboard accessibility (`aria-expanded`) and existing test selectors.

### Mobile Experience
- **Full-width search & stacked filters:** At `<= 640px`, `.jobs-filters-row` stacks into a single column with `width: 100%` inputs/selects and `42px` minimum touch targets.
- **Mobile card actions:** `.job-actions` switches to a 2-column grid with the primary `Apply on official site` / `Company careers` CTA spanning full width.
- **Overflow prevention:** Applied `min-width: 0` and `overflow-wrap: anywhere` to `.jobs-card .job-head` titles and company/location lines. Verified zero horizontal overflow (`scrollWidth <= innerWidth`) at `360px`, `390px`, `768px`, `1280px`, and `1440px`.

### Shared-Header Integration Note (Reported Without Modifying Shared Files)
- In mobile viewports (`390px`), the shared `.topbar` in `src/style.css` / `src/components.tsx` wraps the `+` (`New target`) primary button onto a second row below the theme switcher and `Quick test` icon button when the role eyebrow (`SOFTWARE ENGINEER`) wraps to two lines.
- **Recommended shared-header follow-up (for main integration):** Set `white-space: nowrap` / `text-overflow: ellipsis` on `.topbar .eyebrow` and allow `.topbar-actions` to keep the theme toggle, `Quick test`, and `+` button on a single compact row at `360px`–`390px`.

### Student-Friendly Language
- Replaced internal `"Phase 4 parser"` reference with `"PlacementPilot extracts required and preferred skills locally without contacting the source URL."`
- Replaced technical duplicate message (`"duplicate opportunity record(s) hidden by provider id, canonical URL or exact title/company/location/type"`) with concise student-friendly copy: `"{N} duplicate job(s) hidden"`.
- Clarified source tags (`Sample`, `Imported`, `Greenhouse (<Company>)`) and unknown salary (`Salary not disclosed`).

### Duplicate Prevention Fix (Requisition IDs)
- **Defect found & fixed in [backend/opportunities.py](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/backend/opportunities.py):** Previously, `dedupe()` merged two listings with the same `(title, company, location, employment_type, deadline)` even when they came from a live provider with **different valid requisition IDs** (`external_id`).
- **Fix:** `dedupe()` now retains distinct live-provider requisitions (`provider not in ("", "fixture", "manual")` with distinct `external_id` and distinct canonical `apply_url`), while still merging repeated `(provider, external_id)`, matching canonical `apply_url`, and `Bengaluru`/`Bangalore` duplicates without distinct live requisition IDs.
- **Regression test added:** `test_dedupe_preserves_distinct_requisitions_and_merges_duplicates` in [backend/test_phase15b.py](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/backend/test_phase15b.py).

---

## 2. Visual Evidence (`local_tests/phase15b1-screenshots/`)

All 14 screenshots were captured via headless Chromium against the compiled production bundle:
- `desktop-light-initial.png` — Desktop Light initial viewport (`1280×900`)
- `desktop-dark-initial.png` — Desktop Dark initial viewport (`1280×900`)
- `desktop-light-full.png` — Full-page Light capture from scroll position 0
- `desktop-dark-full.png` — Full-page Dark capture from scroll position 0
- `desktop-light-cards.png` — Desktop Light complete job cards
- `desktop-dark-cards.png` — Desktop Dark complete job cards
- `mobile-light-cards.png` — Mobile Light complete job cards (`390×844`)
- `mobile-dark-cards.png` — Mobile Dark complete job cards (`390×844`)
- `state-expanded-explanation.png` — Expanded eligibility, score breakdown & preparation activities
- `state-advanced-filters.png` — Expanded advanced filters
- `state-manual-import.png` — Expanded manual job import form
- `state-saved-jobs.png` — Saved jobs view
- `state-empty-results.png` — Empty results state with Clear filters action
- `state-provider-failure.png` — Mocked HTTP 429 provider failure preserving curated listings

---

## 3. Verification Results

| Gate | Result |
| --- | --- |
| `npm.cmd run build` | Passed (`tsc --noEmit` + Vite, 2,253 modules transformed) |
| `pytest -p no:cacheprovider -q -rs` | `252 passed, 2 skipped, 12 subtests passed in 329.21s` (2 skips are optional private-PDF tests) |
| `python -m backend.acceptance` | Passed |
| `python -m backend.acceptance_v2` | Passed |
| `python -m backend.acceptance_v3` | Passed |
| `python -m backend.evaluate` | Passed (Precision 1.0, Recall 1.0, F1 1.0 on 18 profiles; Structure 4/4; Requirements 4/4) |
| `python -m pip check` | Passed (`No broken requirements found.`) |
| `python -m backend.browser_smoke` | Passed (128 HTTP 200s, 1 expected anonymous 401, 0 transport failures, 0 page exceptions; Light & Dark contrast checks passed) |
| `git diff --check` | Passed (exit code 0) |

---

## 4. Git State

```text
$ git branch --show-current
feature/phase-15-jobs

$ git status --short
 M .env.example
 M backend/job_sources.py
 M backend/opportunities.py
 M backend/routes/jobs.py
 M src/api.ts
 M src/pages/Jobs.tsx
?? PHASE_15B_JOBS_REPORT.md
?? backend/test_phase15b.py
?? src/jobs.css
(plus PHASE_15B1_REFINEMENT_REPORT.md)

$ git diff --stat
 .env.example             |   8 +-
 backend/job_sources.py   | 299 +++++++++++++++++++++++++------
 backend/opportunities.py | 239 ++++++++++++++++++++++---
 backend/routes/jobs.py   |  42 ++++-
 src/api.ts               |  23 ++-
 src/pages/Jobs.tsx       | 456 ++++++++++++++++++++++++++++++-----------------
 6 files changed, 812 insertions(+), 255 deletions(-)
```
