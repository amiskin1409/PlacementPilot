# Test report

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
