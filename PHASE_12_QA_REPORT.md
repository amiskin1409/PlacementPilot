# Phase 12 QA report

14 December 2026. Branch `main`, HEAD `e03cc5b` with the uncommitted Phase 5–12 working tree preserved. No commit, push, public deployment, live AI call, job-provider call or transmission of a real résumé was performed.

## Gate results

| Check | Result |
| --- | --- |
| `pytest -p no:cacheprovider -q -rs` | **219 passed, 2 skipped**, 12 subtests passed in 53.52 s |
| `python -m backend.acceptance` | PASS |
| `python -m backend.acceptance_v2` | PASS |
| `python -m backend.acceptance_v3` | PASS |
| `python -m backend.evaluate` | precision 1.0, recall 1.0, F1 1.0; 18 profiles; 4/4 structure; 4/4 requirements; median 0.894 ms |
| `npm run build` (`tsc --noEmit && vite build`) | PASS, 40 modules |
| `pip check` | no broken requirements |
| `python -m backend.browser_smoke` | PASS, final bundle `/assets/index-DR5WhtHv.js`, 118 API 200s and one expected 401 |
| Custom breakpoint/keyboard audit | PASS at 360/390/768/1280/1440 across eight pages on the final bundle `/assets/index-DR5WhtHv.js` |
| `git diff --check` | clean |

The two skips are the pre-existing optional private-PDF fixtures, not new failures. The baseline was 218 passed; the one added test covers the new professional export layout.

## What changed

### Dashboard and workflow hierarchy

- The dashboard gained a **Next up** panel that merges application deadlines, assessment dates, interview dates and next steps with planned mock interviews. Events are sorted by date and overdue items are marked.
- The roadmap panel is always rendered, with either the current plan and progress bar or an actionable empty state.
- Jobs and roadmap empty states now provide working actions instead of dead ends.
- The backend dashboard payload adds `interview.upcoming` with `role`, `role_name`, `scheduled`, `interviewer` and `days`. It reads the existing `interview_sessions` table; scoring, evidence and matching code was not changed.
- The journey roadmap action is guarded against a missing analysis.

### Responsive and accessibility

- Added a **Skip to content** link, a focusable `<main id="main-content">`, and focus hand-off only when the page actually changes. The browser title updates per page.
- The primary nav is labelled, the mobile menu exposes `aria-expanded` and `aria-controls`, and the boot/loading states now announce `role="status"`, `aria-live="polite"` and `aria-busy="true"`.
- Added a 430px breakpoint that collapses the readiness, metric, filter, section-picker and mini grids to one column and tightens page/panel padding.
- Wrapped the approved-PDF comparison table in a horizontal scroll container.
- Added `.pill.info` and a schedule notice style; retained `prefers-reduced-motion` and `:focus-visible` handling.
- This is targeted verification, not WCAG 2.2 certification. A full auditor pass, zoom testing up to 400%, forced-colors mode and a screen-reader matrix were not run.

### Résumé customization

Verified in `src/pages/Analysis.tsx` before changing anything:

- manual project ordering via **Move up** and `project_order`;
- per-section include/exclude checkboxes;
- standard and compact PDF layouts;
- approved-export creation and byte-identical historical downloads.

Added a third ReportLab layout, **Professional** (centred header, accent rule, tighter margins, slightly larger heading treatment). Standard and compact output paths are unchanged. Approved exports remain keyed by the existing hash over owner, analysis, revision, template and selected sections, so a new template cannot alter an old export.

New regression test `test_professional_template_export_is_immutable` checks that the PDF returns, contains the Projects heading, reuses the same export id on a repeat POST, and returns identical bytes.

### Learning-resource audit

All 62 curated URLs in `backend/data/resources.json` were requested with an HTTP GET from the project environment.

| Finding | Action |
| --- | --- |
| 60 URLs returned 2xx/3xx | Kept |
| `https://www.baeldung.com/spring-microservices` returned 404 | Replaced with the verified `https://spring.io/microservices`; platform changed to Spring |
| `https://www.tableau.com/learn/training` returned 403 to the automated client | Kept; this is bot protection, not a 404. Flagged for manual browser re-check |

No URL was invented and no resource claim was added.

### Deployment and architecture documentation

- Audited `Dockerfile`, `compose.yaml`, `.dockerignore`, `.github/workflows/verify.yml`, `requirements.txt`, `requirements.lock.txt`, `Start Placement Pilot.cmd` and `.env.example`.
- `requirements.txt` listed neither version of the HTTP client that `backend/job_sources.py` and `backend/llm.py` import. Added `httpx>=0.28,<0.29`, matching the lock file. (`httpx2` remains installed/environment-specific and is not in the lock.)
- Rewrote `docs/DEPLOYMENT_GUIDE.md` with the verified local path, fresh install, configuration table, container caveat, CI steps, safe backup/restart, production checklist and troubleshooting.
- Expanded `docs/ARCHITECTURE.md` with topology, flow, module responsibilities, data/migration rules, auth isolation, frontend layout, invariants, Phase 12 additions and extension points.
- README now links both guides and documents the schedule panel, professional layout and verification commands.

## Breakpoint and keyboard audit method

A disposable Playwright script (kept outside the repository) started the compiled client on a temporary SQLite database, registered a synthetic account, saved the demo résumé, then visited Dashboard, Prepare, Analysis, Roadmap, Practice, Interview, Jobs and Tracker at each of 360, 390, 768, 1280 and 1440 pixels. It asserted:

- `document.documentElement.scrollWidth <= window.innerWidth` after each page settled;
- the skip link is the first Tab stop after a reload and becomes visible;
- Enter on the skip link moves focus to `#main-content`.

All 40 page/width combinations passed with no horizontal overflow. Representative screenshots were written to the ignored `local_tests/phase12-screens/` folder for local review.

This complements `backend.browser_smoke`, which exercises the populated journey, mobile navigation, Evidence tab, simulator, live-interview feedback, profile refresh and PDF export path at 390/1280 pixels.

## Regression inventory

- Existing behaviour retained: evidence levels, role fit, ATS heuristic, review revisions, practice scoring, tracker lifecycle, ownership checks and immutable exports.
- No migration was added; schema remains through `014_approved_exports.sql`.
- No API contract was removed. The dashboard payload is additive.
- One new pytest case covers only the new layout. No existing expectation was weakened.

## Residual risks and honest limits

- Docker/PostgreSQL, hosted GitHub Actions, HTTPS/TLS, secure cookies and reverse-proxy behaviour were not exercised in this checkout.
- PostgreSQL-specific migration and performance behaviour is outside this audit.
- The Tableau resource needs a manual browser check; the automated 403 is inconclusive.
- Accessibility work is targeted and evidence-based, not a formal conformance audit.
- Live model quality and live job-provider responses remain unmeasured; no keys were configured.
- The app is still intended as a local single-user workspace; multi-worker session/rate-limit design is not included.
- The three older backends on 8010/8012 (and the current preview on 8013) were not restarted by this work. Follow `RELEASE_CHECKPOINT_QA.md` for the safe restart procedure.

## Artifacts

- `PHASE_12_COMPLETION_STATUS.md` — milestone log.
- `PHASE_12_QA_REPORT.md` — this report.
- `OPENCODE_FINAL_COMPLETION_REPORT.md` — handover summary.
- `FINAL_MANUAL_VERIFICATION_CHECKLIST.md` — human checklist.
- `docs/DEPLOYMENT_GUIDE.md`, `docs/ARCHITECTURE.md`, `README.md` — updated guides.
- `RELEASE_CHECKPOINT_QA.md` — staged manifest extended with the Phase 12 files and `requirements.txt`.
