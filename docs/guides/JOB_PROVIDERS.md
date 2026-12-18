# Job Provider Setup Guide (Phase 15E.1)

PlacementPilot runs **offline by default** using 47 curated Indian placement sample opportunities and any opportunities you manually import. You can optionally enable live job discovery with **zero payment and no credit card** using public employer ATS boards, or connect free-tier aggregator keys.

---

## 1. Zero-Key Public Employer Boards (Recommended, Free, No Credit Card)

Greenhouse, Lever, and Ashby expose official public read-only `GET` job-board APIs for employers who publish their boards publicly. No account, API key, or credit card is required.

### Option A: Single Provider (Ashby / Greenhouse / Lever)
Set these environment variables (or add them to `.env` locally — never commit `.env`):

```ini
# Ashby example (e.g. AiPrise)
JOBS_PROVIDER=ashby
JOBS_ASHBY_BOARDS=aiprise
JOBS_TTL_HOURS=6
```

```ini
# Greenhouse example (comma-separated board tokens)
JOBS_PROVIDER=greenhouse
JOBS_GREENHOUSE_BOARD=databricks
JOBS_TTL_HOURS=6
```

```ini
# Lever example (comma-separated company slugs)
JOBS_PROVIDER=lever
JOBS_LEVER_BOARDS=company-slug
JOBS_TTL_HOURS=6
```

### Option B: Multiple Providers & Multiple Boards Simultaneously
```ini
JOBS_PROVIDER=greenhouse,ashby,lever
JOBS_GREENHOUSE_BOARDS=databricks
JOBS_ASHBY_BOARDS=aiprise
JOBS_LEVER_BOARDS=company-slug
JOBS_TTL_HOURS=6
```

> **Note on attribution & permissions:** Always verify that each configured employer board permits your intended local display, and keep the employer's official application URL (`apply_url`) intact.

---

## 2. Optional Credential-Based Aggregators (Free Evaluation Tiers)

| Provider | Free Tier & Card Requirement | Required Variables | Official Portal |
|---|---|---|---|
| **Adzuna** | Free evaluation tier; no credit card required; India (`in`) supported | `JOBS_PROVIDER=adzuna`, `JOBS_COUNTRY=in`, `JOBS_APP_ID=...`, `JOBS_API_KEY=...` | https://developer.adzuna.com/ |
| **JSearch (RapidAPI)** | 200 requests/month free; no credit card required | `JOBS_PROVIDER=jsearch`, `JOBS_COUNTRY=in`, `JOBS_API_KEY=...` | https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch |
| **Jooble** | Free key via manual request form; country-specific key (`in.jooble.org` for India) | `JOBS_PROVIDER=jooble`, `JOBS_API_KEY=...` | https://jooble.org/api/about |

> **Security:** Provider keys are read server-side only and are never sent to the browser or committed to Git.

---

## 3. Launching PlacementPilot with Live Jobs

In PowerShell from `C:\Users\HP\Desktop\Placement Pilot\local_tests\phase15-integration`:

```powershell
$env:JOBS_PROVIDER = 'ashby'
$env:JOBS_ASHBY_BOARDS = 'aiprise'
& '.\Start Placement Pilot.cmd'
```

Open `http://127.0.0.1:8010`, sign in, navigate to **Matched jobs**, and click **Refresh live**.
