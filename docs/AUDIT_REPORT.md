# PlacementPilot audit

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
