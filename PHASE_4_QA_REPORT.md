# Phase 4 · ATS and job-description matching audit

## Executive summary · 13 December 2026

Phase 4 exercised JD extraction, human review, target persistence, ATS arithmetic, evidence, coaching, eligibility and reanalysis in the existing FastAPI/React application. The full regression suite passed 113 tests, including 40 Phase 4 cases. Two private-PDF tests skipped. All three acceptance programs and the extended Chrome browser journey passed. All account, upload and write tests used disposable SQLite data.

The Java fixture produced **58/100 ATS and 47.4% evidence readiness**. The ML fixture produced **52/100 and 63.9%**. The DevOps fixture produced **30/100 and 4.7%**, with zero mandatory coverage and zero project relevance. The ATS figures are local checklist estimates. Employer screening results and selection probabilities were not measured.

## Architecture and scope

Prepare accepts pasted text or the existing supported uploads. The backend parses clauses into required, preferred, responsibilities, eligibility, deadlines and unresolved wording. The student reviews these fields before creating a company-specific analysis. Each saved analysis records the reviewed target and résumé snapshot, with an owner and revision. The evidence engine classifies source excerpts, and the matching engine produces independent keyword, format, project and readiness results. The same reviewed target feeds the PDF review and newly generated roadmap.

The optional AI requirements endpoint receives selected unresolved JD clauses only. Core parsing, eligibility, scoring, coaching and all reported numerical results run offline. Verified practice counts use first-seen correct technical answers on on-time submissions for the signed-in student's matching topics. They are reported separately from document evidence.

## Baseline captured before production changes

Local checks used the fictional vacancies and anonymous résumé in `backend/test_phase4.py`. The configured private résumé and workspace PDF fixture were unavailable. The technical slots in the Java, ML and DevOps notices produced ATS estimates of 58, 52 and 30, and readiness of 47.4, 63.9 and 4.7 respectively. Java's degree requirement was absorbed by the responsibilities section. Review of the 3.1 rubric confirmed that these are two independent calculations.

| Severity | Baseline reproduction | Root cause in original checkout |
|---|---|---|
| High | Good-to-have Git was required. Willingness to learn AWS was required. Work authorization became the Authorization technical skill. | Incomplete heading, eligibility and modality patterns in `backend/requirements_parser.py:7` and default required section in `:100`. |
| High | Python with either Flask or FastAPI became one three-way choice. | `listed_terms` at `backend/requirements_parser.py:62` flattened all technologies in an OR clause. |
| Medium | Degree qualification after responsibilities stayed in responsibilities. Backlogs became a preferred skill. | Eligibility detection ran after the responsibilities short circuit, with few recognized conditions. Analysis rendered strings and had no eligibility evaluator. |
| Medium | Whitespace-only input passed minimum length. Edited mandatory/preferred duplicates could persist. | `backend/main.py:163` and `:290` accepted untrimmed input and normalized each group independently. |
| Medium | No in-place requirement revision or explicit way to recompute a historical target with current profile evidence. | `backend/main.py:321` only accepted decision, detail, approval and reference changes. |

| Medium | ML evaluation had source evidence despite the literal keyword being absent. The keyword badge still showed a hit. | The Analysis keyword list rendered the broader evidence-presence flag from the API. It now renders the keyword flag and identifies semantic-only support. |
| Medium | An empty technical target displayed a format-only value under a target-specific ATS label. | The legacy checklist score fell back to format when keyword coverage was unavailable. The API now exposes a nullable target estimate, and the analysis and dashboard display its availability explicitly. |
| Medium | Returning from requirement review to a populated JD changed the text area's accessible name. | The Job description label in Prepare wrapped the textarea. An explicit accessible name now remains stable when the field is remounted. |
| Medium | A long uninterrupted token made unnecessary catalogue scans. | Oversize individual clauses now remain available for review before technical term scanning. Whole-input validation allows at most 100,000 characters. |

## Matching and score verification

| Fictional target | Mandatory literal hits | Preferred literal hits | Format | Weighted keywords | ATS before → after | Readiness before → after |
|---|---:|---:|---:|---:|---:|---:|
| Associate Java Backend Developer | 8/9 | 0/6 | 50 | 67 | 58 → 58 | 47.4 → 47.4 |
| AI/ML Engineer | 5/7 | 0/7 | 50 | 54 | 52 → 52 | 63.9 → 63.9 |
| DevOps | 0/6 | 2/5 | 50 | 10 | 30 → 30 | 4.7 → 4.7 |

For each available group, divide literal hits by reviewed slots. Combine unrounded group percentages using weights 3 and 1. Omit absent groups and round to a whole percentage. Format is the rounded percentage of available format-check weight passed. Average format and rounded keyword coverage equally, then round once more. All these integer rounds use nearest with ties to even. Java therefore yields round((50 + 67)/2) = 58. ML yields 52 and DevOps yields 30. Checks carry their own group-relative deductions. An absent target estimate displays as unavailable. The legacy score field remains available for the format-only checklist. The fixture tests independently rebuild the integer estimates and the Phase 3.1 readiness calculation.

Java's nine slots include separate Data Structures and Algorithms. Spring Boot, REST APIs and PostgreSQL have implementation excerpts. Java is associated with the portfolio stack. OOP, Data Structures and Algorithms are academic; Git is listed. SQL has a database clue and requires verification. All six preferred technologies lack direct evidence. The six responsibility bullets stay available as duties; they contribute no additional mandatory slots.

All six ML concepts other than scikit-learn have demonstrated evidence; five of the seven required slots have an affirmative literal hit. Evaluation metrics support Model Evaluation. TensorFlow, PyTorch, Deep Learning and AWS receive no automatic implementation evidence. For DevOps, Python and Git contribute only to the preferred group. Earlier Phase 3.1 tests also reran for API Design, Database Design, Query Optimization, Data Visualization, algorithm context and duplicate project claims.

## Natural language, alternatives and failure cases

| Prose fixture | Previously extracted issue | Expected and observed after correction | ATS before → after |
|---|---|---|---:|
| Integration trainee | Git mandatory | Java or Python in one mandatory slot; Git preferred; minimum CGPA separate | 75 → 75 |
| Web trainee | Prior-experience waiver discarded | React mandatory, Docker preferred, experience explicitly waived | 62 → 62 |
| Platform trainee | Python counted as an alternative to a framework; backlogs became a skill | Python mandatory plus one Flask/FastAPI slot; PostgreSQL preferred; backlogs separate | 69 → 75 |
| Analytics minimum qualifications | Tableau and willingness-to-learn AWS mandatory; location discarded | SQL mandatory, Tableau preferred, willingness reviewed, location separate | 25 → 25 |
| QA trainee | Work authorization counted as technical Authorization | NimbusWidget retained as a custom mandatory slot; Docker waived; Git preferred; authorization separate | 38 → 38 |

Separate regression cases cover Java/Python, React/Angular/Vue, PostgreSQL/MySQL, the three cloud providers, Docker AND Kubernetes, grouped alternatives, reordered aliases and duplicates across priority groups. Nested alternatives and ambiguous comma/OR tails retain their original text for review. Introductory narrative and aspirational statements can be reviewed without score credit. Unknown short technology names survive as provisional requirements. The detailed JD inputs follow below.

The API returned 422 for empty, whitespace-only and 100,001-character notices. Short, Unicode-only and punctuation-only notices with no assessable terms yielded unavailable technical results. Tests exercised a 100,000-character token, a thousand repeated lines, malformed bullet markers and duplicate aliases. The browser disabled comparison and showed a correction message for an empty requirement set. Repeating Python 100 times left skill strength and readiness unchanged. The false-match tests covered all eight traps in the brief, including financial transactions, React/TypeScript, PostgreSQL/SQL and negated skills.

## Eligibility and recommendations

| Reviewed condition | Result on the undergraduate fixture |
|---|---|
| Minimum CGPA 7.0 or 8.0, tested separately | Meets each threshold with an explicit 8.35/10 |
| Minimum CGPA 9.0 | Does not meet |
| Minimum 75% academic percentage | Information unavailable; no conversion from CGPA |
| Bachelor's degree in Computer Science | Requires verification of completion |
| Specific graduation year | Information unavailable |
| Fresher; 0–1 years | Meets on the explicit statement of no professional experience |
| Minimum two years of professional experience | Does not meet on that same evidence |
| No active backlogs; location; work authorization | Information unavailable for each condition |

An empty employment section alone cannot establish zero years. The evaluator uses reviewed education and professional-experience fields for threshold decisions. Separate conditions retain their source wording. Alternative or uncertain eligibility rules require human review. No academic project becomes employment. Eligibility has zero score weight. Coaching distinguishes missing mandatory skills, indirect SQL clues, academic knowledge, listed skills, project associations, optional gaps, documented outcomes and conditions to verify. Recommendations request observed measurements only.

## Target management and browser results

Target revisions normalize aliases and groups, reject stale revision writes with HTTP 409, and recalculate against the saved snapshot. The original JD remains available. Target-local evidence corrections are retained for requirements that survive an edit. Saving revised requirements clears prior export approvals. Editing the master résumé flags an older comparison. The student can explicitly replace its snapshot with the current reviewed profile; this clears target-local résumé edits, decisions and approvals. Other targets keep their snapshots. Per-revision review caching and the updated review-format version prevent reuse of prior generated reviews. Historical study plans remain saved; generating a new plan uses the current analysis.

Playwright ran the original smoke journey and the Phase 4 extension against a compiled client on a disposable loopback server. It signed out and signed in, uploaded the synthetic résumé as UTF-8 text, saved the review, exercised invalid-JD feedback, extracted the Java vacancy and inspected eligibility, evidence, coaching, readiness and ATS. It revised this target to Kubernetes alone, observed the ATS change from 58 to 25, refreshed the browser, switched to the other company target, updated that target's historical résumé and returned to verify the first target still scored 25. API regressions additionally covered moving Git from mandatory to preferred, removing SQL, adding a custom technology, re-login and unchanged master content.

The browser completed transitions to the populated views, including after recalculation and refresh. Desktop 1280 px and mobile 390 px overflow checks passed. The final run recorded **53 HTTP 200 API responses and one expected 401** from the signed-out workspace probe, one corresponding console error, zero transport failures and zero unhandled page exceptions. The controls exercised in these journeys completed their actions. Browser summary timings were 21 ms median for two uploads, 14 ms for six role-ranking requests, 53 ms for two analysis requests and 5 ms for eight workspace requests.

## Local performance

Twelve sequential measurements per operation used the Java fixture. HTTP measurements include the in-process FastAPI test client, student lookup and serialization. The recommendation measurement includes generating the underlying insights.

| Operation | Median ms | Maximum ms |
|---|---:|---:|
| JD extraction | 0.503 | 0.633 |
| Reviewed requirement normalization | 0.054 | 0.224 |
| Standalone ATS check | 10.591 | 16.644 |
| Target evidence rows | 2.130 | 2.725 |
| Insights with recommendations | 3.664 | 4.603 |
| Repeated saved-analysis insights HTTP request | 8.621 | 13.016 |

The standalone and composed measurements run under different request-local scan-cache scopes. These samples describe local fixture latency only.

## Verification, privacy and limits

| Executed check | Result |
|---|---|
| Backend acceptance V1, V2 and V3 | All passed on disposable SQLite databases |
| Full pytest run with cache provider disabled | 113 passed, zero failed, 2 optional private-PDF skips |
| Synthetic evaluation | 18 profiles, 24 true positives, zero false positives or missed labels; all four structure and four requirement cases passed |
| TypeScript/Vite production build | Passed |
| Python dependency consistency | No broken requirements |
| Chrome production-client smoke plus Phase 4 journey | Passed |
| Optional provider | Offline path and mocked provider failure/unsupported suggestions passed; existing source-grounding and timeout regressions passed |

Initial verification exposed a local pytest temporary-directory permission error. The API test fixture now uses a fresh shared in-memory SQLite database per test. An early browser run used the wrong starting step for a returning student. Correcting that navigation exposed the JD accessible-name issue on returning from review. The corrected flows passed the final run.

The allowed local fixture locations contained no private PDF. All reported résumé results are synthetic. The tests did not sign in to, upload to or edit a real student account. Core analysis sends no data to a paid provider. Optional clause interpretation uses bounded inputs, redacts supported contact patterns, requires structured output and checks suggestions against the submitted clause before a student can accept them. A live provider was not contacted. Treat evidence and eligibility as student-reviewed claims. Text parsing cannot establish document authenticity, legal eligibility or employer-specific screening policy.

Known limits include unfamiliar prose, scope across poorly delimited headings, incomplete dates, unnamed academic scales, ambiguous degree equivalence, relocation and sponsorship conditions. Individual clauses longer than 2,000 characters are preserved for review. Saved analysis deletion is not supported by this interface; disposable test databases provided cleanup. Browser testing covered local Chrome on Windows. External providers, other browser engines, PostgreSQL under load and employer ATS systems were outside this run.

## Implementation files

| Area | Files |
|---|---|
| Parsing, eligibility, score explanations | `backend/requirements_parser.py`, `backend/eligibility.py`, `backend/match.py` |
| Target persistence, ownership, revision and derived results | `backend/main.py`, `backend/deps.py`, `backend/routes/insights.py`, `backend/routes/review.py`, `backend/routes/dashboard.py` |
| Prepare, Analysis and dashboard views | `src/pages/Prepare.tsx`, `src/pages/Analysis.tsx`, `src/pages/Dashboard.tsx`, `src/api.ts`, `src/main.tsx` |
| QA and documentation | `backend/test_phase4.py`, `backend/browser_smoke.py`, `docs/SCORING_METHODOLOGY.md`, this report |

## Manual verification checklist

1. In a test account, upload the anonymous fixture and confirm its three projects and reviewed skill list.
2. Paste the Java vacancy. Check nine mandatory slots, six preferred slots, six duties and two eligibility conditions.
3. Open Analysis. Verify ATS 58, readiness 47.4%, and the quoted Spring Boot, REST and PostgreSQL evidence. Check the SQL verification prompt.
4. Use the ML and DevOps notices in separate targets. Compare the literal hit counts with the semantic evidence in the table.
5. Edit requirements on one target, save, reload and reopen it. Switch companies and verify the other analysis and the master résumé.
6. Edit the master profile. Inspect the historical-snapshot notice, then refresh only the intended target.
7. On mobile, expand evidence and eligibility. Check long text, navigation and absence of horizontal overflow.

## Full fictional vacancy inputs

### Java backend

> Company: Test Technologies Pvt. Ltd.
> Role: Associate Java Backend Developer
> Experience: Fresher / 0–1 years.
> Required:
> - Java
> - Spring Boot
> - REST APIs
> - SQL
> - PostgreSQL
> - Object-Oriented Programming
> - Data Structures and Algorithms
> - Git
> Preferred:
> - Docker
> - JUnit
> - Hibernate
> - Maven
> - Microservices
> - AWS
> Responsibilities:
> - Develop backend services using Java and Spring Boot.
> - Design RESTful APIs.
> - Design relational database schemas.
> - Optimize database queries.
> - Implement user authentication.
> - Write unit tests and participate in code reviews.
> Qualification:
> Bachelor's degree in Computer Science or related discipline.

### AI/ML engineering

> Required: Python, Machine Learning, Data Preprocessing, Feature Engineering, Model Training, Model Evaluation and scikit-learn.
> Preferred: TensorFlow, PyTorch, Pandas, NumPy, Docker, MLflow and AWS.

### DevOps

> Required: Linux, Docker, Kubernetes, CI/CD, Terraform and AWS.
> Preferred: Jenkins, Prometheus, Grafana, Python and Git.

### Integration trainee

> Role: Integration trainee
> Must have Java or Python. Good to have Git. Minimum CGPA of 7.0.

### Web trainee

> Role: Web trainee
> Essential: React. Familiarity with Docker is preferred. No prior experience necessary.

### Platform trainee

> Role: Platform trainee
> Mandatory: Python with either Flask or FastAPI. Nice to have PostgreSQL. No active backlogs.

### Analytics qualifications

> Minimum qualifications: SQL. Exposure to Tableau is an added advantage. Willingness to learn AWS. Location: Pune.

### QA trainee

> Role: QA trainee
> Required: NimbusWidget. Docker is not required. Desirable: Git. Work authorization required.

## Phase 4.1 — Real-résumé QA follow-up

The manual Java backend case supplied with the brief reported 78% ATS, 88.9% required and 0% preferred keyword coverage, 66.7% overall keyword coverage, 88% format and 47.8% evidence-based readiness. Those figures are the user’s baseline. All reruns below used fictional notices, synthetic profiles and disposable test databases. The private PDF was unavailable for replay.

| Finding and root cause | Verified behavior after correction |
| --- | --- |
| Eligibility looked for a candidate experience statement. The singular fresher pattern also missed the plural permission. | “Freshers are eligible” meets the employer’s experience condition even with an empty employment section. A positive minimum still requires a candidate fact. Conditional waivers receive review. A combined permission, degree and CGPA fixture produces three independent results. |
| SQL appeared in the mandatory verification bucket, while review text, draft learning gaps and some role lists inferred absence from the direct evidence flag. | Rows now carry the primary coaching state alongside direct evidence and keyword presence. PostgreSQL or query evidence can prompt SQL verification with zero direct SQL credit. Literal ATS coverage still reports the absent term. |
| The review treated all project lines as bullets and added the same example result to each line without a metric. | Project blocks retain titles, stack lines, order and original excerpts. A relevant descriptive line can prompt for API scale or latency, database schema or query measurements, dashboard scope, or measured model performance. Prompts are optional, separate from the editable draft and limited to one per measurement category per project. |
| Individual skill advice had two generic branches. The keyword checklist also produced a duplicate high-severity preferred warning. | A mandatory gap has high priority and an optional gap has low priority. Academic, listed, project-associated and indirect evidence each receive different guidance. The ATS checklist continues to show literal coverage. Cached reviews regenerate on first access. |
| The simulator applied assumptions to already demonstrated rows, including hypothetical keyword presence, and charged study time on every selection. | Demonstrated requirements earn zero additional readiness or study hours. A skill can satisfy a matching alternative in a comparison target. Projection uses the existing readiness formula and holds observed project evidence fixed. |
| Older saved drafts could contain a generated bracketed instruction. | The suggested and tailored PDF endpoints reject recognized unfinished coaching markers and request a correction. No placeholder or measurement question is inserted into new résumé content. |

### Verification

The Phase 4 synthetic Java fixture still scores **58% ATS and 47.4% readiness**, with eight of nine required keywords and zero of six preferred keywords. The ML and DevOps scoring fixtures also retain their earlier expected results. No score weights were changed.

The simulator API regression creates an approved fact and a correctly answered, submitted technical practice attempt. It checks required-only, preferred-only, combined, repeated, already demonstrated and alternate-role scenarios. The test compares the saved analysis, actual insights, master workspace, submitted result and extracted tailored PDF text before and after simulation.

| Check | Result |
| --- | --- |
| Backend acceptance suites 1, 2 and 3 | All passed |
| Full pytest run | 125 passed, 2 skipped because the optional private PDFs were unavailable |
| Offline evaluator | 24 true positives, zero false positives or negatives across 18 profiles. All four structure and all four requirements fixtures passed. |
| Production frontend build and pip dependency check | Both passed |
| Compiled Chrome smoke journey | Passed, including the fresher permission and SQL review in the UI, simulation, career comparison and mobile navigation. Zero page exceptions and zero transport failures. One expected unauthenticated workspace request returned 401. |

Implementation files were `backend/eligibility.py`, `backend/requirements_parser.py`, `backend/match.py`, `backend/evidence.py`, `backend/review.py`, `backend/routes/insights.py`, `backend/routes/review.py`, `backend/main.py`, `src/api.ts` and `src/pages/Analysis.tsx`. Verification and documentation changes are in `backend/test_phase4.py`, `backend/browser_smoke.py`, `README.md` and this report.

The permission and project classifiers use deterministic text patterns. Unusual conditional clauses and ambiguous project formatting still benefit from human review. Optional measurement prompts depend on recognizable text in the descriptive line. The export check covers the application's known legacy markers. Live paid AI behavior and private-PDF extraction were outside the synthetic rerun.

## Final Phase 4.1 debugging — the server on port 8010

**Confirmed cause.** The previous report verified a newly started process on port 8011. Port 8010 still had the older Python process (PID 21240). Both served the same compiled JavaScript bundle from disk. The signed-in Chrome tab on 8010 displayed “SQL is missing from your résumé” and “Java needs stronger evidence”. Opening the same historical target’s authenticated review endpoint returned those strings and review format 7. A read-only inspection found two persisted version 7 reviews. Regenerating against an old server runs its old builder again.

**Request path.** In `src/pages/Analysis.tsx`, Review calls `loadReview` and renders the titles, details and severity from the response. The Improved résumé tab reads the same response’s `rewritten` field. Both regenerate buttons POST to `/api/analyses/{id}/review`. In `backend/routes/review.py`, GET checks the owner, analysis revision and review format before using a cached payload. POST calls `_build` directly. Both build paths call `match.insights` and `review.build_review`, then save the combined review under the current analysis revision. The React client replaces the entire review with the returned payload.

**Corrections.** Both local servers were restarted with backend reload enabled. The new health response exposes `review_format: 9` for checking the running process. Format 9 invalidates version 7 and 8 payloads on access. `backend/match.py` now supplies skill-specific coaching alongside the primary evidence state. The review, Evidence tab, biggest gaps and newly generated roadmap steps reuse it. Job gap lists also use the primary state. `src/api.ts` and the draft preview now include coursework and certifications, which the previous preview omitted even when the API and PDF contained them. Other affected functions are `backend/review.py:build_review`, `backend/roadmap.py:generate` and `backend/main.py:health`.

| Requirement | Historical version 7 | Version 9 API and rendered Review |
| --- | --- | --- |
| SQL | SQL is missing from your résumé · high | Verify SQL · high. Related database evidence prompts a practical query-writing exercise. |
| Java | Java needs stronger evidence · high | Java is project-associated · high. Describe the part personally implemented. |
| OOP | OOP needs stronger evidence · high | OOP has academic evidence · high. Implement a small exercise. |
| Data Structures, Algorithms | Each needs stronger evidence · high | Each has academic evidence · high. Complete a timed coding exercise and explain the implementation and complexity. |
| Git | Git needs stronger evidence · high | Git is listed · high. Verify branching, committing and resolving a merge conflict. |
| Docker, AWS | Each is missing from your résumé · medium | Each has no supporting evidence · low. |

**Historical data.** Both actual saved analysis revisions were copied read-only into a disposable local database and exercised through the authenticated GET endpoint with AI disabled. Each upgraded to format 9, returned the eight outcomes above and retained exactly one coursework line and four certification lines. Each scored 78% ATS and 47.8% readiness. Tests made no changes to the original snapshots, master profile or approvals.

**Browser and API regressions.** `backend/fixtures/review_v7.json` was generated with the older review builder using a synthetic résumé. `backend/test_phase4.py` exercises historical and fresh targets, cache hits, regeneration, both PDF exports and preservation of saved analysis data. `backend/browser_smoke.py` checks visible coaching and severity for all eight entries, reloads a saved target with the version 7 cache installed, and exercises Regenerate draft after reseeding the old cache. The captured POST returned format 9; the UI showed the coursework and certification sections and the refreshed coaching. Chrome recorded 61 successful API responses, one expected unauthenticated request, zero transport failures and zero page exceptions.

**Final checks.** All three backend acceptance suites passed. Pytest reported **127 passed, 2 skipped** (optional private-PDF fixtures unavailable). The evaluation suite reported 24 true positives, zero false positives and zero false negatives, with all eight structure and requirements fixtures correct. The production frontend build and dependency check passed. Both local health endpoints reported format 9.

**Verification boundary.** The original signed-in browser and its historical API were observed directly before restart. After restart, browser control paused when it detected user input. The updated UI observations above came from the compiled Chrome regression on a disposable database. The actual saved targets were verified through the isolated API replay. A live tab already displaying the previous response needs a reload or regeneration to fetch the updated payload.
