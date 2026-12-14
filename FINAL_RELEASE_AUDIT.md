# PlacementPilot final local release audit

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
