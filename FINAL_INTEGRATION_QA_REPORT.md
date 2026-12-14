# Final integration QA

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
