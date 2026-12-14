# Phase 5 · Skill-gap analysis and placement preparation

## Outcome

Analysis → **Skill gaps** generates a preparation plan for the selected saved vacancy or role template. Students can compare what fits their available hours, see why each requirement needs attention, inspect compatible project work, track progress and compare career paths. The planner runs offline. On the synthetic Java target, five hours gives two useful choices: clarify Java and verify Git (five hours, projected 53.8%), or verify SQL (four hours, projected 55.0%). Current readiness is 47.4% in both cases.

## Starting point and architecture audit

Development started on a clean working tree at local commit `e03cc5b`. The Phase 3 and 4 reports, scoring methodology, README and implementation were reviewed. The original roadmap reproduced a 159-hour, 12-step plan for the Java fixture at five hours per week. It divided all steps into weeks and estimated hours from learning resources. It had no hard budget, no selection among feasible subsets and no comparison of the value of those subsets. The existing simulator could evaluate named assumptions but repeated a complete insight calculation. The roadmap remains available for longer-term study.

| Existing component | Phase 5 use |
| --- | --- |
| Student profile, reviewed analysis and revision | Load the owned saved snapshot. Historical targets retain the résumé they were created with. |
| Evidence engine, skill catalogue and match rows | Reuse canonical identity, provisional identity, matched alternatives, evidence level, source lines, project boundaries and Phase 4.1 coaching. |
| Role packs, project evidence and readiness breakdown | Compare the existing 37 packs and reuse the existing calibrated score and observed project credit. |
| Review and dashboard | Existing review format 9 and dashboard routes continue to work. The planner opens from the selected Analysis view. |
| Submitted practice attempts | Count first-seen, correct, on-time technical and coding answers by exact canonical topic using the existing aggregation. |
| Optional AI provider | No Phase 5 request invokes a model. Untrusted résumé and notice text is treated as data. No inference service, key or network call is needed. |
| Caching | Request-local tokenization and an evidence index are shared across candidates and career comparisons. Recommendations and projections are recomputed. No cross-request recommendation cache or AI output is persisted. |

## Classification and evidence

Each row includes a canonical or provisional ID, required/preferred status, alternatives, chosen option, primary state, excerpt when available, reason, action, exercise, prerequisites, estimated hours and hypothetical improvement. Unsupported requirements have an empty excerpt. Verified topic performance is a separate assessment record on the row.

| Document state | Preparation action | Default effort range |
| --- | --- | --- |
| Demonstrated | Retain the evidence. Exclude from learning bundles. | 0 h |
| Project-associated | Identify the part personally implemented and demonstrate it. | 1–2 h |
| Listed | Verify the claim through a practical exercise. | 2–4 h |
| Indirect | Check the relationship and verify the specific skill. | 2–5 h |
| Academic | Turn coursework into a runnable implementation or coding assessment. | 3–7 h |
| Unsupported mandatory | Build a bounded implementation in a compatible project or try a standalone exercise. | 5–11 h with a project, otherwise 6–14 h |
| Unsupported preferred | Offer an optional enhancement. | Same effort rules as mandatory |
| Correct topic assessment | Show the question-based result separately from practical implementation. | No résumé credit |

Confidence selects the low end, rounded midpoint or high end. An explicit per-requirement hour estimate takes precedence. A non-target foundation exercise defaults to three hours. Each future project exercise also carries an estimate, which can differ from the time to clarify an existing claim. These estimates cover one deliverable, not mastery. Unsupported custom requirements remain eligible for a standalone exercise.

## Dependencies, priorities and selection

The versioned dependency catalogue uses canonical skill IDs. Strict dependencies are planning prerequisites for learning unsupported skills. Recommended groups provide educational context, and helpful relationships identify compatible projects. A group can accept alternatives. Validation rejects unknown IDs, self-edges, repeated edges and cycles across strict alternatives. Dependencies never change employer requirements. Evidence clarification and verification can use existing work without first completing a new learning chain.

The planner chooses one concrete option per requirement, preferring documented evidence, then stronger evidence level, fewer unmet strict prerequisite groups and lexical order. For strict foundations it prefers supported options and options already being planned. Shared foundation exercises are charged once. Ready tasks are ordered by priority within each topological layer.

The displayed priority is the sum of these factors. Each task shows its own contributions.

- 100 for a mandatory requirement and 20 for an immediate prerequisite of mandatory work.
- Ten times the marginal readiness gain divided by task hours.
- Four for a listed or indirect claim that can be verified, three for compatible project work and two when the task alone fits the budget.

Priority orders recommendations. Bundle selection evaluates complete feasible schedules under separate strategy objectives. Available hours are the whole hours in the smaller of the study-day allowance and the inclusive deadline window, using the browser's local UTC offset. A same-day deadline can use today's allowance. Zero hours produces an empty plan. Past deadlines and out-of-range estimates are rejected.

| Strategy | Objective, in order |
| --- | --- |
| Mandatory first | Maximize mandatory slots addressed, then projected gain. |
| Maximum gain | Maximize combined projected gain, then mandatory slots addressed. |
| Project focused | Maximize tasks connected to existing projects, then mandatory coverage and gain. |
| Balanced | Gain + twice mandatory coverage + project count, with an extra count for the preferred practice/project mode, then mandatory coverage. |

Ties prefer fewer hours and use deterministic task names. Identical winning bundles share a single strategy option. Optional targets can be excluded; a prerequisite of mandatory work may still be scheduled. Selected, remaining mandatory, optional and deferred work are all reported.

For up to eight eligible target candidates the search enumerates feasible subsets with prerequisite closure. It is exact for the selected alternatives, effort assumptions and strategy objective. Beyond eight, the union of the best ten partial bundles per strategy is retained at each step. This bounded search can miss a better combination. The limits are named parameters in `preparation.bundles`; the API supports up to 200 target slots. The independent five-slot reference found a best projected readiness of 45.6%. Exact search and an intentionally narrow two-wide beam both reached 45.6% in this case.

Each feasible set is evaluated by the same `match.project_readiness` used by the existing simulator endpoint. It overlays hypothetical evidence on the reviewed rows, preserves demonstrated credit, and calls the readiness component calculation shared with actual analysis. Phase 5 assumes a future reviewed implementation; it awards no credit for entering a preference or checking a progress box. Observed project relevance stays fixed. There is no summation of individually rounded gains.

For n candidates, v task nodes and e strict links in a bundle, exact search visits at most 2^n subsets; the beam considers up to roughly 4 × width partial states per iteration. Each scored candidate includes prerequisite scheduling, priority-ordered topological layers and a linear pass over target rows. Sorting candidates for pruning adds ranking overhead. The role comparison shares evidence scans across the union of mandatory slots. These trade-offs keep common targets interactive without a trained model or a persistent score cache.

## Project work, career transitions and progress

Project matching scans reviewed project blocks for the chosen skill and curated compatible technologies. Direct overlap and a concrete activity increase preference. The interface quotes the matched line, names the anchors, and gives a future exercise, expected artifact, verification method, hours and hypothetical gain. A Java implementation can support adding JUnit; an unrelated project falls back to a standalone exercise. Project recommendations never enter the résumé or exported PDF.

Career comparison uses two catalogue roles and the same historical résumé. A shared slot has at least one technology option in common with the source role. The comparison shows reusable evidence, new mandatory and preferred slots, alternative groups, estimated additional and total remaining mandatory exercise hours, destination readiness and a projection for the selected bundle. A shortlist orders other roles by remaining mandatory exercise hours. This estimate excludes prerequisite time and job-market conditions. The planner gives one concrete alternative per slot; it does not globally search every possible technology substitution.

Self-report statuses are Not started, In progress, Completed (self-reported) and Awaiting verification. Only supported scored practice produces a verified topic-check result. Practical implementation still needs reviewed evidence. The existing question bank does not execute or grade submitted projects. Historical progress is scoped to the owning student, analysis and revision. Editing or refreshing a target starts a new revision's plan.

## API, compatibility and files

| Operation | Contract |
| --- | --- |
| GET `/api/analyses/{id}/preparation` | Returns current revision, saved preferences or null, and task progress. |
| POST to the same resource | Accepts revision, days, hours, daily/weekly period, optional deadline and UTC offset, confidence, mode, optional-skill inclusion, effort overrides and an optional pair of catalogue roles. Saves preferences and returns tasks, summary, budgets, bundles and comparison. |
| PATCH to the same resource | Accepts revision, reviewed actionable skill and self-report status. Returns the stored status. |
| GET `/api/health` | Adds `preparation_version: 1`. Review format remains 9. |

Ownership failures return 404, stale revisions return 409, invalid preferences return 422. The existing simulator URL and response shape remain available. The migration adds two preparation tables. No student, snapshot or review schema is replaced. The client discards displayed projections on preference changes and remounts on target/revision changes.

Implementation files: `backend/preparation.py`, `backend/data/preparation_dependencies.json`, `backend/migrations/010_preparation_tasks.sql`, `backend/match.py`, `backend/routes/insights.py`, `backend/main.py`, `src/pages/PreparationPlan.tsx`, `src/pages/Analysis.tsx` and `src/style.css`. Verification and documentation: `backend/test_phase5.py`, `backend/browser_smoke.py`, `README.md`, `docs/SCORING_METHODOLOGY.md` and this report.

## Verification results

| Scenario | Observed result |
| --- | --- |
| A, Java | SQL verification, Java implementation clarification, academic OOP/DSA, listed Git, optional preferred technologies and a JUnit opportunity in the portfolio project. |
| B, ML | ML Engineer, Applied AI Engineer and MLOps Engineer comparisons reused reviewed model evidence and quoted project lines. |
| C–E, unrelated, complete and alternative targets | Unrelated work yielded standalone exercises. A fully demonstrated target had no learning tasks or gain. Java/Python, React/Angular and PostgreSQL/MySQL each occupied one slot. |
| F, time budgets | 0, 5, 20, 40 and 100 hours respected the cap. The Java maximum-gain projections were respectively 47.4%, 55.0%, 67.8%, 81.6% and 86.8%. |
| G–H, graph and optimization | Cycle, unknown and duplicate-reference checks passed. React preceded Next.js; Java was charged once for shared foundations. Exact results matched exhaustive comparison. Combined and mention-level projections matched independent full insight recalculation. |
| I–J, privacy and historical targets | Two users and two targets remained isolated. A version 7 review fixture did not affect planning. Changing the master profile did not change the historical plan until explicit refresh. Approved PDF text, actual insights, snapshot and submitted practice result matched before and after planning. |
| K–L, input and future work | Empty targets, unknown skills, negation, aspiration, keyword repetition, embedded instructions, invalid time and timezone boundaries were exercised. Future project ideas remained outside the stored profile. |

All three acceptance suites passed. Pytest reported **145 passed and 2 skipped**, including 18 new Phase 5 cases. The two optional private-PDF fixtures were unavailable. The offline evaluator reported 24 true positives, zero false positives or negatives, and four out of four each for structure and requirement fixtures. TypeScript and the Vite production build passed. Pip reported no broken requirements.

The compiled Chrome journey used a disposable SQLite database on port **52800**, process **26028**, with asset **index-DD1xu3uS.js**. It exercised login, upload, review, target selection, Skill gaps, time preference validation, strategy calculation, project evidence, career comparison, progress, practice navigation, zero-hour recalculation and desktop/mobile overflow checks. It recorded 69 successful API responses, the expected initial unauthenticated workspace request, zero transport failures and zero page exceptions.

Port **8010** initially still advertised only review format 9 despite a pending Windows Uvicorn reload. With no established connections, the idle worker was recycled under its existing listener. The replacement worker **2412** exposed preparation version 1 and all three preparation methods in OpenAPI. The port served the same JavaScript asset bytes as the tested build. The previous 8011 server also reports preparation version 1. Read-only verification found unchanged master profile and saved analysis digests, one existing session before and after, and zero preparation rows in either new live table. All automated writes used disposable databases.

## Performance measurements

Seven calls per operation on Windows, CPython 3.14.3, Intel Core i5-1334U. Columns show median / maximum milliseconds. API values include authenticated FastAPI TestClient dispatch, planning, career comparison and SQLite preference persistence. Component measurements use an already reviewed snapshot. These are local functional benchmarks.

| Operation | 5 slots, 4 candidates, exact | 30 slots, 26 candidates, beam |
| --- | ---: | ---: |
| Gap classification | 0.255 / 0.300 | 1.645 / 2.004 |
| Priority ranking | 0.009 / 0.016 | 0.052 / 0.084 |
| Dependency ordering | 0.006 / 0.015 | 0.008 / 0.026 |
| Individual projection | 0.012 / 0.019 | 0.023 / 0.033 |
| Bundle optimization | 0.369 / 0.403 | 6.610 / 7.500 |
| One project recommendation | 0.020 / 0.034 | 0.019 / 0.048 |
| Career comparison | 7.277 / 7.686 | 6.985 / 7.782 |
| End-to-end API | 12.226 / 18.947 | 22.636 / 23.972 |

## Limits and manual verification

Estimates and compatibility relationships are curated planning assumptions. A short exercise provides evidence to review, without guaranteeing proficiency or employment. A large-target strategy is approximate. Custom requirements can have limited project matches, prerequisites or assessment-bank coverage. Long-term curriculum generation remains a separate roadmap function. Browser verification used synthetic accounts and Chrome; no authenticated automation was run against the student's live workspace.

1. Open a saved analysis on port 8010 and select **Skill gaps**.
2. Enter seven days and five hours per week, then calculate. Inspect a priority explanation and its quoted evidence.
3. Compare strategies and a destination role. Inspect a future project deliverable and the time charged for its foundations.
4. Change the budget to zero and recalculate. The selected schedule should be empty and the projection should equal current readiness.
5. Change a task's progress, reopen the target and verify that the saved status returns. Open Practice or Roadmap for follow-up.


## Sprint Stage 1 · Passed

With 13 hours and an unsupported Next.js or React requirement, equal direct-prerequisite counts previously selected Next.js and missed a feasible bundle. Option selection now counts distinct transitive foundations in the curated acyclic graph. React fits in 13 hours. Other technology choices remain locally selected before bundle search. Full boundary run: 146 pytest passed, two optional private-PDF skips; acceptance 1–3, evaluation, build and pip check passed. Chrome passed on disposable port 58779 (PID 17636), no transport or page errors. Live 8010 advertised review 9, preparation 1, the preparation resource and index-DD1xu3uS.js. No live account writes. Next checkpoint: adaptive roadmap.

## OpenCode verification (2026-12-13)

Re-ran the current tree without changing the optimizer. Phase 5 tests passed (zero-hour, 5/20/40/100-hour budgets, shared and strict prerequisites, alternative skills, exact and beam search, career comparison, progress isolation, historical targets and PDF/readiness preservation). Full suite at this checkpoint: 163 passed, two optional private-PDF skips. The Stage 1 transitive-foundation fix remains active. No new Phase 5 defect was reproduced, so no scoring weight or selection rule was changed. Phase 7 later reused the Phase 5 target selection only through existing review and readiness data.
