# PlacementPilot continuation integration QA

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
