# Phase 15B — Real Job Discovery and Matching Report

**Branch:** `feature/phase-15-jobs`
**Baseline:** `ac9e7f5`
**Date:** 2026-12-17

---

## 1. Features Implemented

### Real Job Integration
- **Configurable Greenhouse Job Board adapter** (`backend/job_sources.py`): Uses the unauthenticated public Greenhouse Job Board API (`https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`) for employer-approved boards (`JOBS_PROVIDER=greenhouse`, `JOBS_GREENHOUSE_BOARD=<token>`, optional `JOBS_GREENHOUSE_COMPANY`).
- **Preserved aggregators:** Existing Adzuna, JSearch (RapidAPI), and Jooble adapters remain intact and disabled by default.
- **Official employer links & validation:** Every listing's `apply_url` is canonicalized and validated with `opportunities.canonical_url`; malformed or non-HTTP(S) links (such as `javascript:` URIs) are dropped.
- **Source attribution:** Clearly distinguishes `Sample data` (`synthetic`), `Imported by you` (`user-imported`), `Greenhouse (<Company>)` (`provider`, `verified=True`), and aggregator live listings.

### India-Specific Job Discovery
- **Location alias normalization** (`backend/opportunities.py`): Bidirectional normalization and matching for `Bengaluru` / `Bangalore` (as well as `Mumbai`/`Bombay`, `Chennai`/`Madras`, `Kolkata`/`Calcutta`, `Gurugram`/`Gurgaon`, `Delhi`/`New Delhi`/`Delhi NCR`).
- **India-specific remote eligibility:** Evaluates `remote_eligibility` (`india`, `restricted`, `unknown`, `not_applicable`) from location and description evidence, preserving `unknown` when country eligibility is not stated.
- **Stage & experience filtering:** Distinct filtering for `internship`, `graduate`, `fresher`, `entry-level`, and `full-time` roles, plus `remote_scope` filtering and `experience_levels` preference support.

### Intelligent Job Matching
- **Evidence-based scoring & explanation:** Explains match scores via `explanation` (`50% required skills + 20% preferred skills + 20% role readiness + 10% career relevance`) and surfaces `required_alignment`, `preferred_alignment`, `readiness`, `career_relevance`, `matched`, `partial`, `missing_required`, `partial_required`, and `missing_preferred`.
- **Separate eligibility display:** Displays `eligibility` (`meets`, `check`, `fails`, `unknown`) and `remote_eligibility` separately from match percentages without fabricating requirements.
- **Preparation activity recommendations:** Recommends up to 4 targeted preparation activities (`prep_activities`) from `backend/data/resources.json` for missing required, unverified, and missing preferred skills.

### Job Lifecycle
- **Duplicate prevention:** Deduplicates by `(provider, external_id)`, canonical `apply_url`, and normalized `(title, company, normalized_location, employment_type, deadline)` (catching `Bengaluru`/`Bangalore` duplicates).
- **Expiry & withdrawal handling:** Recognizes `expired`, `withdrawn`, and `closed` statuses (including past-deadline listings), suppresses them from default recommendations, and preserves them in `saved_only=true`, `include_closed=true`, and the application tracker.
- **Freshness & error handling:** Surfaces `last_refreshed` timestamp and `stale` flag in `/api/jobs`; handles HTTP 429 (`quota_exhausted`), timeouts (`504`), auth errors (`502`), and malformed payloads (`502`) without wiping cached or saved jobs.
- **Application tracker integration:** Save/unsave, analyze job, and add-to-tracker actions preserve application history; PlacementPilot never auto-submits applications.

### Frontend & User Experience
- Upgraded [src/pages/Jobs.tsx](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/src/pages/Jobs.tsx) with dedicated stylesheet [src/jobs.css](file:///c:/Users/HP/Desktop/PlacementPilot-Jobs/src/jobs.css) preserving the Indigo & Teal design system across Light, Dark, and System themes.
- Added freshness status bar, separate eligibility strip, score breakdown grid, preparation activity recommendations, and `remote_scope` / `include_closed` filters.
- Verified responsive layout with zero horizontal overflow at `360px`, `390px`, `768px`, `1280px`, and `1440px`.

---

## 2. Files Created and Modified

- **Created:**
  - `backend/test_phase15b.py` — Dedicated Phase 15B regression suite (6 test functions covering providers, Greenhouse adapter, India normalization, dedupe, errors, expiry, prep, and tracker persistence).
  - `src/jobs.css` — Dedicated responsive, theme-aware Jobs stylesheet.
  - `local_tests/phase15b-screenshots/jobs-light-1280.png` — Light theme desktop screenshot.
  - `local_tests/phase15b-screenshots/jobs-dark-1280.png` — Dark theme desktop screenshot.
  - `local_tests/phase15b-screenshots/jobs-mobile-390.png` — Mobile 390px screenshot.
  - `PHASE_15B_JOBS_REPORT.md` — This report.
- **Modified:**
  - `backend/job_sources.py` — Added Greenhouse adapter, URL canonicalization, HTML unescaping, work mode inference, and structured `JobProviderError` handling.
  - `backend/opportunities.py` — Added India city alias normalization, `remote_eligibility`, `graduate` stage, `expired`/`withdrawn` status handling, `recommended_prep`, and `explanation`.
  - `backend/routes/jobs.py` — Added `live_status` (`last_refreshed`, `stale`), `remote_scope` and `include_closed` filters, alias-aware location filtering, and structured provider error responses.
  - `src/api.ts` — Extended `Job`, `JobMatch`, `JobPreferences`, and `LiveStatus` TypeScript types.
  - `src/pages/Jobs.tsx` — Integrated freshness bar, eligibility strip, score breakdown, preparation activities, and new filters.
  - `.env.example` — Documented `JOBS_PROVIDER=greenhouse`, `JOBS_GREENHOUSE_BOARD`, and `JOBS_GREENHOUSE_COMPANY`.

---

## 3. Provider Configuration Instructions

All live providers are **disabled by default** (`JOBS_PROVIDER` unset). To enable one in `.env`:

- **Greenhouse (no API key or paid subscription required):**
  ```env
  JOBS_PROVIDER=greenhouse
  JOBS_GREENHOUSE_BOARD=<employer-board-token>
  JOBS_GREENHOUSE_COMPANY=<Employer Display Name>
  JOBS_TTL_HOURS=6
  ```
- **Adzuna:** `JOBS_PROVIDER=adzuna`, `JOBS_APP_ID=...`, `JOBS_API_KEY=...`, `JOBS_COUNTRY=in`
- **JSearch (RapidAPI):** `JOBS_PROVIDER=jsearch`, `JOBS_API_KEY=...`, `JOBS_COUNTRY=in`
- **Jooble:** `JOBS_PROVIDER=jooble`, `JOBS_API_KEY=...`

---

## 4. Free vs. Credential-Dependent Functionality

- **100% Free & Offline:** Curated sample dataset, manual job import & requirement parsing, evidence-based matching, eligibility checks, preparation recommendations, save/unsave, and application tracker.
- **Free, Unauthenticated Network (Employer-Approved):** Greenhouse Job Board adapter (requires only an employer-approved board token, no API key or subscription).
- **Credential-Dependent:** Adzuna, JSearch, and Jooble require operator-supplied API credentials and compliance with each provider's terms and quotas.

---

## 5. Real vs. Mocked Testing Results

- **Live provider requests:** None executed (per Phase 15B restriction: no live provider requests until approved).
- **Mocked provider tests (`backend/test_phase15b.py`):** All 6 tests passed using synthetic fixtures and mocked `httpx.get` responses, covering default-disabled state, Greenhouse parsing & attribution, malformed link rejection, `Bengaluru`/`Bangalore` normalization & deduplication, India remote eligibility, HTTP 429 quota exhaustion, `ReadTimeout` (504), invalid JSON (502), cache preservation on failure, expiry suppression, preparation recommendations, and tracker persistence.

---

## 6. Regression Results

| Gate | Result |
| --- | --- |
| `npm.cmd run build` | Passed (`tsc --noEmit` + Vite, 2,253 modules transformed) |
| `pytest -p no:cacheprovider -q -rs` | `251 passed, 2 skipped, 12 subtests passed in 21.16s` (2 skips are optional private-PDF tests) |
| `python -m backend.acceptance` | Passed |
| `python -m backend.acceptance_v2` | Passed |
| `python -m backend.acceptance_v3` | Passed |
| `python -m backend.evaluate` | Passed (Precision 1.0, Recall 1.0, F1 1.0 on 18 profiles; Structure 4/4; Requirements 4/4) |
| `python -m pip check` | Passed (`No broken requirements found.`) |
| `python -m backend.browser_smoke` | Passed (128 HTTP 200s, 1 expected anonymous 401, 0 transport failures, 0 page exceptions; Light & Dark contrast checks passed) |
| `git diff --check` | Passed (exit code 0) |

---

## 7. Screenshots

Captured via headless Chromium against the compiled production bundle:
- `local_tests/phase15b-screenshots/jobs-light-1280.png` (Light theme, 1280×900)
- `local_tests/phase15b-screenshots/jobs-dark-1280.png` (Dark theme, 1280×900)
- `local_tests/phase15b-screenshots/jobs-mobile-390.png` (Light theme, 390×844)
- Responsive overflow check (`scrollWidth <= innerWidth`) verified at `360px`, `390px`, `768px`, `1280px`, and `1440px`.

---

## 8. Known Limitations & Remaining Integration Requirements

- Live Greenhouse, Adzuna, JSearch, and Jooble endpoints were tested with mocked HTTP responses only; live network verification requires explicit operator approval and an employer-approved Greenhouse board token or provider key.
- Automatic closure detection for jobs removed from an external feed without an explicit `status` or past `deadline` is intentionally conservative (failed or partial refreshes never mark cached jobs closed).

---

## 9. Git Verification Outputs

```text
$ git branch --show-current
feature/phase-15-jobs

$ git status --short
 M .env.example
 M backend/job_sources.py
 M backend/opportunities.py
 M backend/routes/jobs.py
 M src/api.ts
 M src/pages/Jobs.tsx
?? backend/test_phase15b.py
?? src/jobs.css

$ git diff --stat
 .env.example             |   8 +-
 backend/job_sources.py   | 299 ++++++++++++++++++++++++++++++++++++++---------
 backend/opportunities.py | 219 ++++++++++++++++++++++++++++++----
 backend/routes/jobs.py   |  42 +++++--
 src/api.ts               |  23 +++-
 src/pages/Jobs.tsx       | 170 +++++++++++++++++++++------
 6 files changed, 639 insertions(+), 122 deletions(-)

$ git diff --check
(exited with code 0; no whitespace errors)
```
