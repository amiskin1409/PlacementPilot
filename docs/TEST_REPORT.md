# Test report

Verified locally on December 12, 2026 in the existing Windows checkout. The original three acceptance suites and frontend build also passed on baseline commit 0112434 before edits.

| Final check | Result |
|---|---|
| python -m unittest backend.test_career_analysis | 18 discovered, 17 passed, 1 skipped, 0 failed |
| python -m backend.acceptance | Passed. Includes text-based PDF, DOCX, UTF-8 text, aligned two-column PDF, upload rejection, evidence, export, revision conflicts and account isolation. |
| python -m backend.acceptance_v2 | Passed. Includes study plans, timed practice, jobs, tracker, interview, offline wording, logout, account deletion and authentication throttling. |
| python -m backend.acceptance_v3 | Passed. Includes role rankings, ATS groups, reviewed résumé and PDF, revision invalidation and unseen-first questions. |
| npm.cmd run build | Passed strict TypeScript and the Vite production build. |
| python -m backend.browser_smoke | Passed against the compiled client in headless Chrome. Exercised the readiness breakdown, keyword simulation, project evidence and written-answer feedback. |
| python -m backend.evaluate | 18 synthetic profiles, 25 true positives, 0 false positives, 0 false negatives; project-structure and requirement-extraction fixtures each 4/4. |
| git diff --check | Passed. |

The 18 focused tests cover the catalogue, ambiguous `Go`/`MCP` tokens, typo and `NoSQL` handling, heading subtitles, bare stack grouping, evidence levels 0–4 and source priority, requirement framing and preservation, readiness normalisation and bounds, related-credit caps and the nine-skill Generative AI notice.

The three acceptance modules are assertion scripts. Each result above represents one complete suite. The SQLite verification used disposable databases. The browser smoke test needs a compiled client, Playwright for Python (verified with 1.65.3) and an installed Chrome browser; `BROWSER_CHANNEL` can select another installed Playwright browser channel.

The skip is the actual private PDF test because `local_tests/resume.pdf` was absent. The synthetic replacement ran. The FastAPI test client emits a Starlette deprecation warning about its httpx transport. Hosted CI, live model output, licensed job APIs and PostgreSQL were not exercised.
