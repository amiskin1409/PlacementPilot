# PlacementPilot Phase 14E release readiness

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
