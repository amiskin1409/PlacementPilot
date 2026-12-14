# Release checkpoint and staging inventory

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
