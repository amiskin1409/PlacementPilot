# Development Phases 11–14: Tracker, UI/UX & Release Readiness

## Phase 11 Implementation Plan

*Source: `development/PHASE_11_IMPLEMENTATION_PLAN.md`*

## Current behavior

Both running servers reported rules mode with the configured model name `gpt-4o-mini`. Neither used a live model during this checkpoint. There is one provider adapter in `backend/llm.py`, using OpenAI-compatible chat completions. It defaults to OpenAI and accepts a custom endpoint, including a local compatible server. The endpoint and model are configurable. There is no separate DeepSeek-specific runtime integration in these paths.

| Feature | Present behavior | Main gap |
| --- | --- | --- |
| Summary suggestion | `evidence.summary_suggestion` sends reviewed skills, project titles, degrees and experience. New recognized skills are rejected. Approval is required. | A synthetic mock claimed leadership of 54 engineers for four years. The suggestion passed with no such source. A numeric summary produced an AttributeError. Approval and keyword checks alone do not validate claims. |
| Review rewrite and bullet polish | `review._llm_rewrite` and `routes/ai.py` let the provider select locally generated edits by index. Emails and phone-like text are redacted on this path. | A locally generated edit can remove a collaboration qualifier such as “helped”. Validate the change in responsibility even when all nouns already exist. |
| JD suggestions | The requirements endpoint redacts contacts and accepts only terms quoted in the referenced clause. | A verbatim term may still occur in a negated, optional or eligibility-only clause. Preserve context through approval. |
| Interview preparation | `interview_prep._ai_order` accepts valid, unique indices, appends remaining local prompts and falls back to the original order. | Reopening the same role can repeat the request. Generated local prompts can contain project names before the provider sees them. |

ATS, readiness, evidence classification, role ranking, preparation optimization, roadmaps, project ordering, PDF generation, job matching, grading and interview answer rubrics have deterministic code paths. Preserve these as the authorities. Changing the wording of a suggestion must never award evidence credit.

## Implementation order

1. **Ground summaries in source facts and validate response types.** Start in `backend/evidence.py`, `backend/main.py`, `backend/llm.py` and `backend/test_resume_parsing.py`. Build a short list of eligible statements from the current reviewed sections, each with its source line, evidence state and supported qualifiers. Have the adapter select statement IDs and render the sentences locally. Require the expected JSON types and bounds; return the existing no-suggestion state on invalid output. Preserve the user's explicit approval. Acceptance requires rejection of the fabricated leadership example, unsupported employers, dates, quantities, deployment, new qualifications and claims that listed skills were demonstrated. Malformed data must yield a controlled fallback. Opening or rejecting a suggestion must leave the profile, ATS and readiness unchanged.
2. **Validate the other suggestion paths and minimize outbound data.** Update `backend/routes/ai.py`, `backend/review.py`, `backend/interview_prep.py` and the existing Phase 4 and 9 tests. Keep locally rendered choices, retain responsibility qualifiers and associate requirement suggestions with clause polarity and source. Send only the fields required by each operation. Reuse contact redaction for any remaining free text. Acceptance requires preserved attribution, correct handling of “Docker is not required”, intact source spans, rejection of invented IDs and a captured mock request free of fixture contacts. Test that ranking returns every original interview question exactly once.
3. **Bound repeated work and concurrency.** Instrument the adapter and `backend/routes/review.py` first. The current adapter performs synchronous HTTP calls with a 20-second HTTPX timeout, no configured retry and exception-to-rules fallback. That timeout applies to HTTP operations; it is not a single end-to-end budget. A review may invoke project and experience selection sequentially while its database transaction is open. Standalone polish and interview ranking can repeat on identical input. Existing review persistence already keys by analysis/revision and checks review format, taxonomy and provider/model identity. Reuse it. Move provider I/O outside the write transaction, recheck ownership and revision before publishing, and coalesce identical in-flight calls. Start with a bounded in-memory cache of validated selection IDs keyed by owner, operation, input digest, evidence revision, prompt/validator version and provider/model. Set TTL and size limits; keep transient failures out of the success cache. Acceptance requires one provider call for concurrent identical requests, a miss when grounding or model changes, zero cross-user reuse, explicit refresh semantics, and no stale write during a revision race.
4. **Measure reliability before enabling broader use.** Extend `backend/test_audit.py`, `backend/test_career_analysis.py`, `backend/test_resume_parsing.py`, `backend/test_phase4.py` and `backend/test_phase9.py`. Existing tests cover timeout/private logging, basic summary skill rejection, quoted clauses and bounded index selection. Add a synthetic claim-level matrix with supported and unsupported facts, malformed response shapes, partial outages, redaction, duplicate calls and concurrent revision changes. Record call counts, latency percentiles, timeout/fallback rates and cache hits using synthetic fixtures. Compare cold/warm review and interview requests; the network and transaction concerns above are source findings, not measured production bottlenecks. Release criteria are zero unsupported accepted claims on the negative fixture set, supported cases retained, no calls when disabled, no raw prompts in logs and a passing offline suite. Use mocked provider responses in CI. An operator-approved live evaluation can follow separately.

Scope at this checkpoint was inspection, two mocked probes and planning. No provider was contacted and no Phase 11 application code was changed.

## Phase 11 QA

*Source: `development/PHASE_11_QA_REPORT.md`*

The optional provider selects locally defined statements, edits and coaching choices. The adapter defaults to the configured OpenAI-compatible model and accepts separate LLM_MODEL_WORDING, SUMMARY, REQUIREMENTS, INTERVIEW and FEEDBACK overrides (each prefixed LLM_MODEL_). Examples are in .env.example. Disabled configuration requires no account, key or network access.

Review format 12 invalidates older generated coaching. An approved export remains a frozen artifact. Existing project approvals are revision-checked; editing project source clears index-based bullet approvals for that target. The polish panel can approve an eligible source-bound suggestion using the existing approval endpoint. The PDF comparison and historical-download paths still use the approved snapshot. Optional summaries are extractive and require approval. Without a provider the summary retains its existing manual-entry state. Other features retain their local wording, questions, scores and coaching.

The synthetic example “I built a script in order to test 12 local cases” produced “Built a script to test 12 local cases.” Browser automation approved it for one target, downloaded and extracted that text and checked that it did not enter the master. Alternatives that add technologies or qualifications have no renderer operation. Standalone draft generation also stopped promoting a mentioned technology into the skills section and placing a confirmed fact into Projects without export approval.

Interview feedback now exposes reference-concept coverage, relevance and reasoning prompts, behavioral structure and a next action. A rare-class classifier answer that specifically says accuracy alone is sufficient receives a targeted correction. Optional AI prioritizes existing guidance without receiving the answer. The interface identifies offline versus AI-selected coaching. Feedback affects preparation focus only. It does not grade arbitrary technical answers.

All acceptance programs and the compiled browser journey passed. See AI_EVALUATION_REPORT.md for negative cases and FINAL_INTEGRATION_QA_REPORT.md for gate results. Live model quality and natural-language factual entailment outside the closed edit grammar remain unevaluated.

## Phase 12 Completion Status

*Source: `development/PHASE_12_COMPLETION_STATUS.md`*

Working file for the final routine pass. It records what was audited, what changed and what was verified. It is updated after each milestone.

## Baseline (before any Phase 12 change)

- Branch `main`, HEAD `e03cc5b`, upstream `origin/main`.
- Existing uncommitted work from phases 5–11 preserved; no reset, no commit, no push.
- `pytest -p no:cacheprovider -q -rs`: **218 passed, 2 skipped** (private-PDF tests).
- `npm run build`: succeeds (`tsc --noEmit && vite build`).
- `/api/health` announces review format 12, AI version 2, tracker version 2.
- Migrations present through `014_approved_exports.sql`.

## Milestones

### A — Professional UI/UX, dashboard hierarchy, workflow context

Status: complete; verified by the Chrome smoke test and the breakpoint audit.

- Dashboard now surfaces a single **Next up** panel that merges application deadlines/next steps with scheduled planned interviews, shows overdue items and gives an empty-state action. The former application panel was only rendered when applications existed.
- Dashboard roadmap panel is always present: it renders the plan when one exists and an actionable empty state when it does not.
- Defensive guard on the "Open roadmap" journey step so it never dereferences a missing analysis.
- Jobs empty state on the dashboard now offers a "Complete your profile" action.
- Loading component announces `role="status"`, `aria-live="polite"` and `aria-busy="true"`.
- Shared `StatusMessage` component added for busy/note feedback.
- Section headings in shared components normalised (`h3.subhead` instead of an orphan `h4`).
- Backend dashboard now returns `interview.upcoming` (planned sessions with `role`, `role_name`, `scheduled`, `interviewer`, `days`) computed from the existing `interview_sessions` table. No scoring or evidence algorithm changed.

### B — Responsive, accessibility, loading and error states

Status: complete; no horizontal overflow at 360/390/768/1280/1440 across eight pages, skip-link focus verified.

- Added a visible-on-focus **Skip to content** link; `<main>` is focusable (`tabIndex={-1}`) and receives focus on page change, with the document title updated per page.
- Primary navigation labelled; mobile menu button now has `aria-controls="primary-nav"` and `aria-expanded`.
- Added a 430px breakpoint so readiness, metric, filter and mini grids collapse to one column on small phones; page and panel padding tighten.
- Added `.table-wrap` horizontal scroll container for the approved-PDF comparison table.
- Added `.pill.info` and `.notice-row` styles used by the dashboard schedule.
- Existing `prefers-reduced-motion`, `:focus-visible` and alert patterns retained.

### C — Résumé customization verification and minimal safe addition

Status: complete; verified in the compiled journey and with a focused pytest.

- Verified in `src/pages/Analysis.tsx`: manual project ordering (`Move up`), per-section include/exclude checkboxes, standard/compact layout selection, approved-export creation and immutable PDF bytes.
- Added a **Professional** PDF layout (centred header, accent rules, serif-style spacing) to `backend/routes/review.py` and the layout select. Standard and compact output paths are unchanged; frozen exports are still keyed by hash and immutable.
- Added one regression test (`test_professional_template_export_is_immutable`) for the new layout only.

### D — Learning-resource URL audit

Status: complete.

- Checked all 62 curated URLs in `backend/data/resources.json` with an HTTP GET from the project environment.
- 60 returned a 2xx/3xx response.
- `https://www.tableau.com/learn/training` returned 403 to an automated client; the page is kept because the block is bot protection, not a missing page. It should be re-checked manually in a browser.
- `https://www.baeldung.com/spring-microservices` returned 404. It was replaced with the verified `https://spring.io/microservices` (still titled "Microservices with Spring", now attributed to Spring). No URL was invented and no resource claim was added.

### E — Deployment configuration audit and guide

Status: complete.

- Audited `Dockerfile`, `compose.yaml`, `.dockerignore`, `.github/workflows/verify.yml`, `requirements.txt`, `requirements.lock.txt` and the launcher scripts.
- `requirements.txt` imported `httpx` in backend code but did not list it; added `httpx>=0.28,<0.29` to match the lock file and the actual imports.
- Rewrote `docs/DEPLOYMENT_GUIDE.md`: verified Windows/SQLite path, fresh install, configuration table, container caveat, CI steps, safe backup/restart, production checklist and troubleshooting. No public deployment was performed.

### F — Architecture documentation

Status: complete.

- Expanded `docs/ARCHITECTURE.md` with runtime topology, end-to-end flow, backend module responsibilities, data/migration rules, auth isolation, frontend layout, invariants, Phase 12 additions and extension points.
- README now links the architecture and deployment guides and describes the schedule panel, professional PDF layout and new verification commands.

### G — Regression and smoke testing

Status: complete.

- Full pytest: **219 passed, 2 skipped** (the extra test is the new professional-layout export test; the two skips remain the private-PDF cases).
- `backend.acceptance`, `backend.acceptance_v2`, `backend.acceptance_v3`: all pass.
- `backend.evaluate`: precision 1.0, recall 1.0, F1 1.0, 4/4 structure and 4/4 requirement cases, median 0.894 ms.
- `pip check`: no broken requirements.
- `npm run build`: passes.
- `backend.browser_smoke`: PASS on the compiled client (118 API 200s, one expected 401, no transport or page errors).
- Custom breakpoint/keyboard audit: PASS at 360/390/768/1280/1440 across eight pages on the final bundle; skip link is the first Tab stop and moves focus to `#main-content`.

### H — Final reports

Status: complete.

- `PHASE_12_QA_REPORT.md`, `OPENCODE_FINAL_COMPLETION_REPORT.md` and `FINAL_MANUAL_VERIFICATION_CHECKLIST.md` created.
- `FINAL_DEVELOPMENT_STATUS.md`, `RELEASE_CHECKPOINT_QA.md`, `README.md`, `docs/ARCHITECTURE.md` and `docs/DEPLOYMENT_GUIDE.md` updated.
- No commit, push, public deployment, live AI call or real-résumé transmission was performed.

## Phase 12 QA

*Source: `development/PHASE_12_QA_REPORT.md`*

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

## Phase 13 QA

*Source: `development/PHASE_13_QA_REPORT.md`*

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

## Phase 14 UI/UX Report

*Source: `development/PHASE_14_UI_UX_REPORT.md`*

**Date:** 16 December 2026
**Direction approved:** Direction A — Indigo & Teal Career Analytics with complete Light, Dark, and System theme support
**Dependency added:** `lucide-react` (approved by owner)

## Executive summary

Transformed the PlacementPilot frontend into a cohesive Indigo & Teal Career Analytics workspace with persistent Light, Dark, and System theme switching, anti-flash theme initialization, a collapsible desktop sidebar, crisp SVG iconography (`lucide-react`), skeleton loading states, and refined visual hierarchy across all mounted modules. All Phase 13 functional corrections, backend logic, database contents, and API contracts remain unchanged.

## Key UI/UX improvements delivered

1. **Theme System (`index.html`, `src/theme.ts`, `src/style.css`):**
   - Light, Dark, and System preferences persisted in `localStorage` (`pp_theme`).
   - Inline `<head>` script in `index.html` applies `data-theme`, `color-scheme`, and `<meta name="theme-color">` before first paint to prevent theme flashing.
   - Full dark-mode token coverage across surfaces, inputs, buttons, tables, accordions, kanban columns, charts, and modals.
2. **Navigation & Shell (`src/main.tsx`):**
   - Collapsible desktop sidebar (`248px` ↔ `74px` icon rail, persisted in `pp_sidebar_collapsed`) and slide-over mobile drawer (`< 960px`) with backdrop, Escape dismissal, and edge-swipe support.
   - Unified `lucide-react` icon set replacing inconsistent Unicode symbols.
   - Upgraded Auth screen with password show/hide toggle (`Eye` / `EyeOff`), clear validation hints, and theme selector.
3. **Dashboard & Modules (`src/pages/Dashboard.tsx`, `src/pages/Roadmap.tsx`, `src/components.tsx`, `src/style.css`):**
   - Dashboard prioritizes the next recommended action, 5-step milestone strip, 4 key metrics, collapsible 6-signal readiness breakdown, merged *Next up* schedule, and *SkeletonBlock* loading state.
   - Roadmap displays self-reported progress, effort remaining, readiness projection metrics, and structured activity cards while preserving all schedule controls and historical snapshots.
   - Added theme-aware styling for all 61 previously unstyled page-level CSS classes across Analysis, Prepare, PreparationPlan, Practice, Interview, Jobs, and Tracker.

## Bundle size comparison

| Metric | Phase 13 Baseline | Phase 14 Redesign | Delta |
| --- | --- | --- | --- |
| Vite JS bundle | `350.07 kB` (gzip `104.63 kB`) | `369.94 kB` (gzip `110.71 kB`) | `+19.87 kB` (`+6.08 kB` gzip) |
| Vite CSS bundle | `43.54 kB` (gzip `10.26 kB`) | `30.20 kB` (gzip `6.84 kB`) | `-13.34 kB` (`-3.42 kB` gzip) |
| Build time | `1.86 s` | `2.90 s` | `+1.04 s` |

## Verification summary (post-redesign)

- `npm.cmd run build`: **PASS** (`index-DsD8KYq2.js`, `index-ChoB-JOm.css`).
- `.\.venv\Scripts\python.exe -m backend.browser_smoke`: **PASS** (119 HTTP `200`, 1 expected `401`, 0 transport failures, 0 page exceptions).
- `.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs`: **227 passed, 2 skipped, 12 subtests passed** in `42.34s` (matches Phase 13 baseline).
- `backend.acceptance`, `backend.acceptance_v2`, `backend.acceptance_v3`: **ALL PASS**.
- `backend.evaluate`: **F1 1.0**, 18 profiles, 24 TP, 0 FP/FN, structure `4/4`, requirements `4/4`, median `0.139 ms`.
- `.\.venv\Scripts\python.exe -m pip check`: **No broken requirements found.**
- `git diff --check`: **Clean.**
- **Screenshots:** Before/after desktop and mobile captures saved in `scratch/before-screens/` and `scratch/after-screens/` (outside the Git repository).

## Files modified / added

- Modified: `index.html`, `package.json`, `package-lock.json`, `src/style.css`, `src/components.tsx`, `src/main.tsx`, `src/pages/Dashboard.tsx`, `src/pages/Roadmap.tsx`.
- Added: `src/theme.ts`, `PHASE_14_UI_UX_REPORT.md`, `DESIGN_SYSTEM.md`, `RESPONSIVE_QA_REPORT.md`, `ACCESSIBILITY_QA_REPORT.md`, `CODEX_FINAL_REVIEW_HANDOVER.md`.

## Phase 14B Final QA

*Source: `development/PHASE_14B_FINAL_QA.md`*

**Date:** 16 December 2026
**Scope:** Individual page audit across all 13 mounted modules/views on populated synthetic student data in both Light and Dark themes, functional & 200% zoom verification, visual defect remediation, and complete 9-gate final regression after the last edit.

## 1. Page-by-page completion matrix

| Module / View | Light & Dark Screenshots (`local_tests/phase14-final-screenshots/`) | Verified Status | Notes & Fixes Applied |
| --- | --- | --- | --- |
| Login & registration | `01-auth-light.png`, `01-auth-dark.png` | PASS | Password visibility toggle, validation hint, and anti-flash theme switcher verified. |
| Resume preparation | `02-prepare-resume-light.png`, `02-prepare-resume-dark.png` | PASS | File upload, structured reading, and save flow verified. |
| Career recommendations | `03-career-recs-light.png`, `03-career-recs-dark.png` | PASS | Best-fit card and 37-role comparison verified in both themes. |
| Analysis overview & simulator | `04-analysis-overview-light.png`, `04-analysis-overview-dark.png` | PASS | Readiness breakdown, MandatoryBreakdown, and simulator verified. |
| ATS analysis | `05-analysis-ats-light.png`, `05-analysis-ats-dark.png` | PASS | Format/keyword split and fix hints verified. |
| Preparation optimizer | `06-analysis-prep-light.png`, `06-analysis-prep-dark.png` | PASS | Strategy calculation and hour/day budget controls verified. |
| Tailored résumé editor | `07-analysis-tailor-light.png`, `07-analysis-tailor-dark.png` | PASS | Project/skill ordering, section toggles, PDF export, and 390px table scroll verified. |
| Adaptive roadmap | `08-roadmap-light.png`, `08-roadmap-dark.png` | PASS | Fixed dark sidebar button specificity; metrics, timeline, and activities verified. |
| Practice & question library | `09-practice-light.png`, `09-practice-dark.png` | PASS | Fixed `.bar-head` and `.topic` spacing (`core · 0/2` / `0%`, `Computer networks` / `0/1`) and dark attempt history rows. |
| Interview preparation | `10-interview-light.png`, `10-interview-dark.png` | PASS | Fixed dark `a.button` contrast (`Open incruit.online`), prep pack, checklist, and 60s drill verified. |
| Matched jobs | `11-jobs-light.png`, `11-jobs-dark.png` | PASS | Filters, save, tracker integration, and dark `a.button` contrast verified. |
| Application tracker | `12-tracker-light.png`, `12-tracker-dark.png` | PASS | Fixed kanban column header layout (`Saved [1]`), `minmax(260px, 1fr)` column width, and dark `Remove` link button. |
| Dashboard (desktop & mobile) | `13-dashboard-light.png`, `13-dashboard-dark.png`, `13-dashboard-mobile-light.png` | PASS | Populated readiness radar, metrics, practice trend, roadmap, and Next up verified at desktop and `390px` mobile. |

## 2. Visual defects identified & fixed in Phase 14B

1. **Dark-mode button specificity (`src/style.css`):** Wrapped `:root[data-theme="dark"]` base button styling in `:where(...)` (`(0,0,0)` specificity) so `.nav-item`, `button.list-row`, `button.link`, `button.quiet`, and `.tabs button` retain their intended transparent/surface styling in Dark mode.
2. **Dark-mode link button contrast (`src/style.css`):** Added `:root[data-theme="dark"] a.button { color: #ffffff; }` so primary link buttons (`Open incruit.online`, `Company careers`) remain high-contrast white on indigo.
3. **Practice Topic & Bar spacing (`src/style.css`):** Added `gap: .75rem` on `.bar-head`, `display: flex; justify-content: space-between` on `.topic > div:first-child`, and `grid-template-columns: auto minmax(0, 1fr)` on `.result-hero .hero-grid`.
4. **Tracker Kanban layout (`src/style.css`):** Updated `.kanban` to `repeat(auto-fill, minmax(260px, 1fr))` and styled `.kanban-column > header` with `display: flex; justify-content: space-between` and pill count badges.

## 3. Functional, zoom & accessibility verification

- **Theme persistence:** Verified Dark theme persists across `Create account`, page reload, `Sign out`, and `Sign in`.
- **200% browser zoom (`640px` CSS viewport):** Verified `0` horizontal overflows across Dashboard, Analysis, Roadmap, and Tracker.
- **Reduced motion:** Verified full journey under `prefers-reduced-motion: reduce`.
- **Responsive matrix (Phase 14):** `0` horizontal overflows across 64 checks (`360px`–`1920px` × 8 pages).

## 4. Complete final regression suite (run after last edit)

| Gate | Result |
| --- | --- |
| `npm.cmd run build` | **PASS** · `dist/assets/index-M_dnOfDQ.js` (`369.94 kB` / gzip `110.71 kB`), `dist/assets/index-Dy8daOIE.css` (`30.87 kB` / gzip `6.93 kB`), built in `2.67 s` |
| `.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs` | **227 passed, 2 skipped, 12 subtests passed** in `18.25 s` |
| `.\.venv\Scripts\python.exe -m backend.acceptance` | **PASS** |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v2` | **PASS** |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v3` | **PASS** |
| `.\.venv\Scripts\python.exe -m backend.evaluate` | **PASS** · `F1 1.0`, 18 profiles, 24 TP, 0 FP/FN, structure `4/4`, requirements `4/4`, median `0.134 ms` |
| `.\.venv\Scripts\python.exe -m pip check` | **PASS** · No broken requirements found |
| `.\.venv\Scripts\python.exe -m backend.browser_smoke` | **PASS** · `119` HTTP `200`, `1` expected `401`, `0` transport failures, `0` page exceptions |
| `git diff --check` | **PASS** · Clean |

## 5. Unresolved issues & limitations

- Two pre-existing optional private-PDF pytest cases remain skipped when private résumé paths are not supplied.
- Screen-reader matrix testing with native OS assistive technology (NVDA/JAWS/Narrator) remains a manual verification item.
- `local_tests/phase14-final-screenshots/` is gitignored and retained locally for visual review.

## Phase 14C Codex Review

*Source: `development/PHASE_14C_CODEX_REVIEW.md`*

16 December 2026 · Compiled React client · Playwright with Chrome 159 on Windows

## Contrast

The Phase 14B dark rule wrapped the entire selector in `:where()`. Both the base button selector and the base link-button selector won the cascade. Chrome rendered white text on the dark theme’s `#818cf8` fill for both the interview drill button and the partner link.

Primary actions now use a theme-specific foreground with the existing indigo fill. Dark mode uses `#0b1120` on `#818cf8`. The base link color also comes from a theme token so quiet links can use their own surface and text colors. Light success, information and error text use darker shades from their existing color families. Chart fills and strokes still use the original palette.

| Mounted control or label | Light before | Light after | Dark before | Dark after |
| --- | ---: | ---: | ---: | ---: |
| Primary drill button and partner link | 9.93:1 | 9.93:1 | 2.98:1 | 6.31:1 |
| Quiet drill reset button | 17.85:1 | 17.85:1 | 13.35:1 | 13.35:1 |
| Success badge, running drill | 3.32:1 | 4.84:1 | 7.15:1 | 7.15:1 |
| Information badge, interview topic | 3.57:1 | 5.17:1 | 6.15:1 | 6.15:1 |
| Low-status badge, interview gap | 3.95:1 | 5.30:1 | 5.50:1 | 5.50:1 |

The attempt-history caution badge measured **4.51:1 in light mode** and **6.59:1 in dark mode** on the final build. The browser checks enforce 4.5:1 on the sampled normal-size text, using computed foregrounds and backgrounds and compositing translucent fills over their mounted ancestors.

## Mounted selectors and interactions

| Selector | Finding and verification |
| --- | --- |
| `.option.selected`, `.option.chosen` | Timed practice emits `.selected` for the checked radio. Answer review emits `.chosen` for an incorrect submitted choice and `.correct` for the answer key. Restored the live selection highlight and gave the review choices distinct error and success treatments. Changed and saved an answer, navigated away and back, submitted it and opened review in the browser. |
| `.check-pill.on`, `.check-pill.off` | Manual section selection mounts both states. Restored the selected fill and border and a dashed border for an unavailable section. A zero-question section could also appear checked because its name was in the default selection. Available counts now govern the displayed selection, estimate and start request. Exercised checked, unchecked and disabled native controls. |
| `.nav-dot.answered`, `.nav-dot.current` | The navigator previously rendered the same primary button for every question. Answered questions now have a success fill and an underlined number. The current question has its own inset border, including when answered. The buttons expose the question number, answer status and current step to assistive technology. |
| `.kanban-column.drop-target`, `.app-card.dragging` | Both states are live. The handle starts the drag, the article gets a dashed border and the destination column gets an indigo border and fill. Moved a saved application to Applied in light mode and back to Saved in dark mode. Checked the destination card, saved status and removal of the transient styles. |
| `.preparation-plan` | Both the optimizer and roadmap mount this wrapper. Shared grid and fieldset rules already contain the budget controls at 360px. A 104-character unbroken project title did overflow its disclosure at 390px. Restored inherited wrapping on the wrapper. Exercised the learning-mode select, custom estimate, calculation, task progress and roadmap generation. |
| `.plan-summary` | No current React component emits this class. Roadmap metrics mount in `.grid-3` using `.metric` cards, so the retired selector was left out. |
| `.result-hero .hero-grid` | The two-class rule beat the mobile grid rule. Lowered the specificity of the parent qualifier. The browser checked two tracks at 1280px and 961px and one track at 960px and 390px. On narrow screens the section bars start below the score ring and fit the grid width. |

## Regression evidence

The browser smoke journey uses an isolated SQLite database and switches themes through the app’s controls. Two one-response fixtures supply a zero-question section and a long project title to the mounted components. Answer saves, submission, tracker moves and preparation actions use the local backend.

| Check | Result |
| --- | --- |
| TypeScript and Vite production build | Passed |
| Playwright browser smoke, including Phase 14C checks | Passed in light and dark themes |
| Pytest | 227 passed, 12 subtests passed, 2 optional private PDF cases skipped because their inputs were unavailable |
| Backend acceptance suites | Passed all three |
| Evaluator and Python dependency check | F1 1.0 across 18 profiles, structure and requirements each 4/4, dependencies consistent |
| Git whitespace check | Passed |

To reproduce the browser checks and save the six screenshot pairs locally, run these commands from the repository root in PowerShell.

```powershell
npm.cmd run build
$env:PLACEMENT_CSS_SCREENSHOTS = 'local_tests/phase14c'
.\.venv\Scripts\python.exe -m backend.browser_smoke
```

The captures show the section picker, selected answer and navigator, submitted answer review, active drag, preparation controls and mobile result in each theme. [Local screenshot directory](local_tests/phase14c/)

## Phase 14D Final Refinement

*Source: `development/PHASE_14D_FINAL_REFINEMENT.md`*

**Date:** 16 December 2026
**Scope:** Targeted UI/UX refinement across all mounted PlacementPilot modules while preserving the approved Indigo & Teal design system, all Phase 14C Codex contrast/state fixes, and all backend business logic, scoring, and API contracts.

## 1. Issues already resolved by Phase 14C (preserved untouched)

As verified in `PHASE_14C_CODEX_REVIEW.md`:
- Dark-mode primary action foreground contrast (`#0b1120` on `#818cf8`, `6.31:1`) and light-mode badge contrast (`>= 4.5:1`).
- `.option.selected`, `.option.chosen`, `.check-pill.on`, `.check-pill.off`, `.nav-dot.answered`, `.nav-dot.current` states in Practice.
- `.kanban-column.drop-target` and `.app-card.dragging` drag-and-drop states in Tracker.
- `.preparation-plan` word-wrap containment and `.result-hero .hero-grid` mobile stacking.

## 2. Reproduced visual issues & corrections implemented

| Area | Reproduced Issue | Correction Implemented |
| --- | --- | --- |
| **Dashboard & Radar** | 6-axis Radar lacked visible axis labels; `.metric span` shrank `<CountUp>` digits inside `0%`; sidebar `Target role` sounded identical to active target analysis; `NEXT 4–8 WEEKS` eyebrow was hardcoded. | Added 6-axis labels (`Profile`, `Role match`, `Mock tests`, `Roadmap`, `Applications`, `Live interview`) with expanded SVG `viewBox="-42 -6 376 304"` and `.sr-only` textual summary (`src/components.tsx`, `src/pages/Dashboard.tsx`); changed `.metric span` to `.metric > span` (`src/style.css`); renamed sidebar label to `Default role` (`src/main.tsx`); bound roadmap eyebrow to `data.roadmap.role_name` (`src/pages/Dashboard.tsx`). |
| **Resume preparation** | Long vertical scroll of `FieldEditor` textareas, uncapitalized labels, and always-expanded empty optional fields. | Updated `FieldEditor` (`src/components.tsx`) to use 2-column `.fields` grid on desktop (`1` col `< 960px`), dynamic `rows` sizing, capitalized `.fields label > span` (`src/style.css`), and collapsed empty optional sections under `Empty optional sections (N)` while keeping all fields editable. |
| **Career recommendations** | Best-fit card omitted skill-state pills; alternatives were hidden inside `<details>`. | Added Demonstrated / Verify / Missing skill pills to `.best-fit` and added a 3-column `TOP ALTERNATIVE CAREERS` horizontal comparison strip (`.alt-fit-card` with readiness bar, keyword %, ATS %, and band) in `src/pages/Prepare.tsx`, preserving `Top five roles` and `Compare all 37 roles`. |
| **Analysis & ATS** | Secondary `<details>` accordions pushed the tab bar down the fold; ATS checks rendered as a plain list. | Moved `.tabs` directly below `.metric-strip`; restructured ATS Format/Parse and Keyword checks into a responsive `.table-wrap` table with **Check**, **Status**, **Explanation**, **Deduction**, and **Recommended improvement** columns (`src/pages/Analysis.tsx`). |
| **Tailored résumé** | Preview and controls stacked vertically on wide desktops without layout pills. | Added `.tailor-split` side-by-side desktop layout (`1` col `<= 1024px`), visual `Standard` / `Compact` / `Professional` buttons synced with the `<select>`, and `.resume-sheet` approximate document preview (`src/pages/Analysis.tsx`, `src/style.css`). |
| **Interview** | Repeated partner-platform text; `.check-row` pushed checkbox away from text; `.timer` label touched `01:00`; `From your résumé` count `(1)` mismatched 5 rendered items; `Add planned session` stretched vertically. | Removed duplicate platform paragraph; aligned `.check-row` (`justify-content: flex-start`), `.timer` (`gap: .45rem`), and `.form-grid-end` (`align-items: end`); grouped Question bank into `Behavioural`, `Technical`, and `From your résumé` tabs with exact `data.resume_based.length` count (`src/pages/Interview.tsx`, `src/style.css`). |
| **Job discovery** | `Search preferences` and 12+ filter controls pushed job cards far down; extended eligibility text crowded cards. | Made `Search preferences` collapsible, grouped secondary filters under `Advanced filters`, aligned `.job-actions` at the bottom of flex-column `.job` cards, and moved extended match/eligibility details into `<details>` (`src/pages/Jobs.tsx`, `src/style.css`). |
| **Application tracker** | Lowercase stage names (`screening`, `accepted`, `withdrawn`, `archived`) and tall empty-column padding. | Applied `text-transform: capitalize` to `.kanban-column > header strong` and `.grid-6 .mini small`, and tightened `.column-empty` padding (`src/style.css`). Preserved inline `Schedule and résumé` inside `article.app-card` so `browser_smoke.py` locators remain intact. |

## 3. Remaining backend concerns for Codex (no backend edits made)

1. **Project title extraction (`Untitled project`):** In `07-analysis-tailor-light.png`, single-line projects such as `Placement Tracker - Built a REST API...` render as `1. Untitled project` in `analysis.project_blocks` (`backend/tailor.py` / `backend/evidence.py`). Investigate project-block title parsing on hyphen-separated lines.
2. **Profile completeness checkmarks:** `Portfolio or code link` and `Two concrete projects` in `data.profile.checks` are server-evaluated (`backend/routes/dashboard.py`); any refinement to how single-line URLs or multi-project lines are detected belongs in the backend parser/checks.

## 4. Actual verification results (after final edit)

| Gate | Result |
| --- | --- |
| `npm.cmd run build` | **PASS** · `dist/assets/index-us0Z-z1I.js` (`374.36 kB` / gzip `111.73 kB`), `dist/assets/index-B6u3vhcY.css` (`33.25 kB` / gzip `7.39 kB`), `24.64 s` |
| `.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs` | **227 passed, 2 skipped, 12 subtests passed** (`91.91 s`) |
| `.\.venv\Scripts\python.exe -m backend.acceptance` | **PASS** |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v2` | **PASS** |
| `.\.venv\Scripts\python.exe -m backend.acceptance_v3` | **PASS** |
| `.\.venv\Scripts\python.exe -m backend.evaluate` | **PASS** · `F1 1.0`, 18 profiles, 24 TP, 0 FP/FN, structure `4/4`, requirements `4/4`, median `0.317 ms` |
| `.\.venv\Scripts\python.exe -m pip check` | **PASS** · No broken requirements found |
| `.\.venv\Scripts\python.exe -m backend.browser_smoke` | **PASS** · `128` HTTP `200`, `1` expected `401`, `0` transport failures, `0` page exceptions; Phase 14C contrast checks all passed (`light primary 9.93`, `dark primary 6.31`, `light mid 4.51`, `dark mid 6.59`) |
| `git diff --check` | **PASS** · Clean |
| Responsive matrix (`360`–`1920px` × 8 pages) | **PASS** · `0` horizontal overflows across 64 checks |

## 5. Modified files & screenshots

- **Modified in Phase 14D:** `src/components.tsx`, `src/main.tsx`, `src/pages/Dashboard.tsx`, `src/pages/Prepare.tsx`, `src/pages/Analysis.tsx`, `src/pages/Interview.tsx`, `src/pages/Jobs.tsx`, `src/style.css`.
- **Screenshots:** `local_tests/phase14d-screenshots/` (27 Light, Dark, and Mobile captures).
- **Remaining limitations:** Two pre-existing optional private-PDF pytest cases skip without private files; native OS screen-reader testing remains manual; one transient `Next up` timeout was observed during a loaded run before re-running `browser_smoke` cleanly to green.

## Phase 14 Release Readiness

*Source: `development/PHASE_14_RELEASE_READINESS.md`*

16–17 December 2026 · Windows · local offline SQLite release

## Checkpoint

**READY WITH NOTES** for the local offline checkpoint. All nine final regression gates and the isolated installation passed. The two optional private-PDF skips and the unconfirmed cause of the historical browser timeout are the qualification on this decision.

The starting checkout was `main` at `fad397a`. The local `backup/phase-13-stable` branch pointed to the same commit. The local tracking reference `origin/main` pointed to `083d502`, one commit behind. The index was empty. The working tree contained 15 modified tracked files and 14 untracked files. The Phase 14 release-readiness report was absent. The inventory below includes the earlier frontend and QA work.

## Defects, corrections and regression coverage

| Reproduction | Root cause and correction | Verification |
| --- | --- | --- |
| Both supplied project sections produced one block with an empty title. | The title heuristic rejected any action verb in the entire line and treated numbering as a bullet. Project parsing now separates a source title from an inline description, recognises numbered headings and retains numbered action bullets. A comma followed by an uppercase wrapped continuation can also join its implementation sentence. The shared block reader serves extraction, analysis and export, including title recognition in stored reviewed lines. | Parameterised upload-text cases cover hyphen, en dash and colon, wrapped prose, numbered headings and bullets, separate headings, explicit and bare stacks, shared technologies and a hyphenated technology. |
| The tracker claim received no measurement credit for “500+ requests/min”. | The count pattern expected whitespace immediately after the digits. It now accepts the lower-bound marker and retains the rate unit in the excerpt. | The tracker throughput and cache latency remain attached to their respective implementation claims. |
| Approving a repeated bullet could edit its first textual match in a different project. | The approval key identified the original line, but export searched the ordered text by value. The tailored version now edits the source occurrence and then applies the ranked block permutation. The cached review format advances to 13 so previously computed suggestions can be regenerated. | An HTTP upload, analysis, approval and immutable PDF test uses identical bullets, target ordering and a manual reversal. It extracts PDF text and compares the whole saved master profile. |
| A scheme-free hosted portfolio or labelled custom domain could be missed. Generic code-host service pages and account links could be classified as project evidence. | Dashboard and ATS reuse reviewed-text link recognition. Supported profile, portfolio and repository destinations now share URL parsing. Repository detail requires an owner and a repository path. The parser checks destination shape locally. A custom site can identify itself through a portfolio or personal-website label. | Positive and negative cases cover bare and labelled links, Bitbucket, a GitHub service URL, a lookalike host, unrelated URLs and a repository attached to its own project. Existing tests cover a PDF link annotation and deleting the link from the reviewed profile. |
| Two differently titled copies of an implementation satisfied profile completeness. | The check counted title strings. It now compares normalized concrete activities grouped by title and requires distinct supporting work on each side. | Copied descriptions, stack-only projects and multiple bullets under one heading fail the check. The two supplied implementations pass. |
| Dashboard called the highest-fit analysis the active target, labelled evidence-weighted coverage as required keywords, and recommended a first test after a zero-score submission. | Active target now comes from the workspace selection. Ranked cards read the analysis engine's keyword match, technical readiness and target ATS values. First-test advice uses the submitted-attempt count. Journey labels identify generating a roadmap and submitting a test. Completed roadmap status requires every step of a nonempty plan to be done. | API regression compares the displayed score inputs to analysis and checks profile/evidence after a zero-score submission. Browser assertions exercise an active target, a generated plan with outstanding work and a submitted practice attempt. |
| The clean runtime lock installed successfully while the direct requirements resolver rejected its PDF parser. | The lower bound `20260107` exceeded the year-only upper bound `2027`. The upper bound now uses the same date-version scale, `<20270101`. | A regression checks every direct runtime requirement against the locked version. The clean resolver then accepted the installed runtime with `--dry-run --no-index`. |

A final negative fixture exposed a bare-list error. “Fast, reliable” produced two unsupported technology names. Bare lists now need a catalogue technology and only contribute recognised skills. Explicit Stack lines still retain unfamiliar technology names supplied by the student. All 18 new focused cases are in `backend/test_phase14e.py`. The existing Phase 14C CSS assertions run through `backend/browser_smoke.py` and `backend/browser_css.py`.

## Project extraction and export results

| Profile | Extracted title | Associated technologies | Source evidence |
| --- | --- | --- | --- |
| Inline | Placement Tracker | REST APIs, Python, FastAPI, PostgreSQL | Built the API handling 500+ requests/min |
| Inline | Query Cache | Redis | Implemented caching and reduced median latency by 35% |
| Numbered | Portfolio Management Platform | Java, Spring Boot, PostgreSQL, React | Technology list |
| Numbered | Stock Market Analytics Dashboard | Python, FastAPI, React, PostgreSQL | Technology list |
| Numbered | Financial Transaction Fraud Detection System | Python, scikit-learn, Flask | Technology list |

The inline fixture produced two projects and the numbered fixture produced three. The Redis target ranked Query Cache first. The manual PDF order restored Placement Tracker to first place. Both measured claims survived, and only Placement Tracker contained the approved rewrite. The master retained its original raw upload and reviewed sections. The three technology lists alone earned association credit and left the two-concrete-projects indicator incomplete.

## Dashboard and browser investigation

The six profile checks use saved master text, reviewed education, reviewed skills, projects or experience, a qualifying reviewed link and two concrete projects. The default role is the workspace role preference. The active target is the selected analysis. The dashboard ranks matches independently. Keyword match measures reviewed requirement coverage, technical readiness draws on evidence and project relevance, and overall preparation combines the six weighted profile, role-match, test, roadmap, application and interview signals.

The previous “Next up” timeout was reported during a loaded Phase 14D run. The original browser journey passed once on the starting build with 128 successful API responses. The final journey uses a relative future date, observes the dashboard response, and checks the date and company in the same rendered event row. This distinguishes missing server data from a rendering failure and avoids dependence on the calendar year. The dashboard effect discards responses after unmount or refresh. Tracker detail submission persists before its associated-download link appears. No sleep or timeout increase was added.

## Clean installation

The documented release toolchain is Python **3.14** and Node.js **24**. The exact Windows checkpoint used **CPython 3.14.3**, **Node.js 24.18.0**, **npm 11.16.0** and **Vite 7.3.1**. These are the reproduced versions. Vite's package engine range is `^20.19.0 || >=22.12.0`; other runtime combinations were outside this verification.

1. Created a new temporary project and virtual environment with system site packages disabled. The final source allowlist contained 106 tracked and untracked files under `backend`, `src` and `public`, plus the root manifests, build configuration, entry HTML, requirements and Windows launcher. Copied working-tree contents, including `src/theme.ts` and `backend/browser_css.py`. The source selection excluded previous environments, build output, databases, private uploads, credentials and environment files.
2. Installed `requirements.lock.txt` into the fresh environment. The sandbox initially denied package-index connections with Windows error 10013. Approved package-manager access completed installation using package distributions. Clean `pip check` passed. The offline dry-run of `requirements.txt` passed after the PDF dependency correction.
3. Ran `npm.cmd ci --no-audit --no-fund` with an empty project dependency directory. It added 22 packages. npm reported an esbuild install-script advisory. The actual Windows launcher ran TypeScript and Vite successfully, transforming 2,252 modules and producing `index-Z68Is44L.js` and `index-B6u3vhcY.css`.
4. Ran the supplied `Start Placement Pilot.cmd` on a verified free loopback port 8010. Its Uvicorn reload worker imported `backend.serve:app`. Both the compiled root and `/api/health` returned 200. Before registration the fresh database had zero students and one ledger entry for each of the ten bundled migrations.
5. Verified anonymous workspace 401, synthetic registration, logout, login, multipart text upload, profile save, target parsing, analysis creation and rules-based review over real HTTP. The response identified Query Cache as the Redis evidence source. The AI status endpoint reported the rules provider. The temporary launcher was stopped after verification.
6. Runtime modules `backend/llm.py` and `backend/job_sources.py` import `httpx`, supplied by the lock at **0.28.1**. The full launcher and HTTP test above ran before installing test extras, with `httpx2` absent. Locked Starlette 1.10.0 prefers `httpx2` for TestClient and contains a deprecated `httpx` fallback. The separate test requirements already specify **httpx2 2.18.1**, pytest and Playwright.

## Final regression

| Gate | Final result |
| --- | --- |
| `npm.cmd run build` | Passed TypeScript and Vite, 2,252 modules |
| `python -m pytest -p no:cacheprovider -q -rs` | 245 passed, 12 subtests passed, 2 optional private-PDF skips, 67.44 s |
| `python -m backend.acceptance` | Passed synthetic ownership, approvals, PDFs and master preservation |
| `python -m backend.acceptance_v2` | Passed roadmap, tests, jobs, tracker, interview, dashboard and offline fallback |
| `python -m backend.acceptance_v3` | Passed ranking, ATS, rewritten PDF, unseen questions and provider switch |
| `python -m backend.evaluate` | Precision, recall and F1 each 1.0 on 18 profiles. 24 true positives, zero false positives or misses. Structure and requirements each 4/4 |
| `python -m pip check` | Passed |
| `python -m backend.browser_smoke` | Passed on the final bundle. 128 HTTP 200s, one expected anonymous 401 and its console error, zero transport failures and zero page exceptions. Phase 14C contrast and state assertions passed in both themes |
| `git diff --check` | Passed |

Python commands used the repository virtual environment. In the separate installation, the test extras installed under the runtime lock, Starlette selected httpx2, pip check passed and all 18 new cases passed. A repeated HTTP startup, upload and analysis check passed on the final synchronized source. All 106 release-source file hashes matched the working tree.

All three independent Chrome runs passed “Next up” in separate processes with fresh databases. One used the original assertion and two used the response and same-row checks. The historical failure did not recur. These results do not establish an application race, workspace refresh timing, locator failure or environmental load as its cause.

## Release inventory

Run these recommended PowerShell commands from the repository root for a future checkpoint. The list covers 35 changed or new paths, including the theme module, CSS browser checks and Phase 14E test module. The index remained empty during verification.

```powershell
git add -- backend/browser_css.py backend/browser_smoke.py backend/evidence.py backend/metrics.py backend/routes/dashboard.py backend/routes/review.py backend/tailor.py backend/test_phase14e.py requirements.txt
git add -- index.html package.json package-lock.json src/api.ts src/components.tsx src/main.tsx src/theme.ts src/style.css
git add -- src/pages/Analysis.tsx src/pages/Dashboard.tsx src/pages/Interview.tsx src/pages/Jobs.tsx src/pages/Practice.tsx src/pages/PreparationPlan.tsx src/pages/Prepare.tsx src/pages/Roadmap.tsx
git add -- ACCESSIBILITY_QA_REPORT.md CODEX_FINAL_REVIEW_HANDOVER.md DESIGN_SYSTEM.md PHASE_14_UI_UX_REPORT.md PHASE_14B_FINAL_QA.md PHASE_14C_CODEX_REVIEW.md PHASE_14D_FINAL_REFINEMENT.md PHASE_14_RELEASE_READINESS.md PHASE_15_IMPLEMENTATION_PLAN.md RESPONSIVE_QA_REPORT.md
git diff --cached --name-status
git diff --cached --check
```

The two favicons and two illustrations under `public/` are already tracked. Both Python lock/test manifests, migrations and launcher are also already tracked. The npm manifest and lock carry the Lucide dependency required by the client.

Keep `css_changes.txt` local because it duplicates a stylesheet diff. Keep `FINAL_CLEAN_RELEASE_REPORT.md` local because it contains an absolute user-profile path, repository account, backup locations and historical database inventory. Keep `OVERNIGHT_PROGRESS.md` as a local execution checklist. Its release evidence is in the Phase 14B report. Exclude SQLite files, credentials, personal résumés, local screenshots, environments, caches and generated bundles.

**Recommended commit message** — `Complete Phase 14 UI checkpoint and fix project evidence, dashboard signals and clean installation`

## Scope and Phase 15 prerequisites

Project boundaries and URL ownership remain heuristic. Ambiguous prose, arbitrary unlabelled domains and private document layouts require human review. Only the local Windows, Chrome and SQLite path was exercised here. The 64-case responsive matrix is historical Phase 14D evidence. PostgreSQL, Docker, cross-browser and assistive-technology verification remain separate.

Use the reviewed staging inventory to establish the offline checkpoint before integrations. The preserved Phase 15 plan calls for a local-model contract test and synthetic evaluation, explicit opt-in for external AI, and provider-specific terms, quota, attribution and India coverage checks before a job feed is enabled. Preserve the offline workflow and rerun these gates against any integration change. [Phase 15 implementation plan](PHASE_15_IMPLEMENTATION_PLAN.md)
