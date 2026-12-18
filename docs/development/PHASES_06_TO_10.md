# Development Phases 6–10: Practice, Interview & Tailoring

## Phase 6 QA

*Source: `development/PHASE_6_QA_REPORT.md`*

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

## Phase 7 QA

*Source: `development/PHASE_7_QA_REPORT.md`*

## Outcome

A saved analysis can now produce a deterministic tailoring draft for its own
target. Existing projects are reordered by evidence already present in the
reviewed résumé, existing skill entries are normalised and de-duplicated, exact
duplicate lines are removed, and the draft shows a before/after ATS comparison
against the same target. Every change reuses the existing per-analysis approval
workflow and applies only to the target-scoped PDF. The master profile, actual
readiness and all reviewed facts are unchanged.

This is deliberately a foundation, not unrestricted AI rewriting. No new
factual claim, metric, employer, date or technology is generated.

## Starting point

The handover audit found no Phase 7 implementation. `backend/review.py` already
built a plus/minus/edit list and a rewritten draft from stored facts, and
`backend/evidence.py` already supported approved `fact:`, `order:` and
`bullet:` proposals. Phase 7 extended that machinery instead of creating a
second résumé system.

## Implemented behaviour

### Project relevance ordering

`backend/tailor.py` scores each reviewed project block from:

- supported mandatory evidence (demonstrated > mentioned),
- supported preferred evidence,
- the role pack's `projectFocus` set where a catalogue pack matches, and
- concrete implementation lines quoted from the project itself.

Every reviewed project is preserved. Only the order changes. For the synthetic
fixture the Java target keeps the Portfolio Management Platform first while the
ML target moves the fraud-detection project first. Both results retain all three
projects and their original lines. The Tailored résumé view exposes the original
and proposed order, the reason, quoted evidence and **Restore original order**.

### Skill normalisation and ordering

Existing skill lines keep their category label. Items inside each line are:

- converted to the catalogue spelling when an alias matches
  (`postgres` → `PostgreSQL`, `rest api` → `REST APIs`),
- de-duplicated case-insensitively, and
- ordered by target relevance while preserving first-seen order on ties.

Unrecognised but reviewed skills such as a custom widget name survive. Skills
absent from the résumé are never inserted. A missing required skill appears in
`tailoring.excluded` with the reason that no supporting evidence exists.

### Content preservation

Header, summary, coursework, skills, projects, experience, education,
achievements and certifications remain present. Education, coursework and
certification lines are copied unchanged apart from exact duplicate removal.
Project titles and stack lines stay attached to their project.

### Conservative wording

The Phase 4.1 review already suggests tidy wording and keeps measurement
prompts outside exported content. Phase 7 adds only safe, reviewable changes:
technology spelling normalisation and exact duplicate removal. Approved
project-order and skill-order proposals are also applied. The tailored PDF is
never given invented text.

### Approval and comparison

The new proposals use the existing keys:

| Key | Effect |
| --- | --- |
| `order:projects` | Apply the evidence-ranked project order. |
| `order:skills` | Apply skill normalisation, de-duplication and order. |
| `dedupe:<section>` | Remove exact duplicate lines from one section. |

`order:` and `dedupe:` proposals carry `reason`, `evidence` and `section`
metadata. The Tailored résumé panel shows original/proposed content and uses the
existing checkbox approval plus a single **Restore original order** action.
The review payload also reports an ATS estimate before and after and explicitly
states that career readiness is unchanged.

### PDF

The existing ReportLab path is reused. Both exports were re-extracted in tests:

- `/api/analyses/{id}/resume.pdf` shows the suggested draft,
- `/api/analyses/{id}/pdf` applies only approved proposals.

Tests verify selectable text, education/Computer Science, coursework and
certifications, project titles/stacks, no unsupported skills and no coaching
placeholder.

## Contracts and data model

No new endpoint or database table was added. `GET/POST
/api/analyses/{id}/review` now returns `tailoring` and review format **10**.
`GET /api/health` therefore reports `review_format: 10`. Cached format-9
reviews are deliberately invalidated and rebuilt. The migration set is
unchanged: `001`–`005` and `010_preparation_tasks.sql`.

## Modified files

- `backend/tailor.py` (new)
- `backend/evidence.py`
- `backend/review.py`
- `backend/routes/review.py`
- `backend/main.py`
- `backend/test_phase7.py` (new)
- `backend/browser_smoke.py`
- `src/api.ts`
- `src/pages/Analysis.tsx`
- `README.md`
- `docs/SCORING_METHODOLOGY.md`
- this report and the sprint/handover documents

## Verification results

### Automated suites (actual)

| Command | Result |
| --- | --- |
| `python -m pytest -p no:cacheprovider -rs` | **163 passed, 2 optional private-PDF skips**, 12 subtests passed |
| `python -m backend.acceptance` | PASS |
| `python -m backend.acceptance_v2` | PASS |
| `python -m backend.acceptance_v3` | PASS |
| `python -m backend.evaluate` | 24 true positives, 0 false positives/negatives; 4/4 structure and 4/4 requirements |
| `npm run build` | PASS; asset `index-CNLFspNH.js` |
| `python -m pip check` | No broken requirements |

`backend/test_phase7.py` contains 10 independent cases:

1. role-dependent project relevance,
2. stable/repeatable ordering,
3. skill normalisation, de-duplication and unknown-skill preservation,
4. missing required skills reported but not inserted,
5. education/certification/coursework preservation,
6. prompt injection treated as text,
7. no invented metrics,
8. approval → tailored PDF → restore,
9. independent targets and cross-user isolation,
10. historical review rebuilt in the current format.

### Browser verification (actual)

Headless Chrome against the compiled client on a disposable SQLite database:

- test process **8812**, disposable port **58113**, asset
  **index-CNLFspNH.js**;
- **84** API responses with status 200 plus the expected initial
  unauthenticated `/api/workspace` 401;
- zero transport failures, zero page exceptions; the single console error is
  the expected 401;
- the journey exercised the new **Deterministic tailoring** panel, approval of
  skill ordering, restore-original-order and desktop/mobile overflow checks;
- the complete earlier journey (upload, review, target revision, ATS, interview,
  preparation strategy, roadmap, practice) still passed.

### Live server

Port 8010 served review format **10**, preparation version **1**, roadmap version
**2** and asset `index-CNLFspNH.js`. The stale worker was recycled only after
confirming zero established connections; the replacement worker was **26824**.
No live account write was performed.

## Performance

Seven runs per operation, Windows, CPython 3.14, Intel Core i5-1334U. Median /
maximum milliseconds:

| Operation | Java fixture | ML fixture |
| --- | ---: | ---: |
| Relevance + skill plan | 8.508 / 8.881 | 7.734 / 8.489 |
| Full tailoring proposal (incl. after-ATS) | 65.403 / 69.390 | 63.063 / 66.528 |
| Review build | 70.208 / 73.650 | 67.229 / 69.486 |
| Report + proposals + tailored sections | 92.385 / 98.652 | 87.147 / 92.776 |

The after-ATS comparison accounts for most of the full-proposal cost. Review
payloads are cached per analysis revision, so it is paid when the review is
built rather than on every read. Reusing one evidence report in `present()`
avoids the previous duplicate `report`/`proposal`/`version` calculations.

## Limits

- Ordering is presentation only. Readiness and evidence credit do not change.
- The foundation supports relevance ordering and restore; arbitrary manual
  project ordering is not exposed.
- LLM paraphrasing with factual-claim validation, DOCX export and large
  templates remain deferred.
- ATS before/after uses the existing heuristic; an unchanged estimate is valid
  because no factual content was added.
- Learning-resource URLs were reused from the existing catalogue and were not
  network-verified this sprint.

## Manual verification

1. Open a saved analysis and choose **Tailored résumé** (step 6 of 6).
2. Inspect **Deterministic tailoring**: original and proposed project order,
   skill spelling, ATS before/after and unchanged readiness.
3. Approve **Order and normalise existing skills**. The proposed skills move
   above the approval panel.
4. Download the tailored PDF and confirm the approved order is present and that
   education, coursework, certifications and project stacks survive.
5. Select **Restore original order** and confirm the final preview returns to
   the reviewed order.
6. Confirm the master profile in **Prepare** is unchanged.

## Independent continuation verification

The original download rendered the latest target on demand. There was no permanent version for an application to reference. Migration 014 and backend/routes/review.py now store the exact selected sections, target ID, revision, template, creation time and verified PDF bytes. An explicit approval in Analysis creates the export. Repeating that selection returns the same ID. An outdated target revision returns HTTP 409. All history reads require the owning account.

The export screen previews the approved lines, allows project reordering and section inclusion, and supplies standard and compact single-column layouts. An additional comparison runs the existing ATS checks on the original and the exported selection, including required/preferred coverage and changed formatting checks. The proposed Java ordering alone scored 58 before and 58 after. Selecting only coursework and education reduced the estimate in the regression fixture. These are presentation choices and add no practical evidence.

The previous exclusion code used a coarse missing flag for SQL. The authoritative verification state now produces “Related evidence requires verification before adding this skill.” Review format 11 invalidates cached format 10 recommendations. The Java and ML fixtures put different projects first. The master and a second target survive approvals and restoration.

Both original download routes and saved exports compare extracted PDF text to the selected source in order, ignoring layout whitespace and normalizing Unicode. The bundled font supports the accented names exercised by the tests. An unrenderable character, hidden formatting control or known coaching placeholder can block export with HTTP 422. Arbitrary scripts and fonts have not been certified. Dictionary checks for embedded instructions have limited coverage. Source text is escaped and no PDF text is executed.

Ten Phase 7 tests and three export/tracker integration cases passed. They include historical review refresh, byte-identical historical retrieval after editing, stable project ordering, rejection of duplicate project indices, ownership checks, accented multi-page text and the coursework/education selection. Chrome approved an edit, changed project order and template, downloaded a selectable PDF containing coursework and certification, displayed the approved comparison and restored the original order.

## Phase 8 QA

*Source: `development/PHASE_8_QA_REPORT.md`*

Completed and verified in the local offline configuration. The implementation uses backend/opportunities.py, backend/routes/jobs.py, migration 011 and src/pages/Jobs.tsx. Manual import previews the parsed requirements, accepts reviewed groups and creates an owned target from the opportunity. Fixture opportunities are labelled as samples. Configured providers remain optional.

Acceptance v3 initially lost a saved provider listing from the saved-only results after refresh. Deduplication had chosen a similar unsaved sample before applying the saved filter. The list now scopes candidates first and gives saved records priority. The regression passes with a mocked provider. Normalization now retains eligibility rules and the full multiline notice. Creating an analysis preserves eligibility and deadline details, and an explicitly cleared required group remains empty. Positive eligibility clauses are reported as met. Indirect skills can be shown for verification.

All ten Phase 8 cases passed, including normalization, unknown fields, deduplication, filters, import, saved jobs, owner isolation, recommendation, eligibility and target creation. Chrome imported a fictional vacancy, filtered to personal imports, bookmarked it and tracked it. No external vacancy feed was contacted. See SPRINT_INTEGRATION_QA_REPORT.md for the combined gate.

## Phase 9 QA

*Source: `development/PHASE_9_QA_REPORT.md`*

Completed and verified locally across backend/assessment.py, backend/interview_prep.py, backend/routes/practice.py, the interview routes and the Practice and Interview screens. The catalogue supports aptitude and technical sets, role/topic/difficulty selection, per-topic grading, attempt history and evidence-grounded interview prompts. Answer keys and explanations are returned after submission. Code practice never executes student code on the application server.

The old implementation recorded a late flag but still graded answers newly supplied after the deadline. The browser now saves selections while the attempt is open. The server checks ownership, question membership, option range, attempt status and the deadline. Late submission grades the selections already received. A second submission returns the first completed result. In the two-question expiry regression only the pre-deadline answer earned credit, although both correct answers were sent after expiry.

All nine Phase 9 regressions passed. Browser automation opened practice from a roadmap, submitted a quantitative test and displayed the topic breakdown. The earlier interview leg submitted a written practice answer and displayed structural feedback. Timing enforcement requires successful delivery to the server. Offline or disconnected edits can be lost at expiry. The tests used local fixtures and offline interview guidance.

## Phase 10 QA

*Source: `development/PHASE_10_QA_REPORT.md`*

Completed and verified locally. OpenCode supplied the status lifecycle, basic application routes, event table and dashboard counters. The continuation added separate deadline, assessment and interview dates, frozen résumé selection, company/role editing, company/stage filters, event history, target preparation navigation and a dashboard schedule. The primary changes are in migration 014, backend/routes/jobs.py, backend/routes/dashboard.py, src/pages/Tracker.tsx, src/pages/Dashboard.tsx and src/main.tsx.

Applications created from listings inherit a supplied vacancy deadline. The date fields can be changed or cleared independently. Invalid dates roll back the edit. The tracker and dashboard share the schedule calculation and omit terminal applications from upcoming events. Owner validation takes place before an export can be attached. Existing application records and earlier free-text references remain in the database. Historical PDF bytes survive later edits and can be downloaded from an application.

Synthetic API tests created a saved application, updated the company and stage, cleared an assessment date, checked two remaining dashboard events, closed the application, verified cross-account denial and signed back in to retrieve the selected revision. Account deletion was tested only on the disposable fixture, including dependent event and export rows. Chrome imported and tracked a job, selected its approved résumé, saved an interview date and followed the link to the matching target roadmap. No employer was contacted.
