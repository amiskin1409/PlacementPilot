# Quality Assurance, Audits & Test History

## Audit (2026-12-12)

*Source: `AUDIT_2026-12-12.md`*

Baseline commit `f271c1eceb5951792c6bc2c1aff5b17d7fe97215`. The TypeScript production build, three acceptance programs and Chrome smoke scenario passed before changes. Six synthetic pytest regressions failed, 20 existing tests passed and the private-PDF test skipped.

| Reproduction before editing | Root cause |
| --- | --- |
| Two-column PDF containing three projects produced four titles | A short wrapped continuation met the title heuristic. Line breaks survived inside words. |
| Delete Python from the reviewed sections. Job matching and ATS still find it | Both paths searched the original alongside the reviewed text. |
| “GitHub Portfolio” passes the portfolio check | The check searched for brand names. |
| “Achieved 91% in final exams” earns project impact | The percentage expression accepts general achievement language. |
| Repeating one project bullet four times raises its project score from 25 to 100 | The score counted lines without grouping by relevant project. |
| Role ranking returns keyword order and lacks a top-five explanation | The recommendation consumed the keyword coverage field directly. |

The baseline browser flow recorded one expected 401 on the signed-out workspace check, one browser console error, zero transport failures and zero page exceptions. Median time to response headers on localhost was 26 ms for role ranking (one request), 13 ms for analysis creation (one), and 5 ms for workspace (four). These are smoke measurements, not load-test percentiles.

Subsequent reproduction through the analysis PATCH endpoint showed that adding evidence overwrote the snapshot's original text. Dashboard completeness also treated a portfolio label as a URL and two bullets as two projects. The expanded browser path exposed a changing accessible name for the source textarea after a file upload.

## Verified outcomes

Both supplied one-page PDFs were uploaded through the compiled client on an isolated local server. The candidate PDF initially yielded four blocks because a split-letter coursework heading looked like a project. Its title and right-aligned stack were also merged. The reference PDF had unspaced bullet markers and project titles with inline dates. Each now yields exactly three projects. All three candidate projects have separate titles, stacks and four bullets each. The reference contained clickable portfolio annotations whose destinations were missing from the extracted text. The reader now recovers supported HTTP(S) profile and repository destinations.

Reviewed deletions now affect both ATS keyword coverage and job matches. The original source survives additions and corrections. A brand name alone earns zero portfolio credit. Academic exam marks earn zero project-impact credit. Repeating a relevant bullet four times leaves the project score at 50 in both cases. A second distinct demonstrated project can raise it to 100. Detected overlapping columns produce a page-specific deduction, and each failed ATS check gives its group-point cost.

The top-five recommendation uses readiness, highlights missing mandatory skills and reports supporting evidence. The full keyword comparison remains available. Alternative stacks count as one requirement. Correct answers to first-seen technical questions in on-time attempts are reported separately as assessment evidence. These counts verify individual answers. Professional proficiency and hiring probability are outside the measurement.

| Final verification | Result |
| --- | --- |
| pytest with candidate PDF supplied locally | 33 passed, 0 failed, 0 skipped, plus 12 passing subtests |
| Three existing API acceptance programs | 3 passed. Covered sign-in, ownership, JD extraction, analysis edits, selectable tailored PDF, roadmaps, timed attempts, job matching, application tracker, interview and offline AI |
| Playwright against the production client | 1 scenario passed. Three uploads, dashboard and empty states, reviewed source preservation, top-five display, analysis simulation, interview feedback and mobile navigation at 390 px |
| TypeScript and Vite production build | Passed |
| Synthetic evaluation | 25 true positives, zero false positives or missed labels across 18 profiles. All four structure and four requirement cases passed |
| Existing server on port 8010 | Health returned HTTP 200. Account and upload tests used separate temporary databases |

## Performance and diagnostics

| Local browser request | Baseline median | Final median |
| --- | ---: | ---: |
| Workspace, four requests per run | 5 ms | 5 ms |
| Role ranking, one request per run | 26 ms | 31 ms |
| Create analysis, one request per run | 13 ms | 32 ms |
| Upload, two private PDFs and one synthetic PDF | Unmeasured | 83 ms |

The final browser scenario also added a reviewed bullet. These small samples describe observed timings only. A separate warm TestClient run issued 20 sequential requests per endpoint on a seeded temporary database. Median and nearest-rank p95 were 4.1/5.1 ms for workspace, 16.0/19.0 ms for role ranking and 36.8/42.8 ms for dashboard. The app now reuses evaluated skills within a ranking, coalesces in-flight GETs, requests the ranking on its visible step and reuses the recommendation on the dashboard.

The final browser run recorded zero page exceptions, zero failed transports and zero 5xx responses. The initial signed-out workspace probe returned HTTP 401 and produced one browser console error. TestClient emitted a Starlette deprecation warning for its HTTP client.

## Changed files

| Area | Files |
| --- | --- |
| PDF extraction, profile persistence and scoring | `backend/documents.py`, `backend/evidence.py`, `backend/main.py`, `backend/match.py`, `backend/metrics.py`, `backend/review.py`, `backend/data/roles.json` |
| API consumers and cache version | `backend/routes/ai.py`, `dashboard.py`, `insights.py`, `interview.py`, `review.py` in the same directory |
| Client | `src/api.ts`, `src/pages/Prepare.tsx`, `src/pages/Profile.tsx`, `src/pages/Analysis.tsx` |
| QA and CI | `backend/test_audit.py`, `backend/test_career_analysis.py`, `backend/acceptance_v3.py`, `backend/browser_smoke.py`, `requirements-test.txt`, `.github/workflows/verify.yml` |
| Documentation | This report and `docs/SCORING_METHODOLOGY.md` |

## Limits

The verified PDF cases contain selectable text. Unseen fonts, scanned pages, complex tables and unusual reading orders still require review. The parser can retain joined words when a PDF encodes them in a single text run. Coordinate checks detect sustained, separately headed columns. URL checks validate destinations structurally, without contacting the sites or establishing ownership. Existing snapshots whose source was overwritten before this fix cannot be reconstructed automatically. Live commercial AI and job providers were not exercised. Provider behavior was covered with local fixtures, timeout simulation and fallback tests. Browser coverage used desktop Chromium and one mobile viewport. Production load, other browsers and previously stored private records were outside the test run.

## General Audit Report

*Source: `AUDIT_REPORT.md`*

Baseline commit 0112434 on main. All three disposable-SQLite acceptance suites and the TypeScript/Vite production build passed before changes. The audit covered the matching and review paths, API contracts, migration files, role resources and the client pages they serve. The repository already had profile ownership checks, revision checks, a roadmap, timed practice, jobs, interview sessions and an application tracker.

## Original findings

| ID and severity | Location and reproduction | Observed cause and expected result | Resolution and verification |
|---|---|---|---|
| 1 Medium | evidence._heading, parse "Projects prepared me for teamwork." | An unrestricted whitespace separator consumes ordinary prose. The supplied dash heading already worked. | Restricted separators, added aliases and normalized Unicode. Regression covers a heading and an ordinary sentence. |
| 2 High | catalog.skills_in, parse the nine-skill AI notice | Original catalogue misses emerging technologies. A reviewed list should retain all nine. | Data-driven catalogue and AI aliases. Nine-skill fixture passes. |
| 3 High | evidence.evaluate and proposals, put Technologies under a project | The heading parser can move the stack into Skills. Sorting individual lines can detach a stack from its project. | Group project lines before sorting. Regression checks two stacks and their titles. Unusual layouts still need review. |
| 4 High | match._strength, review._tidy and routes.ai.clean, add a graduation year | Generic two-digit numbers and isolated words earned impact credit. A result needs context. | One shared measurement rule. Regression includes dates, versions, scale and duration. |
| 5 High | catalog.mentions, supply only a GitHub URL containing Python and AWS | Contact metadata could satisfy several job requirements. | Strip links and email addresses from evidence searches. Retain the original document for contact-format checks. |
| 6 Medium | match.skill_rows, request Machine Learning with only Python evidence | The existing implementation already evaluates off-target neighbours. The requirement must stay missing. | Regression confirms capped related credit and zero keyword coverage. |
| 7 Medium | match.insights, pass a required-only target alongside a role template | Each empty group could be refilled separately. Existing keyword weighting itself already normalizes. | Template fallback now requires both groups to be absent. Readiness has a separate normalized breakdown. |
| 8 High | evidence.parse_target, paste an unlisted technology under Required | Lookup silently discarded unfamiliar list items. | Preserve explicit items and alternatives. Regression covers a provisional name and a mixed AND/OR list. |
| 9 High | review._llm_rewrite and routes.ai.llm_suggestions, return novel text from provider | A provider could supply new résumé claims directly. | Provider output selects local edit indices. Malformed values trigger offline fallback. |
| 10 Medium | routes.ai.polish and routes.review._cached | Polishing lacked session protection and cached reviews survived changes to scoring policy. | Require session for polishing. Include format, taxonomy and provider identity in review version. |

## Second-pass findings (V2)

These were found while verifying the V2 implementation against the acceptance criteria and fixed in this change set.

| ID and severity | Location and reproduction | Observed cause and expected result | Resolution and verification |
|---|---|---|---|
| 11 Medium | catalog.allowed_token, list `Go` in lowercase (`languages: python, go`) | The matcher required exact case `Go`, so a valid language list could lose it. | `Go` is now accepted case-insensitively when the line frames it as a skill or when it is the whole line. Prose "I go to work" still fails. Regression added. |
| 12 Medium | catalog.allowed_token, put `MCP` as a lone or list item | `MCP` was accepted only when agent/protocol context appeared, so a job listing "MCP" alone was dropped. | Whole-line and comma/pipe-delimited list items are now accepted; ambiguous prose still needs context. Regression added. |
| 13 Medium | catalog.mentions, uncatalogued name next to a URL or email | The literal fallback scanned the raw line, so contact metadata could satisfy a provisional requirement. | The fallback now scans the link- and email-stripped line. |
| 14 Medium | evidence._heading, `PROJECTS — GEN AI / AGENTIC AI` | A subtitle became a bogus project title unless every slash part was a known skill. | Dash-separated all-caps section subtitles are dropped for projects/experience; colon headings such as `Technical Skills: Python` still keep their content. |
| 15 High | evidence.project_blocks, bare stack line (`Python, Chroma`) under a project | Only `STACK:`-prefixed lines were excluded from titles, so a bare technology list could be misread as a project. | Bare comma lists whose items are known skills or short labels are treated as stack lines and stay attached to their project. Regression added. |
| 16 High | evidence.evaluate, surface strength of proof | The API exposed raw points but not the required 0–4 evidence levels or provenance. | Added `level`, `level_label` and `verification` plus source/project provenance; UI shows `L{n}` and the Evidence tab explains the scale. Source priority prefers a project over a duplicate list entry. |
| 17 Medium | requirements_parser, "You should have experience with NimbusWidget." without a heading | Framed prose requirements were dropped, and prefixes such as "experience with" were not cleaned. | Removed directive/filler framing, preserved unfamiliar terms, and rejected sentence fragments and possessive prose. Regression added. |
| 18 Medium | match.insights, missing requirement group | Readiness could be reported from partial inputs with unclear weighting. | Components now carry `original_weight` and renormalised `weight`; `readiness` is `null` with `readiness_insufficient` when nothing applies. Regression checks weights sum to 1 and bounds hold. |
| 19 Low | catalog.category, two labels per domain | Slugs and legacy long labels both surfaced, so the same domain appeared under two names. | `CATEGORY_LABELS` maps slugs and legacy labels to one human label. |
| 20 Low | catalog._near_word docstring | Mojibake in the docstring. | Corrected to UTF-8 `Résumés`. |

## Open issues

Multicolumn reading order, ambiguous mixed prose, broad qualification extraction and detailed profile-specific accuracy need a larger evaluation corpus. The PDF regression supplied in the brief could not run because the actual file was absent; a synthetic equivalent ran instead. OCR is optional and platform-dependent. PostgreSQL, live providers, hosted CI and public deployment were outside the verified environment. Inspect comprehensive rate limiting, retention and deletion before a public launch.
## Core acceptance review, December 12

The section 37 criteria were checked against the running local application and disposable student workspaces. The numbers below correspond to the original brief.

| Criteria | Verification | Scope |
|---|---|---|
| 1–3. Headings, project grouping and AI skills | Nonstandard heading and stack fixtures, original nine-skill notice, aligned and staggered PDF API fixtures | English-language synthetic inputs |
| 4. Unknown requirements | Provisional IDs, unfamiliar names in mixed clauses, original uncertain clause preserved for review, provider reply validated against its source | Free-form extraction remains heuristic |
| 5–6. Contact links and metrics | Contact-only profile, bare years, software versions, scale and duration checks | Labelled regression cases |
| 7–9. Related skills, weights and mandatory gaps | Related evidence keeps mandatory keyword coverage at zero. Absent groups redistribute weight. Missing skills remain visible. | Matching and API tests |
| 10–12. Bounded scores, traceability and determinism | Normalization and repeatability tests, evidence levels and project quotations, insufficient-information state | Scores reflect evidence on the reviewed target |
| 13–14. Offline and working frontend | Core suites run offline. Chrome exercised the compiled readiness simulator, alternate role and interview feedback. Mobile navigation checked at 390 px. | Live providers have separate verification requirements |
| 15–16. Input errors and privacy | Upload limits, image-only fallback, bad credentials, wrong-owner simulation, account deletion and cross-account isolation | Local regression coverage, independent security review outstanding |
| 17–18. Existing data and migrations | Isolated SQLite upgrade, deliberately failed DDL, successful retry, idempotency and retention of the existing row | PostgreSQL workload unverified locally |
| 19–20. Regression suites and install | All three API suites, focused tests, local OCR, compiled browser and fresh Windows dependency install and build | Actual private résumé absent |
| 21–22. Honest product status and blockers | Curated job status, labelled hypothetical scores, unscored clauses and optional AI fallback are explicit. The tracker lists external verification and remaining limitations. | No public release was performed |

The keyword comparison originally had its own browser-only formula. The readiness simulator now calls a read-only API backed by the matching engine. In interview practice, rubric feedback checks reference terms. It is not an objective grade for a free-form technical answer.

## Evaluator & F1 Report

*Source: `EVALUATION_REPORT.md`*

Eighteen hand-labelled synthetic snippets in `backend/evaluate.py` cover graduate software development, retrieval, agents, analytics, data engineering, operations, security, mobile development, contact-only profiles, unfamiliar tools, abbreviated headings, spelling variants, `NoSQL`, the ambiguous verb "go", a `Go` list item, `MCP`, dates/versions and a framed requirement. Each example supplies the target terms and the labelled subset visible in the text.

| Target skill presence | Baseline 0112434 | Current |
|---|---:|---:|
| Profiles | 18 | 18 |
| True positives | 22 | 25 |
| False positives | 5 | 0 |
| False negatives | 3 | 0 |
| Precision | 0.815 | 1.000 |
| Recall | 0.880 | 1.000 |
| F1 | 0.846 | 1.000 |

Two additional labelled tasks were added and report their own accuracy:

| Task | Cases | Correct | Accuracy |
|---|---:|---:|---:|
| Project-title structure (subtitle, bare stack, two projects, dash titles) | 4 | 4 | 1.000 |
| Requirement extraction (nine-skill JD, alternatives, unknown prose, waived) | 4 | 4 | 1.000 |

The same fixtures and skill-row interface were used for both runs. The baseline differed on retrieval, mobile, contact-only, abbreviation, Go prose and MCP cases. The fixtures were written for this change. They are too small and too targeted to estimate performance on unseen résumés, and the 1.000 figures are not a general accuracy claim. The evaluation covers presence of specified skills and structural parsing, not PDF reading order, hiring outcomes or factual correctness of candidate claims. No live AI model was evaluated.

Run `python -m backend.evaluate` to repeat the current measurement.

## Test Report

*Source: `TEST_REPORT.md`*

Verified locally on December 12, 2026 in the existing Windows checkout. The original three acceptance suites and frontend build also passed on baseline commit 0112434 before edits.

| Final check | Result |
|---|---|
| python -m unittest backend.test_career_analysis | 21 discovered, 20 passed, 1 skipped, 0 failed |
| python -m backend.acceptance | Passed. Includes text-based PDF, DOCX, UTF-8 text, aligned and staggered two-column PDFs, local Windows OCR on a mixed PDF, read-only simulation, upload rejection, evidence, export, revision conflicts and account isolation. |
| python -m backend.acceptance_v2 | Passed. Includes study plans, timed practice, jobs, tracker, interview, interview focus in subsequent roadmaps, offline wording, logout, account deletion and authentication throttling. |
| python -m backend.acceptance_v3 | Passed. Includes role rankings, ATS groups, reviewed résumé and PDF, revision invalidation and unseen-first questions. |
| npm.cmd run build | Passed strict TypeScript and the Vite production build. |
| python -m backend.browser_smoke | Passed against the compiled client in headless Chrome. Exercised the readiness breakdown, cross-role readiness simulation, project evidence, written-answer feedback and mobile navigation. |
| python -m backend.evaluate | 18 synthetic profiles, 25 true positives, 0 false positives, 0 false negatives; project-structure and requirement-extraction fixtures each 4/4. |
| git diff --check | Passed. |

The focused tests cover the catalogue, ambiguous `Go`/`MCP` tokens, typo and `NoSQL` handling, heading subtitles, bare stack grouping, evidence levels 0–4 and source priority, requirement framing and preservation, readiness normalisation and bounds, related-credit caps and the nine-skill Generative AI notice.

The three acceptance modules are assertion scripts. Each result above represents one complete suite. The SQLite verification used disposable databases. The browser smoke test needs a compiled client, Playwright for Python (verified with 1.65.3) and an installed Chrome browser; `BROWSER_CHANNEL` can select another installed Playwright browser channel.

The skip is the actual private PDF test because `local_tests/resume.pdf` was absent. The synthetic replacement ran. The FastAPI test client emits a Starlette deprecation warning about its httpx transport. Hosted CI, live model output, licensed job APIs and PostgreSQL were not exercised.

A clean installation in a disposable Windows directory used Python 3.14, the pinned Python dependencies and npm ci. The production build and core API suite passed there. For the final OCR acceptance rerun set PLACEMENT_TEST_WINDOWS_OCR=1 on Windows with an installed recognition language. Migration testing injected an invalid statement after an ALTER TABLE, verified rollback, retried and confirmed the original row survived. No production database was used.

## Accessibility QA

*Source: `development/ACCESSIBILITY_QA_REPORT.md`*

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

## Responsive QA

*Source: `development/RESPONSIVE_QA_REPORT.md`*

**Date:** 16 December 2026
**Tooling:** Headless Chrome via Playwright against the compiled Vite bundle on a disposable SQLite workspace.

## Breakpoint matrix

Tested **8 pages** (`Dashboard`, `Prepare`, `Analysis`, `Roadmap`, `Practice library`, `Live interview`, `Matched jobs`, `Tracker`) across **8 viewport widths** (`360px`, `390px`, `430px`, `768px`, `1024px`, `1280px`, `1440px`, `1920px`) = **64 checks**.

| Width | Layout behavior | Horizontal overflow (`scrollWidth > innerWidth`) |
| --- | --- | --- |
| `360px` | Single-column grids, stacked hero, mobile drawer | `0` overflows |
| `390px` | Single-column grids, compact topbar actions | `0` overflows |
| `430px` | Single-column metric/job/role-fit grids | `0` overflows |
| `768px` | Tablet stacked hero & 2-col metrics, drawer nav | `0` overflows |
| `1024px` | Desktop sidebar + responsive 2-col metrics | `0` overflows |
| `1280px` | Full desktop workspace + collapsible sidebar | `0` overflows |
| `1440px` | Centered `1220px` max-width workspace | `0` overflows |
| `1920px` | Centered `1220px` max-width workspace | `0` overflows |

## Key responsive fixes verified

- Fixed CSS Grid implicit `auto` track expansion on `.shell`, `.stack`, `.stack-sm`, and mobile media queries by using `minmax(0, 1fr)` and `min-width: 0; max-width: 100%` on `.panel`, `.table-wrap`, `.draft`, `.evidence`, and `pre`.
- Verified `backend.browser_smoke` mobile `390×844` assertion on Tailored résumé and Preparation plan views passes with zero horizontal scroll.

## Sprint Integration QA

*Source: `development/SPRINT_INTEGRATION_QA_REPORT.md`*

The final regression ran from the project virtual environment against disposable SQLite databases. The working directory was C:/Users/HP/Desktop/Placement Pilot. Real account data was outside the write tests.

| Check | Observed result |
| --- | --- |
| backend.acceptance | Passed. Evidence decisions, selectable PDF, master preservation, conflicts and account isolation |
| backend.acceptance_v2 | Passed. Jobs, tracker, interview, assessment, dashboard and roadmap |
| backend.acceptance_v3 | Passed. Saved provider listing, review/PDF, role ranking and unseen questions |
| pytest -p no:cacheprovider -rs | 185 passed, 2 skipped in 19.21 s. Both skips require optional private PDF fixtures |
| backend.evaluate | 18 profiles, 24 true positives, zero false positives or false negatives. All four structure and four requirement cases matched |
| npm.cmd run build | TypeScript and Vite passed. Compiled index-D0FxXnno.js |
| pip check | No broken requirements |
| backend.browser_smoke | Chrome PID reported by test process 10136, temporary port 49678. 110 successful API responses, one expected signed-out workspace 401, no transport failures or page exceptions |
| Route audit | 59 current OpenAPI paths, zero duplicate method/path registrations or operation IDs |

The synthetic Chrome journey exercised résumé parsing on desktop and mobile, analyzed a Java notice, rebuilt an older saved review, checked the expected SQL/academic coaching, ran the selected preparation strategy, reloaded roadmap progress, approved a skill edit, reordered projects, selected compact PDF layout and downloaded the extracted coursework and certification. The UI displayed the actual approved PDF comparison. The journey continued through manual job import, bookmark, application creation, interview date and approved-version association, exact target roadmap navigation, saved assessment response and graded topic breakdown.

## Running installations

A read-only probe of port 8010 returned review format 10, preparation version 1 and roadmap version 2. The server advertised 49 OpenAPI paths and lacked approved exports, job import and practice analytics, among others. Its frontend already served the current bundle. A healthy response at this address therefore does not establish frontend/backend compatibility.

The separately started loopback preview at http://127.0.0.1:8012/ uses local_tests/continuation-preview.db. Its health response reported review 11, preparation 1, roadmap 2, tailoring exports 1, jobs 1, assessment 1 and tracker 2. It advertised all 59 paths. The JavaScript fetched over HTTP matched dist/assets/index-D0FxXnno.js byte-for-byte (SHA-256 prefix 31a58c180c691772). The browser tests used a third, temporary database and an ephemeral port. The preview can be explored with a separate local sign-up.

### Returning the existing installation to service

When all users of 8010 have finished, stop that app in its own launcher terminal with Ctrl+C. Preserve its existing database configuration and take a backup while it is stopped. Run Start Placement Pilot.cmd from this workspace. Check /api/health for review format 11 and /openapi.json for /api/approved-exports, then reload the browser. The startup migration adds tables and nullable columns. Leave unrelated servers running.

## Scope of verification

This is a local offline SQLite and Chrome verification. External job providers, optional AI services, private PDFs, PostgreSQL deployment and other browsers were outside this run. Export text validation can reject unsupported glyphs. The two layouts allow natural page breaks. The unchanged 58-to-58 ATS estimate for reordering the synthetic Java résumé is expected. Future improvements can be developed against these checkpoints without repeating the baseline audit.

## Final Integration QA

*Source: `development/FINAL_INTEGRATION_QA_REPORT.md`*

Windows virtual environment, synthetic identities, disposable SQLite test databases. The previous baseline was 185 passing tests and two optional private-PDF skips.

| Gate | Final result |
| --- | --- |
| backend.acceptance, backend.acceptance_v2, backend.acceptance_v3 | All passed |
| pytest -p no:cacheprovider -rs | 218 passed, 2 skipped in 20.50 s. Both skips require a private PDF. |
| backend.evaluate | 18 profiles, 24 true positives, zero false positives or false negatives. Structure and requirement fixtures each matched 4/4. |
| npm.cmd run build / pip check | TypeScript and Vite passed. No broken dependency requirements. |
| backend.browser_smoke | Compiled Chrome, PID reported by harness 17536, ephemeral port 63838. 118 successful API responses, one expected signed-out workspace 401, zero transport failures and zero page exceptions. |

Chrome covered synthetic upload, career comparison, JD evidence, simulated improvements, gap optimization, persisted roadmap, practice, written interview feedback, historical review regeneration, approved export, private job import and tracking. It linked a frozen PDF to an application and navigated back to its preparation plan. The added export leg explicitly selected offline polish, approved the wording, downloaded a PDF and checked its extracted text. API regressions separately cover user isolation, stale revision refusal, independent self-reported study status, unchanged master and frozen historical PDF bytes.

Current local preview: http://127.0.0.1:8013/ using a separate database under local_tests. Public health reported AI version 2, review 12 and 59 OpenAPI paths. The served JavaScript matched dist/assets/index-Dq4LBYfh.js (SHA-256 prefix f37e04db5cdb6df4). Port 8010 still returned review 10 and 49 paths; 8012 returned review 11. All three serve the shared frontend build. Use 8013 for this sprint. For an owner-coordinated 8010 restart, use RELEASE_CHECKPOINT_QA.md and verify review 12 plus AI 2 afterward. No processes serving earlier installations were terminated.

Limitations: offline Chrome and SQLite. External providers, other browsers and production deployment remain outside this gate.

## Release Checkpoint QA

*Source: `development/RELEASE_CHECKPOINT_QA.md`*

> **Current release.** The explicit staging block below covers 86 reviewed paths. Use [FINAL_RELEASE_AUDIT.md](FINAL_RELEASE_AUDIT.md) for current runtime status, verified SQLite backup and owner startup. The earlier port observations and migration evidence below are historical.

13 December 2026. Branch `main`, HEAD `e03cc5b`, upstream `origin/main`. The original Phase 5–10 inventory contained 58 paths. The exact staging block below was updated for the final sprint on 14 December. The index was empty at inspection.

## Release inventory and privacy check

Include the preparation, roadmap, tailoring/PDF, jobs, assessment, interview, tracker and dashboard modules together with frontend integration, migrations 010–014, the dependency catalogue and synthetic tests. Include the scoring methodology, phase reports and handovers for provenance. The independent continuation and integration reports supersede preliminary OpenCode results.

Checked candidate paths and text for common provider token formats, private keys, credential-bearing URLs, credential assignments and email-like strings. Checked binary signatures and Git’s tracked files for private document, key, database and log types. Two assignment matches were a synthetic registration in an isolated test and an HTML password input attribute. No suspected live secret, personal résumé file, database, log or temporary file was identified in the manifest. This local heuristic screening covers the release candidate. It does not certify every possible secret format or prior Git history.

All 15 representative ignore probes passed. They cover dotenv files, local databases/sidecars, private inputs, exported PDF/DOCX, credential files, dependencies, compiled assets, logs and test output. The tracked `.env.example` remains available. Added ignore rules for private documents and key containers, plus additional SQLite sidecars. No private file contents or configured remote URLs were printed.

## Running application

| Port | Read-only result | Bundle |
| --- | --- | --- |
| 8010 | Review 10, preparation 1, roadmap 2. Its 49 OpenAPI paths include tracker but lack approved exports, job import and practice analytics. | Current |
| 8012 | Review 11, preparation 1, roadmap 2, tailoring exports 1, jobs 1, assessment 1, tracker 2. All four tested route families are present among 59 paths. | Current |

Both servers returned `/assets/index-D0FxXnno.js`. Both HTTP responses matched the disk asset byte-for-byte (SHA-256 prefix `31a58c180c691772`). Both reported offline rules mode. Port 8012 is the separate preview. The actual student server received only public read-only probes. The prior combined gate was **185 passed, two optional private-PDF skips**, plus passing acceptance v1–v3, evaluation, frontend build, dependency and Chrome checks. This checkpoint changed documentation and ignore rules only.

## Forward migration result

The real migrator ran on a newly and exclusively created SQLite file. It installed historical migrations 001–005; two synthetic accounts and eleven rows represented master profiles, approvals in saved target snapshots, an old review, session, roadmap, submitted assessment, bookmark, interview focus and application note. Applying 010–013 preserved every original value and row. Five more records added preparation progress/preferences, an opportunity, job preferences and a stage event. A historical application also received a legacy résumé reference and a next date.

After applying 014, all sixteen midpoint rows retained their pre-existing column values. New application export/date fields were NULL; legacy attempts received an empty kind and timed=1. A repeat run preserved all rows and all ten migration ledger entries. SQLite foreign-key check returned zero violations and integrity check returned ok. The synthetic database remains in the ignored file `local_tests/release-migration-675cdb011ba84a119472cd98ef34f778.db`. PostgreSQL and production database sizes were outside this probe.

## Safe restart for port 8010

1. Choose an idle window. Stop only the existing 8010 launcher with Ctrl+C in its own terminal. Keep the separate preview available.
2. Preserve the original database configuration. With all SQLite writers stopped, copy the database and any associated WAL/SHM files together to a **new** backup directory and verify the copy. If the installation uses a different database engine, use its native backup procedure.
3. From the project directory, run `& '.\Start Placement Pilot.cmd'` using the original database environment. The launcher checks the port, rebuilds the client and starts the backend, which applies pending migrations. Keep the preview database separate.
4. Read `http://127.0.0.1:8010/api/health` and `/openapi.json`; expect the versions and 59 paths recorded for 8012. Reload the UI. If startup fails, stop the new launcher and preserve the database, backup and error details for diagnosis.

## Exact Git commands

Run this PowerShell staging block on the current branch, then inspect the staged diff locally. The historical handovers and the documentation-only Phase 11 plan are included deliberately.

```powershell
Set-Location -LiteralPath 'C:\Users\HP\Desktop\Placement Pilot'
if ((git branch --show-current) -ne 'main') { throw 'Expected main.' }
if (git diff --cached --name-only) { throw 'Review existing staged changes first.' }
$releaseFiles = @'
.dockerignore
.env.example
.gitignore
AI_EVALUATION_REPORT.md
CODEX_CONTINUATION_REPORT.md
DEVELOPMENT_SPRINT_STATUS.md
FINAL_DEVELOPMENT_STATUS.md
FINAL_INTEGRATION_QA_REPORT.md
FINAL_MANUAL_VERIFICATION_CHECKLIST.md
FINAL_RELEASE_AUDIT.md
OPENCODE_FINAL_COMPLETION_REPORT.md
OPENCODE_FINAL_HANDOVER.md
OPENCODE_HANDOVER.md
OPENCODE_INTEGRATION_REPORT.md
PERFORMANCE_REPORT.md
PHASE_10_QA_REPORT.md
PHASE_11_IMPLEMENTATION_PLAN.md
PHASE_11_QA_REPORT.md
PHASE_12_COMPLETION_STATUS.md
PHASE_12_QA_REPORT.md
PHASE_5_QA_REPORT.md
PHASE_6_QA_REPORT.md
PHASE_7_QA_REPORT.md
PHASE_8_QA_REPORT.md
PHASE_9_QA_REPORT.md
README.md
RELEASE_CHECKPOINT_QA.md
SECURITY_AUDIT_REPORT.md
SPRINT_INTEGRATION_QA_REPORT.md
requirements-test.txt
requirements.txt
backend/assessment.py
backend/body_limit.py
backend/browser_smoke.py
backend/data/preparation_dependencies.json
backend/data/resources.json
backend/evidence.py
backend/grounded_wording.py
backend/interview_prep.py
backend/interview_rubrics.py
backend/llm.py
backend/main.py
backend/match.py
backend/migrations/010_preparation_tasks.sql
backend/migrations/011_opportunities.sql
backend/migrations/012_assessment_kind.sql
backend/migrations/013_application_lifecycle.sql
backend/migrations/014_approved_exports.sql
backend/opportunities.py
backend/preparation.py
backend/review.py
backend/roadmap.py
backend/routes/ai.py
backend/routes/dashboard.py
backend/routes/insights.py
backend/routes/interview.py
backend/routes/jobs.py
backend/routes/practice.py
backend/routes/review.py
backend/routes/roadmap.py
backend/tailor.py
backend/test_audit.py
backend/test_final_sprint.py
backend/test_phase10.py
backend/test_phase4.py
backend/test_phase5.py
backend/test_phase6.py
backend/test_phase7.py
backend/test_phase8.py
backend/test_phase9.py
backend/test_resume_parsing.py
docs/ARCHITECTURE.md
docs/DEPLOYMENT_GUIDE.md
docs/SCORING_METHODOLOGY.md
src/api.ts
src/components.tsx
src/main.tsx
src/pages/Analysis.tsx
src/pages/Dashboard.tsx
src/pages/Interview.tsx
src/pages/Jobs.tsx
src/pages/Practice.tsx
src/pages/PreparationPlan.tsx
src/pages/Roadmap.tsx
src/pages/Tracker.tsx
src/style.css
'@ -split '\r?\n'
$candidates = @(git diff --name-only) + @(git ls-files --others --exclude-standard)
if (Compare-Object $releaseFiles $candidates) { throw 'Working tree inventory changed.' }
git add --dry-run -- $releaseFiles
if ($LASTEXITCODE -ne 0) { throw 'Release dry run failed.' }
git add -- $releaseFiles
if ($LASTEXITCODE -ne 0) { throw 'Staging failed.' }
$stagedFiles = @(git diff --cached --name-only)
if (Compare-Object $releaseFiles $stagedFiles) { throw 'The index differs from the release manifest.' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Resolve the staged diff check before committing.' }
git diff --cached --stat
git diff --cached --name-status
git diff --cached
```

Commit the reviewed index when ready.

```powershell
git commit -m "Complete PlacementPilot core development and final release verification"
git show --stat --oneline HEAD
```

Push the reviewed commit separately.

```powershell
git push origin main
```

If the remote rejects a non-fast-forward update, inspect upstream changes before retrying.

## Final sprint addendum · 14 December 2026

The staging manifest now includes all 74 candidate files, including the provider adapter, upload hardening, regressions, configuration example and handover. The earlier runtime and gate results above describe the Phase 5–10 checkpoint. The current preview is http://127.0.0.1:8013/, review 12 and AI 2. See FINAL_INTEGRATION_QA_REPORT.md. After restarting 8010, verify these newer versions. The current index remains empty. (The Phase 12 addendum below raises the candidate count to 83.)

## Phase 12 addendum · 14 December 2026

The manifest now lists 83 candidate files. It adds the Phase 12 status, QA and completion reports, the manual verification checklist, `requirements.txt`, `backend/data/resources.json`, `docs/ARCHITECTURE.md`, `docs/DEPLOYMENT_GUIDE.md` and `src/components.tsx`. The Phase 12 pass changed no migrations. Final gates were 219 passed with two optional private-PDF skips, three passing acceptance programs, F1 1.0 on the evaluator, a passing TypeScript/Vite build, a clean `pip check`, a passing compiled Chrome smoke run and a passing 360/390/768/1280/1440 breakpoint/keyboard audit. Docker/PostgreSQL, hosted CI, TLS and formal accessibility conformance remain unverified. No staging, commit or push was performed.

## Final Release Audit

*Source: `development/FINAL_RELEASE_AUDIT.md`*

14 December 2026. The core application is locally demo-ready on a disposable SQLite workspace. The owner must back up and start their own workspace before marking that installation verified.

## Release candidate

The checkout is `C:\Users\HP\Desktop\Placement Pilot`, branch `main`, HEAD `e03cc5b`, with an empty index. The configured HTTPS origin matches the requested repository. The local upstream reference matches HEAD. Remote CI and current remote branch state were outside this run. Phases 5–12 and this audit are still working-tree changes. The companion checkpoint lists all 86 candidate paths. The manifest matched Git’s tracked changes and nonignored untracked inventory. All candidates were text. Common token, key and credential-URL signature checks flagged only example database URLs in configuration documentation. Git’s whitespace check passed. Private inputs, databases and sidecars, test outputs, dependencies and compiled assets are outside the manifest.

The final sprint added dashboard scheduling, target and roadmap navigation, accessible loading and navigation controls, responsive styling, Professional PDF export, a corrected Spring resource URL and deployment documentation. I reviewed these changes alongside their API types, owner-scoped queries, export storage and focused tests. The empty analysis route offers profile/target setup. Opening a saved target keys its page by analysis ID. The shell moves focus on page transitions. The earlier keyboard and responsive check covered eight pages at five widths. This audit reused those 40 observations and rechecked the compiled journey at desktop and mobile widths.

## Findings and fixes

| Finding | Change and verification |
| --- | --- |
| The dashboard assumed both schedule arrays existed. Older APIs could throw during render. A saved roadmap could also send the user to setup if the ranked target list was empty. | Missing arrays default to empty. Both roadmap actions resolve the saved plan first. A successful dashboard refresh can recover from an earlier error. |
| Calendar logic accepted a valid ten-character prefix followed by arbitrary text, mixed server and browser day boundaries and sorted raw offset timestamps. Date-only interviews could display on the previous day in some time zones. | Validate new interviews, interpret date-only and naive times in the local workspace calendar, convert offset times before sorting, and use the API day offset for badges. Legacy invalid rows are skipped. Event IDs and application date fields distinguish rows with matching labels. |
| The Professional regression only checked a heading. | Added exact selected-content comparisons across all three layouts, reversed project order, long Unicode descriptions, education, skills, certification, revision reuse, draft edits, invalid template rejection and master-profile preservation. The browser now downloads a Professional export containing explicitly approved wording and visits the populated schedule. |
| Runtime requirements repeated `httpx` and included the preferred Starlette test transport. Docker context exclusions missed private file types and SQLite sidecars. | Application imports use `httpx`. Kept one range matching locked 0.28.1 and moved `httpx2==2.18.1` to test requirements. Extended Docker context exclusions. Existing runtime pins and rate limits were preserved. |

**Calendar evidence.** The fixture starts empty, then creates a past application deadline, today's assessment, tomorrow's interview, planned mock sessions with date-only and offset timestamps, and an undated session. It verifies sorted day offsets, one overdue item, two events within seven days, exclusion of past/undated mocks, malformed-date rejection and an empty schedule for a second account. The browser checks the associated tracker event in Next up. The existing terminal-status fixture removes completed application events from the schedule.

**PDF evidence.** Extracted text matched every selected line and heading in order, including José and résumé. The equality check also covers exclusions and unexpected inserted text. Identical selections reused the same ID. Later draft edits preserved historical bytes. Cross-account download and export association were rejected. The existing wording regression and Chrome download covered approved text. Independently rendered Standard (3 pages), Compact (2) and Professional (3) with PyMuPDF. Visual inspection and per-line page/vertical bounds checks found no clipping or overlapping lines in the synthetic sample.

**AI and security.** Reviewed constrained choice validation, deterministic scoring, per-owner cache keys, fallback behavior, export lookup and authorization, and the HTTP middleware. The supplied regression fixtures cover malformed provider responses, local-only personal answers, self-reported learning, grade isolation, session expiry, upload limits and cross-account access. Export creation derives sections from the owned snapshot at the requested revision and restricts the template to three literals. Historical downloads bind the owner and export ID. Dashboard queries bind the signed-in student. Cross-site browser writes are rejected, cookies use HttpOnly and SameSite Strict, and private responses use no-store. User-provided opportunity links undergo URL validation. No critical or high-severity defect was identified in this scoped review. Production concerns include single-process rate limits, deployment-controlled URLs, reverse-proxy/TLS configuration, secure cookies and parser exposure under load.

## Verification

| Gate | Observed result |
| --- | --- |
| Focused Phase 10 regression | 7 passed |
| Full pytest | 222 passed, 2 optional private-PDF skips, 12 subtests passed |
| Acceptance V1, V2, V3 | All three passed independently on disposable SQLite databases |
| Offline evaluator | 18 profiles, 24 true positives, zero false positives/negatives, F1 1.0. Structure and requirements each 4/4. These figures describe only the fixtures. |
| TypeScript and Vite | Passed, 40 modules, bundle `/assets/index-Qzcd7QSR.js`, SHA-256 prefix `c15b2c4e7e95ab3f` |
| Dependency and startup | Existing environment passed `pip check`. Installed the runtime lock in a fresh Windows venv. Without httpx2, loaded the compiled client (HTTP 200), migrated a disposable DB, and read healthy version fields. Starlette's test client emitted its expected deprecation warning for the httpx fallback. |
| Browser | Compiled Chrome journey on temporary `browser.db` and an ephemeral loopback port. 119 HTTP 200 responses, one expected signed-out workspace 401, one console error, zero transport failures and zero page exceptions. Port 54041 served the final bundle. |

The browser and complementary API gates cover synthetic upload, reviewed profile, recommendations, JD analysis, ATS/readiness, skill gaps, preparation strategy, roadmap, practice, interview feedback, tailored PDF, jobs, tracker, dashboard, logout/login and persistence. AI and job provider settings were offline. No real résumé was transmitted. Local tooling included Python 3.14.3, Node 24.18.0, npm 11.16.0 and Vite 7.3.1. CI, launcher, environment example, Dockerfile, Compose and deployment guide were inspected. Compose supplies local development credentials and loopback ports. Docker and PostgreSQL clients were unavailable here.

## Database and worker inventory

Host listener inspection and loopback probes found **no listener on 8010, 8012 or 8013**. There is no current PID, bound database, served bundle or live backend version on these ports. The reports describing active previews are historical.

| Port | Historical or configured database | Read-only ledger observation |
| --- | --- | --- |
| 8010 owner | This shell resolves to the project-root `placement-local.db`. The previous launch environment cannot be recovered from a stopped worker. Historically the API reported review 10. | 6 migrations through 010 |
| 8012 preview | Historical launch report names `local_tests/continuation-preview.db`, review 11. | 10 migrations through 014 |
| 8013 preview | Historical report identifies a separate DB under `local_tests`, review 12. The matching candidate is `local_tests/final-sprint-preview.db`. Exact prior binding is unconfirmed. | Candidate has 10 migrations through 014 |

The separate root `placement-demo.db` has two ledger entries through 002. `placement-l.db` has no migration ledger. All owner/preview inspections used read-only SQLite connections and queried schema metadata only. No owner migration or restart was performed. The migrator and SQL files have no changes since the checkpoint's disposable forward/replay test through 014. That test preserved 16 midpoint rows and passed integrity and foreign-key checks. The next owner start will apply pending migrations to the selected database.

## Owner backup and start

1. Open PowerShell in the original owner's environment and select the project directory. If 8010 is occupied again, stop its confirmed launcher using Ctrl+C in its own terminal. Stop other writers to the same database and keep them stopped until backup verification succeeds.
2. Confirm the effective SQLite file below is your intended owner workspace. This reads the SQLAlchemy configuration without importing the serving module, which would migrate at import time. For a PostgreSQL configuration use its native backup procedure instead.

```powershell
Set-Location -LiteralPath 'C:\Users\HP\Desktop\Placement Pilot'
$python = '.\.venv\Scripts\python.exe'
$ownerDb = & $python -c "from backend.db import engine; from pathlib import Path; import sys; sys.exit('Expected SQLite') if engine.dialect.name != 'sqlite' else print(Path(engine.url.database).resolve(strict=True))"
if ($LASTEXITCODE -ne 0) { throw 'Database identification failed.' }
$ownerDb
```

3. After verifying that path, run the following in the same shell. The SQLite backup API includes committed transactions in the WAL. The exact backup code below passed on a disposable WAL database with a committed row still visible to the open writer. The destination must be new and is placed outside the repository. Keep it private because it includes account data and sessions.

```powershell
$backupDir = Join-Path $env:LOCALAPPDATA 'PlacementPilot\Backups'
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
$backupFile = Join-Path $backupDir ("owner-" + [guid]::NewGuid() + ".db")
@'
import sqlite3, sys
from contextlib import closing
from pathlib import Path
source, target = map(Path, sys.argv[1:])
with closing(sqlite3.connect(source.resolve(strict=True).as_uri() + '?mode=ro', uri=True)) as src:
    target.touch(exist_ok=False)
    with closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        if dst.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise SystemExit('Backup integrity check failed')
        if dst.execute('PRAGMA foreign_key_check').fetchone():
            raise SystemExit('Backup foreign-key check failed')
print('Verified backup:', target)
'@ | & $python - $ownerDb $backupFile
if ($LASTEXITCODE -ne 0) { throw 'Stop before starting the application.' }
```

4. With the same database environment, run `& '.\Start Placement Pilot.cmd'`. The launcher checks port 8010, rebuilds the client and starts the migrating backend. In another PowerShell window verify the health contract and bundle.

```powershell
$base = 'http://127.0.0.1:8010'
$h = Invoke-RestMethod "$base/api/health"
if (!$h.ok -or $h.review_format -ne 12 -or $h.ai_version -ne 2 -or $h.tracker_version -ne 2) { throw 'Unexpected backend version.' }
if ((Invoke-WebRequest $base).Content -notmatch '/assets/index-Qzcd7QSR\.js') { throw 'Unexpected client build.' }
```

5. Sign in to the existing account. Verify a known saved target, its master résumé, an existing tracker item and a historical export where available. Check Next up, keyboard navigation and a Professional export on a synthetic account. If migration/startup fails, stop only this launcher, preserve the source and verified backup, and investigate before retrying.

## Git release

Use the explicit path list in [the synchronized staging block](RELEASE_CHECKPOINT_QA.md#exact-git-commands). It contains the audited changes and historical QA documents. To use the same list without hand-copying paths, run these exact PowerShell commands from the project root. The first block extracts only the literal path lines, compares them with the current inventory, then stages them on the owner's instruction.

```powershell
if ((git branch --show-current) -ne 'main') { throw 'Expected main.' }
if (git diff --cached --name-only) { throw 'Review the existing index.' }
$report = Get-Content RELEASE_CHECKPOINT_QA.md -Raw
$match = [regex]::Match($report, '(?ms)^\$releaseFiles = @''\r?\n(.+?)\r?\n''@ -split')
if (!$match.Success) { throw 'Missing release manifest.' }
$releaseFiles = $match.Groups[1].Value -split '\r?\n'
$candidates = @(git diff --name-only) + @(git ls-files --others --exclude-standard)
if (Compare-Object $releaseFiles $candidates) { throw 'Working tree inventory changed.' }
git add --dry-run -- $releaseFiles
if ($LASTEXITCODE) { throw 'Dry run failed.' }
git add -- $releaseFiles
if ($LASTEXITCODE) { throw 'Staging failed.' }
if (Compare-Object $releaseFiles @(git diff --cached --name-only)) { throw 'Unexpected staged inventory.' }
git diff --cached --name-status
git diff --cached --check
if ($LASTEXITCODE) { throw 'Check staged whitespace.' }
git diff --cached --stat
git diff --cached
```

After reviewing the complete staged diff, commit and inspect it. Push separately when ready.

```powershell
git commit -m "Complete PlacementPilot core development and final release verification"
if ($LASTEXITCODE) { throw 'Commit failed.' }
git show --stat --oneline HEAD
```

```powershell
git push origin main
```

## Readiness and remaining manual checks

| Classification | Status |
| --- | --- |
| Core implementation complete | Yes, within the 12 scoped phases |
| Locally demo-ready | Yes, verified with synthetic accounts on SQLite and Chrome |
| Actual owner workspace verified | Pending owner backup, start, login and historical-data checks |
| Git release prepared | Yes. Staging, commit and push are owner actions |
| Production configuration prepared | Baseline Docker/Compose and CI configuration exists. Production secrets, secure cookies, TLS and hosting configuration remain owner work |
| Production environment tested | No |
| Publicly deployed | No |

Remaining manual items include the owner checks above, the previously flagged Tableau link, and accessibility checks requiring assistive technology. Live provider quality, hosted CI, production TLS and Docker/PostgreSQL remain unverified. No public deployment was attempted.

## Final Manual Verification Checklist

*Source: `development/FINAL_MANUAL_VERIFICATION_CHECKLIST.md`*

Use this before showing the workspace to a student or reviewer. Automated results are in `PHASE_12_QA_REPORT.md`; this list covers the judgement calls a person should make.

## Before you start

- [ ] Stop the running PlacementPilot server with Ctrl+C in its own terminal.
- [ ] Copy `placement-local.db` and any `-wal` / `-shm` files to a backup folder.
- [ ] Run `npm.cmd run build`.
- [ ] Start with `Start Placement Pilot.cmd` (or the manual uvicorn command in `docs/DEPLOYMENT_GUIDE.md`).
- [ ] Open <http://127.0.0.1:8010/api/health> and confirm `ok` and the expected versions.
- [ ] Use a synthetic or personal test account, never someone else's résumé.

## Shell and navigation

- [ ] The sidebar groups read Overview, Prepare, Practise and Apply, and the active page is visibly marked.
- [ ] On a narrow window, the menu button opens the sidebar; Escape, the backdrop and choosing a page close it.
- [ ] Press Tab once after loading: the **Skip to content** link appears, and Enter moves focus into the page.
- [ ] Changing pages updates the browser title and scrolls to the top.
- [ ] Sign out and back in with the same account; the workspace returns.

## Prepare and analysis

- [ ] Paste or upload a résumé, review every extracted section, then save.
- [ ] Add a missing project detail and confirm it appears in the saved profile.
- [ ] Choose a role template or paste a notice, review the requirements, and compare.
- [ ] Required, preferred and responsibility coverage all show a source excerpt or a clear empty state.
- [ ] Record one evidence correction and confirm the analysis revision changes.

## Résumé export controls

- [ ] Open **Analysis → Tailored résumé**.
- [ ] With more than one project, use **Move up** and confirm the preview order changes.
- [ ] Clear and restore section checkboxes; the preview and PDF selection follow.
- [ ] Select **Standard**, **Compact** and **Professional**; each download is a readable, selectable-text PDF.
- [ ] Download the same approved selection twice and confirm the second download is identical bytes.
- [ ] Change an approval after exporting, reopen the old export from the tracker/history, and confirm its PDF did not change.
- [ ] Confirm the master résumé order and wording did not change.

## Dashboard and schedule

- [ ] The hero names the next unfinished step and its button goes to the right page.
- [ ] The journey strip marks completed and current steps.
- [ ] The **Next up** panel shows application deadlines and planned mock interviews together, with overdue items marked.
- [ ] With nothing scheduled, the panel shows guidance and a working action.
- [ ] The roadmap panel shows either the current plan or an actionable empty state.

## Responsive and keyboard pass

Check widths 360, 390, 768, 1280 and 1440 (browser device toolbar):

- [ ] No horizontal page scrolling on Dashboard, Prepare, Analysis, Roadmap, Practice, Interview, Jobs or Tracker.
- [ ] Long project excerpts and the approved-PDF comparison table scroll inside their own container.
- [ ] The tracker kanban stays usable: cards can be moved with the status menu (drag is optional).
- [ ] Practice answer options and the timer remain reachable without zooming.
- [ ] Buttons, links, inputs and the menu show a visible focus ring.
- [ ] Screen-reader loading text is announced once and errors use an alert.

## Feature spot checks

- [ ] Practice: start a timed test, submit, and see a score and topic breakdown.
- [ ] Interview: open the prep pack, add a planned session with a date, check the answer-structure feedback.
- [ ] Jobs: filter by role, open a listing's official page, save one, and confirm it appears in the tracker.
- [ ] Tracker: change a stage, add a next step and date, then confirm the dashboard schedule updates.
- [ ] Roadmap: mark one step done and confirm progress changes on the dashboard.

## Learning resources

- [ ] Open a sample of roadmap resources and confirm each lands on the named platform.
- [ ] Re-check `https://www.tableau.com/learn/training` in a normal browser; it returned 403 to the automated URL audit.
- [ ] The Spring microservices resource now points to `https://spring.io/microservices`.

## Deployment and data safety

- [ ] The app starts with no AI key and no job-provider key; reviews still work offline.
- [ ] `COOKIE_SECURE=true` is configured before any HTTPS deployment.
- [ ] Backups restore: stop the app, replace the database with the backup, start, and sign in.
- [ ] Docker/PostgreSQL is treated as unverified until `docker compose up --build` is run and the same smoke path passes.

## Sign-off

- Tester:
- Date:
- Build commit / working tree:
- Browser and OS:
- Result: pass / pass with notes / fail
- Notes and screenshots:

## Implementation Report

*Source: `IMPLEMENTATION_REPORT.md`*

PlacementPilot was updated in its existing checkout. Sections 3–42 of the brief are tracked in IMPLEMENTATION_TRACKER.md. AUDIT_REPORT.md maps the 22 core acceptance criteria to concrete checks, records reproduced defects and identifies findings already handled by the baseline.

The current catalogue contains 365 skills and 37 role packs. The local workflow supports résumé extraction and review, unknown requirements, source-linked matching, readiness, read-only career-path simulations, project recommendations, timed practice, interview feedback, job matching and application tracking.

The December 12 pass closed gaps in mixed job clauses, source-grounded review of uncertain requirements, staggered PDF columns, Windows OCR, simulation against two roles, project milestones and interview-to-roadmap feedback. The optional AI extraction action sends only the selected review clauses to the configured provider after the user chooses it. It validates suggested terms against the source and leaves acceptance to the student.

Migration 005 introduces an owner-scoped interview focus table. SQLite migration rollback, retry and preservation of a pre-existing row were verified. The core runtime required no additional Python packages. Windows recognition uses the host's OCR language and Windows PowerShell. The browser checks use the optional Playwright development package.

All three API acceptance suites, the production frontend build and the desktop/mobile browser workflow passed. Of 21 focused tests, 20 passed and the private résumé test skipped. On the same 18 synthetic target-presence examples, baseline F1 was 0.846 and current F1 was 1.000. Four project-structure and four job-requirement fixtures also passed. See TEST_REPORT.md and EVALUATION_REPORT.md for scope and limitations.

Run Start Placement Pilot.cmd from the checkout. The local SQLite workflow needs no credentials. README.md and .env.example describe optional providers. The original résumé, independent held-out documents, hosted CI, PostgreSQL workload tests and live-provider calls remain unverified. The app has not been publicly deployed.

## Implementation Tracker

*Source: `IMPLEMENTATION_TRACKER.md`*

## Current checkout

Branch main. Baseline 0112434. The application keeps its PlacementPilot identity and its existing frontend, backend and storage. Migration 005 adds interview focus topics. The working changes are local. No push or deployment was performed.

## Verification and scope

| Brief area | Verified implementation | Outstanding work |
|---|---|---|
| Audit and eight reported defects, sections 3-4 | Baseline suites, code inspection and targeted fixtures. See AUDIT_REPORT.md for the original ten findings and the second-pass V2 findings. | Broader discovery on real documents |
| Taxonomy, normalization and parsing, sections 5-7 | 365 versioned skills (version 2) with categories, aliases, stable and provisional IDs, optional metadata, bounded matching, context-sensitive `Go`/`MCP`, spelling tolerance, explicit stack grouping, aligned and staggered two-column PDF reading order, ordered DOCX tables, contact filtering, contextual metrics, verified local Windows OCR on image-only pages | Irregular multicolumn layouts, richer prerequisites for every entry, confidence calibration |
| Hybrid and agentic processing, sections 8-9 | Offline analysis, constrained wording selection and opt-in review of uncertain job clauses with source-checked suggestions | Live model quality evaluation and optional agent orchestration |
| Evidence, notices and scoring, sections 10-12 | Evidence levels 0-4 with provenance, source excerpts, stack evidence, unknown list items, explicit alternatives, renormalised readiness with an insufficient-information state | Ambiguous notices still need human review. Explicit experience thresholds are preserved as eligibility text. |
| Roles, gaps, planning and tailoring, sections 13-16 | 37 role packs, ranked coverage, skill rows, evidence-backed adjacent and stretch paths, gap-based project milestones, roadmap and approved PDF export | Independent validation of career-path suggestions and richer scheduling constraints |
| Evidence graph, simulator, projects and coaching, sections 17-20 | Expandable project-to-skill evidence, read-only scoring-engine projections with cross-role comparison, project briefs, interview rubrics and roadmap follow-up | Multi-hop graph exploration, semantic grading of open-ended answers and optional voice |
| Practice, jobs, applications and dashboard, sections 21-24 | Existing API acceptance verifies timed practice, curated jobs, tracker and dashboard | External job feeds and partner-session integrations need live credentials or agreements |
| Frontend, API, storage, security and performance, sections 25-30 | Real browser smoke test on this revision, account deletion and isolation, typed payloads, SQLite foreign keys, request IDs, bounded auth attempts, per-analysis tokenization cache | Broader accessibility audit, PostgreSQL workload verification, shared rate limiting and production operations |
| Private regression and evaluation, sections 31-33 | Synthetic AI résumé, nine-skill JD, eighteen labelled candidate snippets, structure and requirement tasks and a local PDF test entry point | Original PDF absent. Independent extraction labels and a larger held-out dataset needed |
| Developer experience and delivery, sections 34-42 | Clean Windows install, local launch path, build, test harness, CI definition, Dockerfile and compose app service, audit, methodology, reports | Hosted CI, public deployment review and live-provider verification |

## Resume work

The December 12 acceptance review covers all 22 core criteria in AUDIT_REPORT.md. Tests exercised optical recognition, uncertain requirements, hypothetical scoring, interview feedback, account isolation and rollback on a failed SQLite migration. The compiled browser smoke test includes desktop and mobile.

The next core task is evaluation on independently labelled, unseen documents, especially irregular columns and ambiguous free-form notices. If the private résumé becomes available, place it in `local_tests/resume.pdf` and run the focused suite, then review detected project boundaries against the original privately.

Run the following from the checkout with its virtual environment active.

1. python -m unittest backend.test_career_analysis
2. python -m backend.acceptance
3. python -m backend.acceptance_v2
4. python -m backend.acceptance_v3
5. python -m backend.evaluate
6. npm.cmd run build
7. python -m backend.browser_smoke

## Project Report

*Source: `PROJECT_REPORT.md`*

## Abstract

PlacementPilot connects résumé evidence, job requirements and placement preparation in a single local application. A student can inspect why a skill received credit and then move from a missing requirement to practice, a project or an interview drill. The implemented system uses deterministic scoring and an optional constrained editing assistant.

## Problem and objectives

Keyword coverage alone offers limited guidance on what a candidate has actually demonstrated. A profile link can contain a technology name. A technology stack can list a tool without explaining its use. The project aims to preserve source evidence, expose ambiguous matches, retain unfamiliar job requirements and give students actionable preparation steps. It also needs to preserve existing student work when an analysis changes.

## Existing and proposed system

The existing application already provided authenticated profiles, role comparison, practice, job matching and tracking. The upgrade adds a data-driven taxonomy, project grouping, alternative requirements and normalized readiness. Students can trace evidence and explore a hypothetical skill improvement using the existing Analysis page.

## Design and implementation

The React client talks to FastAPI, which stores a reviewed profile and per-target snapshots. A versioned catalogue normalizes aliases. A deterministic parser assigns sections and groups projects. Skill rows combine exact evidence, related credit and cited source text. Readiness uses only applicable components. Timed attempts, roadmaps, export and account data use the same owner model. Source selection and review precede PDF generation.

Optional AI chooses among bounded local edits. It cannot insert generated claims into the résumé. The offline workflow covers the entire analysis path. The architecture, API, relational model, scoring formula and privacy behavior are detailed in the companion documents.

## Testing and results

The original three acceptance suites passed at baseline. An additional targeted regression suite exercises AI requirements, unknowns, project stacks, dates, links, alternatives, optional groups, related credit and constrained provider replies. Browser automation checks the compiled application. On eleven labelled synthetic snippets, target-presence F1 rose from 0.842 to 1.000. The small development corpus limits generalization. See EVALUATION_REPORT.md and PERFORMANCE_REPORT.md for denominators and timing.

## Limitations and future work

The application needs independent evaluation on unseen résumés, multicolumn PDFs and realistic mixed job requirements. Role ranking and readiness are document heuristics. Their relationship to hiring outcomes is unmeasured. Public deployment and live providers require separate verification. Optional voice coaching, model-assisted document extraction and a wider multilingual evaluation remain future work.

## Conclusion and project references

The implemented workflow preserves a visible connection between each target, the candidate’s source material and a next preparation step. Project references are the checked-in implementation in backend/catalog.py, backend/evidence.py and backend/match.py, its labelled evaluation in backend/evaluate.py, and the test reports in this directory.
