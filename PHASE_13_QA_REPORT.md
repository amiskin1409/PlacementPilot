# Phase 13 functional QA · 16 December 2026

**Ready for owner review.** All eight requested gates passed on the final application code. Five new pytest cases and two assertions in the existing browser journey cover the fixes. Two optional private-document tests skipped. The review covers the local offline SQLite configuration.

## Checkout and data handling

The local branch was `main`, with HEAD and the local tracking reference at release commit `083d502dc1c49f4854fbb2b36b8b69b5bfd5b3b4`. Origin is the requested GitHub repository. The initial working tree contained an edited `src/pages/PreparationPlan.tsx` and untracked `FINAL_CLEAN_RELEASE_REPORT.md`. The summary correction was applied on top of the existing page edits. The prior report was preserved.

Reviewed the README, architecture, scoring methodology, Phase 12 QA, integration QA, final release audit and clean-release report. Each test command received an isolated SQLite configuration. Acceptance programs and Chrome smoke created their own temporary databases, and API fixtures used disposable accounts. Optional AI and live job providers were disabled. No application database reset, deployment, commit or push was performed.

## Executed gates

Python commands used the repository virtual environment, with UTF-8 output and pytest's cache provider disabled.

| Command | Before changes | Final |
| --- | --- | --- |
| `python -m pytest -p no:cacheprovider -q -rs` | 222 passed, 2 skipped, 12 subtests passed, 31.66 s | **227 passed, 2 skipped, 12 subtests passed**, 20.81 s |
| `python -m backend.acceptance` | PASS | PASS · two students, evidence, revisions, approval, selectable PDF and isolation |
| `python -m backend.acceptance_v2` | PASS | PASS · roadmap, timed tests, jobs, tracker, interview, dashboard and offline fallback |
| `python -m backend.acceptance_v3` | PASS | PASS · role rankings, ATS groups, rewritten PDF, unseen questions and provider switch |
| `python -m backend.evaluate` | Precision, recall and F1 1.0, median 0.352 ms | Same scores, median 0.184 ms. 18 synthetic profiles, 24 true positives, zero false positives or misses, structure 4/4 and requirements 4/4 |
| `npm.cmd run build` | PASS · 40 modules, bundle `index-Qzcd7QSR.js` | PASS · TypeScript and Vite, 40 modules, bundle `index-pB7s4IZl.js` |
| `python -m pip check` | PASS | No broken requirements |
| `python -m backend.browser_smoke` | PASS · 120 HTTP 200s | PASS · 119 HTTP 200s. Both runs recorded one expected anonymous workspace 401, one console error, zero transport failures and zero page exceptions |

## Defects and corrections

| Reproduction or observation | Correction and verification |
| --- | --- |
| A synthetic PDF containing `BuiltwithFastAPIandPostgreSQL` retained merged words. The prose repair also inserted a space inside a portfolio URL ending in `/assetallocation`. Detected column pages bypassed repair. | The reviewed-text pass accepts a complete dictionary segmentation anchored by a catalogue spelling, protects contact tokens and preserves detected column order. A generated PDF tests both review paths. Existing coordinate and two-column tests passed. |
| “Docker and Kubernetes are not required” promoted Docker to required. “Prior experience is not required, but only for interns” lost its restriction and could pass unconditionally. | Preserve grouped waivers for review, keep conditional qualifiers attached, and carry a standalone waived heading over its list. Affirmative requirements following a waiver still extract. |
| “Fresher / 0–1 years” produced a generic experience message. An employer exclusion containing “not open to freshers” could match the positive permission rule. | Explain the zero-to-upper-bound range and the candidate evidence needed. Keep exclusions and conditional waivers subject to verification. An unconditional employer permission still passes. |
| Pursuing a CS degree produced the same generic explanation as an unidentified discipline. “Completed coursework towards a bachelor’s degree” could satisfy a completed-degree check. A maximum percentage could pass the minimum-threshold calculation. | Report the named discipline and outstanding completion check separately. Require explicit award/completion wording for the supported CS bachelor's check. Send unsupported percentage operators to verification. Eligibility remains outside technical readiness. |
| The simulator summed catalogue resource hours while the optimizer used evidence state, prerequisite closure, confidence and custom hours. | Both use the same preparation schedule and count shared prerequisites once. The simulator reads effort settings for the owned analysis revision. It writes no results or progress. A separate API regression compares each returned bundle with its simulation at three budgets. |
| The Java preparation summary counted only SQL as requiring verification. It omitted Java’s project association and four academic/listed skills. | Reuse the mandatory breakdown from Analysis. Browser assertions verify six awaiting verification, including four academic/listed. Spring Boot, REST APIs and PostgreSQL are the three demonstrated mandatory slots. |

## Budget, strategy and persistence results

The existing synthetic Java fixture has **47.4% actual readiness**. Each budget uses seven days and the stated hours per week, default confidence, mixed mode and optional tasks enabled. Strategies with identical schedules share one option. This fixture uses the bounded search for larger targets. The small-target exhaustive reference test checks maximum-gain optimality separately.

| Available hours | Strategy | Scheduled hours | Hypothetical readiness |
| ---: | --- | ---: | ---: |
| 5 | Mandatory first / Project focused / Balanced | 5 | 53.8% |
| 5 | Maximum gain | 4 | 55.0% |
| 20 | Mandatory first / Maximum gain / Balanced | 19 | 67.8% |
| 20 | Project focused | 17 | 66.6% |
| 40 | Mandatory first / Maximum gain / Balanced | 40 | 81.6% |
| 40 | Project focused | 38 | 77.8% |

At five hours the first bundle selects Java and Git. Maximum gain selects SQL. Tests checked deterministic recalculation, prerequisite order, a shared foundation charged once, effort overrides and projections against the matching engine. Saved preferences round-tripped at all three budgets. Task progress survived sign-out/sign-in, stayed within its target and revision, and a stale revision returned 409. The strategy selector is local to the calculated result. Generating the selected roadmap saves the plan and its history.

Existing lifecycle tests compared workspace, analysis, insights, practice results and extracted PDF text before and after simulation or self-reported completion. None acquired new résumé evidence. A separate export test compared stored PDF bytes after a later approval and verified identical content.

## Student journey coverage

| Stage | Executed evidence |
| --- | --- |
| Registration, parsing, editing, recommendations | Headless Chrome registered a fictional student, uploaded a generated two-column PDF, reviewed and supplemented a résumé, saved it, searched ranked roles and inspected source excerpts at mobile and desktop widths. Parser tests also exercised document formats and normalization. |
| Target, ATS, gaps and roadmap | Chrome reviewed a notice, rejected an empty technical target, checked 47.4% readiness and the 58% target ATS estimate, simulated another career, selected preparation strategies, recorded progress and regenerated a roadmap. A revised target returned a 25% ATS estimate after reload. |
| Tailoring and export | Chrome approved edits, changed layout and ordering, downloaded compact and professional PDFs and checked their extracted content. Pytest covered all three layouts, immutable downloads, revision conflicts and historical reviews. |
| Practice and interview | Chrome submitted a timed test, inspected topic feedback and ran offline written-answer coaching. Acceptance and pytest covered session logging, question uniqueness, server-owned timing and answer scoring. |
| Jobs, tracker and isolation | Chrome imported a fictional opportunity, saved and tracked it, scheduled an interview, linked an approved PDF and reopened preparation. API tests checked another account's access to records and exports, invalid dates, stale revisions and persistence after login. |

## Files changed by this pass

- `backend/documents.py`, `backend/requirements_parser.py`, `backend/eligibility.py` — reviewed PDF repair, notice parsing and eligibility explanations.
- `backend/preparation.py`, `backend/routes/insights.py` — shared prerequisite and schedule costing.
- `src/pages/Analysis.tsx`, `src/pages/PreparationPlan.tsx` — simulator estimate label and complete evidence breakdown.
- `backend/test_phase13.py`, `backend/browser_smoke.py` — synthetic regressions and rendered summary assertions.
- `docs/SCORING_METHODOLOGY.md`, `ANTIGRAVITY_UI_HANDOVER.md`, `PHASE_13_QA_REPORT.md` — estimate semantics, frontend ownership and this release record.

## Limitations and remaining manual checks

1. The two skips were the pre-existing optional private-PDF fixtures. Exact reproduction on the originally observed private documents remains open. Locally inspect representative redacted PDFs with columns, tight glyph spacing, names, technical identifiers and hyperlinks. Compare raw text, reviewed sections and downloaded text. Dictionary repair is heuristic.
2. Review representative campus notices containing wrapped negative clauses, conditional waivers, degree equivalents and expected graduation dates. Confirm that ambiguous conditions remain visible to the student. The small synthetic evaluator measures its own fixtures and does not establish accuracy across arbitrary notices.
3. Print or inspect long standard, compact and professional exports in a second PDF viewer. Verify page breaks and link destinations, then reopen an older export from the tracker.
4. Chrome automation covered the local compiled client. Keyboard and screen-reader review on the owner’s devices, other browsers, PostgreSQL/Docker and configured external providers remain outside this run.
