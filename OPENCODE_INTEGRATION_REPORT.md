# OpenCode integration report

Date: 2026-12-13 · Project: PlacementPilot · Baseline: `e03cc5b` with the
uncommitted Phase 5 tree. Nothing was committed, pushed, reset or cleaned.

## 1. What Codex had already completed

- Phase 5 skill-gap analysis, preparation planner, dependency graph, exact and
  bounded bundle search, career comparison, progress persistence and the two
  preparation tables.
- Phase 5 Stage 1 correction: transitive-foundation counting so a feasible
  React option beats an infeasible Next.js option.
- Phase 6 adaptive roadmap connected to the selected preparation strategy:
  budgeted schedule, 7/14/30/60-day and custom horizons, resource fallback,
  completed/skipped preservation, difficulty reviews, canonical-topic practice,
  roadmap history and progress.

These implementations were preserved. No competing roadmap or preparation
engine was created.

## 2. What OpenCode implemented

- `backend/tailor.py`: deterministic, evidence-based project ranking; skill
  normalisation, de-duplication and ordering; exact duplicate-line removal;
  before/after ATS comparison; missing-skill exclusion reasons.
- Approval integration: `order:projects`, `order:skills` and `dedupe:<section>`
  proposals in the established approval namespace, applied by
  `evidence.version` to the target-scoped PDF.
- Review format **10** with a `tailoring` payload and automatic rebuild of
  format-9 caches. Legacy approvals and the revised-success story remain valid.
- Tailored résumé UI: original/proposed project and skill order, move reasons,
  quoted evidence, ATS before/after, unchanged readiness, excluded skills and a
  single **Restore original order** control.
- `backend/test_phase7.py` (10 cases), browser-smoke tailoring coverage and the
  Phase 7 documentation.

## 3. Confirmed defects fixed

| Defect | Correction |
| --- | --- |
| A project-order approval applied bullet edits by list index, so reordering could edit the wrong line or raise. | `evidence.version` now matches the approved bullet by text and skips absent lines. |
| Every analysis read rebuilt the evidence report multiple times (`report` + `proposals` + `version`). | `present()` computes one report, passes it to proposals and passes those proposals to `version`. |
| A cached review with an older shape would lack tailoring fields. | Review format was deliberately raised to 10; `_cached` rebuilds older payloads. |
| No deterministic per-role project ordering existed in the review draft. | Added evidence-ranked ordering with role-focus weighting. |

No smart-quote or behaviour-only test was added to hide a failure.

## 4. Modified files

Backend: `backend/tailor.py` (new), `backend/evidence.py`, `backend/review.py`,
`backend/routes/review.py`, `backend/main.py`, `backend/test_phase7.py` (new),
`backend/browser_smoke.py`.

Frontend: `src/api.ts`, `src/pages/Analysis.tsx`.

Documentation: `OPENCODE_HANDOVER.md`, `OPENCODE_INTEGRATION_REPORT.md`,
`PHASE_5_QA_REPORT.md`, `PHASE_6_QA_REPORT.md`, `PHASE_7_QA_REPORT.md` (new),
`DEVELOPMENT_SPRINT_STATUS.md`, `README.md`, `docs/SCORING_METHODOLOGY.md`.

## 5. Database migrations

None added or changed. The existing set remains `001_workspace.sql`,
`002_preparation.sql`, `003_prepare.sql`, `004_application_links.sql`,
`005_interview_focus.sql` and `010_preparation_tasks.sql`. Phase 7 stores nothing
new; approved proposals live inside the analysis snapshot as before.

## 6. API changes

No new route. Existing contracts gained additive review data:

- `GET/POST /api/analyses/{id}/review` → `format_version` starts with 10 and the
  payload includes `tailoring`.
- `PATCH /api/analyses/{id}` already accepted `action: "approval"`; it now also
  accepts `order:projects`, `order:skills` and `dedupe:<section>` keys.
- `GET /api/health` now reports `review_format: 10` alongside preparation 1 and
  roadmap 2.

Ownership (404), stale revision (409) and invalid preference (422) behaviour is
unchanged.

## 7. Tests executed and actual results

| Check | Result |
| --- | --- |
| Full pytest | **163 passed, 2 skipped**, 12 subtests |
| `backend.acceptance` | PASS |
| `backend.acceptance_v2` | PASS |
| `backend.acceptance_v3` | PASS |
| `backend.evaluate` | 24 true positives, 0 false positives, 0 false negatives; structure 4/4; requirements 4/4 |
| `npm run build` | PASS, asset `index-CNLFspNH.js` |
| `pip check` | No broken requirements |

The two skips are the optional private-PDF fixtures
(`test_career_analysis.py` and `test_resume_parsing.py`); they are not failures.

## 8. Browser verification

Headless Chrome against the compiled client and a disposable SQLite database:

- process **8812**, port **58113**, asset **index-CNLFspNH.js**;
- **84** API responses with status 200 and the expected initial unauthenticated
  `/api/workspace` 401;
- zero transport failures, zero page exceptions;
- one console error corresponding to the expected 401;
- tailoring flow verified: open Tailored résumé → inspect order/ATS → approve
  skill ordering → restore original order;
- mobile overflow checked at 390 px and desktop at 1280 px.

Live server on 8010: review format 10, preparation 1, roadmap 2, asset
`index-CNLFspNH.js`, replacement worker 26824. The stale worker was recycled
only after confirming no established connection. No live account writes.

## 9. Remaining bugs

No known failing behaviour in the implemented scope. Two watch items:

- The ATS before/after comparison is heuristic; identical scores are expected
  when only presentation changes.
- Project ranking depends on the curated role `projectFocus`; a custom target
  falls back to its mandatory skills, which is documented existing behaviour.

## 10. Incomplete functionality

- Complex LLM paraphrasing with factual-claim validation.
- DOCX export and large templates.
- Arbitrary manual project ordering (only relevance ordering and restore are
  exposed).
- Network verification of curated learning-resource URLs.
- Phase 8 external job integrations were not started.

## 11. Next tasks for Codex

1. Add optional factual-claim validation if LLM rewriting is enabled.
2. Consider a manual drag/reorder option backed by the same proposal keys.
3. Verify curated external resource URLs over the network.
4. Keep review format and cached payloads synchronized on any further additive
   review fields.

## 12. Exact commands to resume

```powershell
cd "C:\Users\HP\Desktop\Placement Pilot"
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -rs
.\.venv\Scripts\python.exe -m backend.acceptance
.\.venv\Scripts\python.exe -m backend.acceptance_v2
.\.venv\Scripts\python.exe -m backend.acceptance_v3
.\.venv\Scripts\python.exe -m backend.evaluate
npm.cmd run build
.\.venv\Scripts\python.exe -m pip check
$env:BROWSER_CHANNEL="chrome"; .\.venv\Scripts\python.exe -m backend.browser_smoke
```

Start or restart the local server without touching unrelated processes:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.serve:app --host 127.0.0.1 --port 8010 --reload --reload-dir backend
```

Verify `http://127.0.0.1:8010/api/health` reports `review_format: 10`,
`preparation_version: 1`, `roadmap_version: 2`.
