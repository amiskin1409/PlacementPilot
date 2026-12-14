# OpenCode handover audit

Audit date: 2026-12-13 · Baseline commit: `e03cc5b` plus the uncommitted Phase 5
working tree. No Git reset, clean or commit was performed.

## Discovered state

| Area | Finding |
| --- | --- |
| Git | `e03cc5b` is the latest commit. Phase 5 and Phase 6 work is uncommitted. No Phase 7 files existed. |
| Backend import | `backend.main` imported successfully before any edit. |
| Migrations | `001`–`005` plus `010_preparation_tasks.sql`. Migrations are forward-only and consistent. |
| Tests before edits | **153 passed, 2 optional private-PDF skips** (12 subtests). |
| Frontend | `npm run build` passed before edits; asset `index-DD1xu3uS.js`. |
| Live server | Port 8010 advertised review format 9, preparation 1, roadmap 2. The worker was stale until recycled. |
| Phase 5 | Implemented by Codex, including the Stage 1 transitive-foundation fix. |
| Phase 6 | Implemented by Codex: budgeted roadmap, resource fallback, progress history, adaptive revision and topic practice. |
| Phase 7 | **Not started.** `review.py`, `documents.py` and `routes/review.py` had no tailoring implementation. |

## Work completed by Codex (preserved)

1. Phase 5 skill-gap analysis, preparation planner, dependency catalogue,
   exact/beam bundle search, career comparison, progress and database tables.
2. Phase 5 Stage 1 correction: option selection counts distinct transitive
   foundations so React fits a 13-hour budget instead of an infeasible Next.js
   choice.
3. Phase 6 adaptive roadmap connected to the selected Phase 5 strategy,
   including budgeted scheduling, resumable progress, skipped foundations,
   difficulty reviews and canonical-topic practice.

## Work completed by OpenCode

1. Verified Phase 5 and Phase 6 against the current tree (no regressions).
2. Added `backend/tailor.py`: deterministic project ranking by supported
   evidence, skill normalisation/de-duplication, duplicate-line removal and a
   before/after ATS comparison.
3. Connected tailoring proposals to the existing approval workflow
   (`order:projects`, `order:skills`, `dedupe:<section>`) and made approved
   changes flow to the tailored PDF.
4. Raised the review format to **10** with an explicit cache invalidation and a
   `tailoring` payload. Old format-9 cached reviews rebuild automatically.
5. Added the Tailored résumé review panel with original/proposed order,
   reasons, evidence, ATS comparison, unchanged readiness, excluded skills and
   **Restore original order**.
6. Added `backend/test_phase7.py` (10 independent cases) and extended the
   browser smoke journey with tailoring approval/restore checks.
7. Re-verified the full boundary and updated the reports.

## Implementation order used

1. Handover audit and baseline tests.
2. Phase 5/6 verification.
3. Phase 7 pure module (`tailor.py`) and unit tests.
4. Approval/PDF integration and API tests.
5. Review format bump and frontend panel.
6. Full regression, acceptance, evaluator, build, browser and live health.

## Remaining work / next tasks for Codex

- Advanced LLM paraphrasing with factual-claim validation is deliberately
  deferred.
- DOCX export and large template systems are not implemented.
- Optional: add per-project manual ordering controls (the current foundation
  supports relevance ordering and restore only).
- Optional: verify curated learning-resource URLs over the network. The
  existing catalogue is reused unchanged and was not network-verified.

## Exact resume commands

```powershell
cd "C:\Users\HP\Desktop\Placement Pilot"
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -rs
.\.venv\Scripts\python.exe -m backend.acceptance
.\.venv\Scripts\python.exe -m backend.acceptance_v2
.\.venv\Scripts\python.exe -m backend.acceptance_v3
.\.venv\Scripts\python.exe -m backend.evaluate
npm.cmd run build
.\.venv\Scripts\python.exe -m pip check
$env:BROWSER_CHANNEL="chrome"; .\.venv\Scripts\python.exe -m backend.browser_smoke
```

If port 8010 is stale, recycle only its worker (never the reloader parent) when
no established connection exists:

```powershell
$conn = Get-NetTCPConnection -LocalPort 8010 -State Listen
Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq $conn.OwningProcess }
# Stop the child worker only; uvicorn --reload starts a new one.
```
