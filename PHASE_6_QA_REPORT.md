# Phase 6 · Adaptive roadmaps

The existing Roadmap page and endpoints now schedule a selected Phase 5 strategy. Previously the generator assigned every gap to a week regardless of budget. The new generator follows the optimizer’s dependency-ordered schedule, splitting work across dates using fractional daily capacity. Days, daily or weekly hours, local calendar deadline, and optional goals are editable. Unfinished work can be rescheduled from today. Completed and skipped activities survive regeneration within an analysis revision; skipped foundations defer dependent work. A difficult topic or incorrect practice answer can add a half-hour review when capacity remains.

**Contracts.** POST /api/analyses/{id}/roadmap accepts the preparation preferences, strategy and optional expected analysis revision. It creates a new historical plan in the existing owner-scoped roadmaps table. Older request bodies still work; their target-level activity includes foundation milestones and effort. GET /api/roadmaps?analysis={id} returns history. PATCH /api/roadmaps/{id} accepts status, difficulty, spent hours and optional expected plan revision. Conflicting updates return 409. The phase adds no tables. Previously saved plans remain readable. Practice accepts an optional exact canonical topic for scored technical or coding questions.

**Learning content.** Each activity has an ID derived from its requirement and chosen option, a reason, current evidence, prerequisites, concrete exercise, deliverable and completion criterion. Existing curated resources carry skill, level, type, effort, access status and verification metadata. External links were not independently checked this sprint. Every task also has offline guidance. Scored answers are reported separately from self-reported completion and actual readiness. No practical artifact is automatically graded.

**Implementation.** backend/roadmap.py, backend/routes/roadmap.py, backend/routes/practice.py, backend/main.py, src/pages/Roadmap.tsx, src/pages/PreparationPlan.tsx, src/pages/Practice.tsx, src/api.ts, src/main.tsx, backend/test_phase6.py and backend/browser_smoke.py.

**Tests.** The 7/14/30/60-day and custom zero-hour fixtures checked daily and total capacity. Tests covered shared and alternative prerequisites, unknown-resource fallback, fully demonstrated targets, revision-aware preservation of completed and skipped work, difficulty reviews, malformed requests, conflicting updates, independent targets and ownership. Full pytest: 153 passed, two optional private-PDF skips. All three acceptance suites, evaluator, build and pip check passed after restoring the legacy target-level activity shape.

**Local latency.** Five runs on a synthetic Java target using Windows, CPython 3.14 and disposable SQLite. Median / max milliseconds: generation 8.782 / 10.576; resource lookup 0.001 / 0.003; scheduling 0.066 / 0.088; recalculation 9.554 / 10.388; progress GET 3.628 / 5.189; generation POST 11.651 / 12.254.

**Manual check.** In Analysis → Skill gaps, set five hours, select a strategy and generate its roadmap. Expand an activity, log time and mark it completed. Reload and recalculate with less time. Check historical progress, remaining effort, timeline, and unchanged résumé readiness. Open a topic assessment where offered.

**Limits.** The schedule assumes evenly distributed availability, including weekends. Time estimates describe an exercise. Changing a strategy or budget reruns the optimizer; retained completed activities consume no new scheduled hours. A revision checkpoint uses spare capacity. Resource access and learner mastery require independent verification.

Stage 2 passed. Budgeted schedule, resource fallback, progress history, adaptive review and topic practice are implemented. Chrome verified the selected bundle → roadmap → complete → reload → recalculate → practice flow on disposable port 65167, PID 20000, 82 successful API responses and zero page or transport errors. Stage boundary: 153 passed, 2 private-PDF skips, all required programs passed. Phase 7 is the next checkpoint.

## OpenCode verification (2026-12-13)

Re-ran the Phase 6 suite and the compiled browser journey without changing the scheduler. Seven/fourteen/thirty/sixty-day and zero-hour fixtures still respect daily capacity and total budget, preserve completed/skipped activities across a revision, keep unknown-resource fallback offline and isolate targets. Full suite at this checkpoint: 163 passed, two optional private-PDF skips. Browser asset index-CNLFspNH.js passed on disposable port 58113 (PID 8812) with 84 successful API responses, the expected initial 401, zero transport failures and zero page exceptions. The Phase 7 work only extends review/draft/PDF behaviour and does not alter roadmap generation.

## Independent continuation verification

All seven Phase 6 cases passed again in the integrated tree. Chrome generated the selected strategy, saved an activity, reloaded it, recalculated future activities and opened practice. The application tracker can reopen the roadmap for the exact target attached to an approved PDF. See SPRINT_INTEGRATION_QA_REPORT.md for the combined gate.
