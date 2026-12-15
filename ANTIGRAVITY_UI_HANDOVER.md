# PlacementPilot v1.0 UI handover

The student reviews one master résumé, creates a separate snapshot for each target, and approves a specific revision for export. Keep those three objects distinguishable on every screen. A student must be able to tell which target they are viewing, which facts support a score and what a button saves.

## Frontend map

React 19 and TypeScript run in a single-origin Vite application. The entry point is `src/main.tsx`. Its page state, selected analysis ID, global role and navigation callbacks connect the eight main pages. It also owns authentication, workspace refresh, the mobile drawer, keyboard dismissal and focus restoration. The selected global role can seed a new target. An existing analysis owns its reviewed requirements.

| Surface under `src/pages/` | What the student does | Preserve during layout work |
| --- | --- | --- |
| Dashboard | Resume an analysis, check events and progress | Empty-workspace actions and navigation to the associated object |
| Prepare | Upload or paste, review sections, correct omissions, save profile, compare role packs, review a notice | Editable source-backed fields, optional review clauses, role evidence, and explicit save/compare steps. Profile and Targets files also exist, but the mounted journey uses Prepare. |
| Analysis | Read ATS and readiness breakdowns, inspect evidence, simulate, review edits, tailor, download | Current target and revision, provenance, nullable scores, approval controls, preview, section and layout choices |
| PreparationPlan inside Analysis | Set days and hours per day/week, compare strategies and generate a roadmap | Budget units, prerequisites, current versus hypothetical scores, effort overrides, self-reported progress and per-revision settings |
| Roadmap | Follow ordered activities, report progress, recalculate and inspect history | Dependencies, carried-forward progress and selected historical revision |
| Practice and QuestionLibrary | Configure timed attempts, resume, submit, inspect feedback or browse exercises | Server deadline, pending answers, submit state and delayed answer reveal |
| Interview | Prepare a session, practise a written answer and log progress | Local feedback, optional external partner link and scheduling fields |
| Jobs and Tracker | Filter listings, import a notice, save, track stages, associate an approved PDF | Listing source, application ID, dates, history, and the exact selected export |

`src/components.tsx` provides Panel, FieldEditor, JourneySteps, MandatoryBreakdown, score visualizations, tags, and loading, status and error components. Reuse MandatoryBreakdown wherever the five mandatory evidence groups are displayed. `src/style.css` owns the responsive layouts, component classes and reduced-motion rules. `src/api.ts` defines response types and the same-origin request helper. It coalesces concurrent identical GETs and clears pending-read references on mutation. The production server serves `dist/` through `backend/serve.py`.

## Protected behavior

- **Evidence and scores.** Render server values from `backend/evidence.py`, `match.py` and `eligibility.py`. Distinguish technical readiness, keyword coverage, format, target-specific ATS estimate, eligibility and scored practice. Show missing information explicitly. Preserve alternative requirement groups, original excerpts, and academic, listed and indirect evidence labels.
- **Preparation.** `backend/preparation.py` computes feasible bundles, exercise hours and prerequisites. `routes/insights.py` supplies the read-only simulation and revision-scoped planner settings. A projection assumes future reviewed evidence. Checking off a task records self-reported progress. Keep the assumed evidence level visible and let the server calculate the projection.
- **Tailoring and exports.** Master profile edits, target decisions and approval are different actions. `backend/tailor.py` and `routes/review.py` control ordering, evidence-grounded changes and immutable approved snapshots. Link a tracked application to its stored export ID. Preserve revision and conflict handling when adding dialogs or moving buttons.
- **Sessions and privacy.** Use the existing same-origin API and session cookie. Preserve logout cleanup, owner-scoped endpoints and explicit submission for optional provider actions. Keep fonts, icons and required assets local so the core journey works offline.

## Where to improve presentation

Spacing, typography, responsive card order, navigation labels, empty states and evidence table layout can change within the existing components. Retain labelled form controls, visible keyboard focus, the skip link, status announcements and reduced motion. Long project excerpts, unfamiliar technical terms and validation errors need to wrap at phone widths. Keep an accessible text value beside each score graphic. Preserve the distinction between zero, unknown and loading.

## Verify a UI change

Build with `npm.cmd run build`, then run `.\.venv\Scripts\python.exe -m backend.browser_smoke` against that bundle. The smoke program starts its own disposable SQLite workspace and loopback server. Use fictional data. A DOM or wording change may require updating a semantic locator while retaining the behavior assertion.

At phone and desktop widths, use the keyboard to complete upload, edit, compare, simulate, generate a roadmap and approve an export. Check long excerpts, a missing optional group, a zero-hour plan and a stale revision. Reopen an application after approving a later résumé revision and confirm its original PDF still downloads. Backend ownership, scoring, practice deadlines and PDF immutability have dedicated pytest coverage.
