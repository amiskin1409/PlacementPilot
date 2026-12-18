# Deployment Guide

## Hosted preview

For a private staging deployment, build the root Dockerfile and route HTTPS to port 8010.
Use a single application process and set these variables in the host's secret settings.

- `PLACEMENTPILOT_HOSTED=true` enables the landing page at /.
- `COOKIE_SECURE=true` requires a secure connection for the session cookie.
- `DATABASE_URL` must use the `postgresql+psycopg://` scheme. Use a dedicated staging database, provider TLS settings and a user with permission to run migrations. Back up existing data before upgrading.
- Leave `LLM_BASE_URL` empty for rules-only operation.

Local launches keep the app at /. Open /welcome.html to preview the landing page locally.
The sample runs entirely in the page. The workspace stores data on the server.
Feedback opens a public GitHub issue editor. Verify Issues is enabled before launch.

### Staging checks

1. Check /api/health returns HTTP 200 and ok=true. Check / shows the landing page and the three sample roles work on mobile and desktop.
2. Use Get started free with synthetic data. Sign out, use Sign in, and verify the workspace survives a restart. Verify a second account cannot see the first account's data.
3. Verify HTTPS redirection, secure cookies, proxy address handling, rate limits, data deletion and restore procedures. Review all local-only privacy wording and publish an accurate data policy before accepting real résumés.
4. To roll back, restore the last working image and its compatible database backup. Turning hosted mode off only changes routing and configuration checks. It does not restrict network access.


## Docker & Server Deployment

*Source: `DEPLOYMENT_GUIDE.md`*

This guide covers the checked local workflow and the configuration that ships with the repository. It is a deployment audit, not a claim that a public production deployment has been performed. The Windows/SQLite path is the one exercised by the Phase 12 verification run. The Docker/PostgreSQL path is provided but was not executed in this checkout.

## What is verified

- Windows local start through `Start Placement Pilot.cmd` (build client, serve API and client from one origin on `127.0.0.1:8010`).
- Fresh-install commands in the README using `requirements.lock.txt` and `npm ci`; the lock matches the checked environment, and an independent clean Windows environment passed the locked install and application startup.
- `GET /api/health` returns `ok: true` with the review format and feature versions.
- SQLite migrations run automatically at startup and are safe to re-run.
- The pytest suite, the three acceptance programs, the evaluation harness and the production client build.
- A headless Chrome smoke run against an isolated SQLite database.

Not verified here: hosted CI execution, HTTPS/TLS termination, reverse-proxy configuration, multi-worker session sharing, PostgreSQL at scale, and the Docker image build itself.

## Local (Windows, SQLite)

Double-click **Start Placement Pilot.cmd**. It rebuilds the client and starts uvicorn on port 8010. Open <http://127.0.0.1:8010>.

Manual equivalent:

```powershell
npm.cmd run build
.\.venv\Scripts\python.exe -m uvicorn backend.serve:app --host 127.0.0.1 --port 8010
```

Check the process with:

```powershell
Invoke-RestMethod http://127.0.0.1:8010/api/health
```

The default database is `placement-local.db` in the project folder. `DATABASE_URL` overrides it.

### Fresh installation

Install Python 3.14 and Node.js 24, then from the project folder:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
npm.cmd ci
& '.\Start Placement Pilot.cmd'
```

For tests run `.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt`. This includes the Starlette test client’s preferred httpx2 transport. The application uses httpx. The smoke test defaults to installed Chrome. To use Playwright Chromium, install it with the same Python interpreter and follow the browser-channel setting in CI.

### Safe restart and backup

Use the verified SQLite backup and owner-start procedure in [the final release audit](../FINAL_RELEASE_AUDIT.md#owner-backup-and-start). It checks the effective database path and backs up committed WAL contents before startup migrations.

## Configuration

Environment variables are read at process start (`.env` is loaded by `backend/db.py` when present). All are optional.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///placement-local.db` | SQLAlchemy URL. PostgreSQL example: `postgresql+psycopg://user:pass@host:5432/db`. |
| `COOKIE_SECURE` | `false` | Set to `true` behind HTTPS so the session cookie is `Secure`. |
| `OPENAI_API_KEY` / `LLM_API_KEY` | empty | Enables optional wording improvements. Without a key the deterministic review still runs. |
| `OPENAI_BASE_URL` / `LLM_BASE_URL` | OpenAI-compatible default | Any compatible endpoint. |
| `OPENAI_MODEL` / `LLM_MODEL` | `gpt-4o-mini` | Default model; per-task overrides exist (`LLM_MODEL_WORDING`, `LLM_MODEL_SUMMARY`, `LLM_MODEL_REQUIREMENTS`, `LLM_MODEL_INTERVIEW`, `LLM_MODEL_FEEDBACK`). |
| `JOBS_PROVIDER` | empty | `adzuna`, `jsearch` or `jooble`. Empty means the curated dataset only. |
| `JOBS_APP_ID`, `JOBS_API_KEY` | empty | Provider credentials. |
| `JOBS_COUNTRY`, `JOBS_TTL_HOURS` | `in`, `6` | Live job query and cache settings. |
| `INTERVIEW_PLATFORM_URL` | `https://www.incruit.online/` | Partner interview deep link. |
| `PLACEMENT_TEST_DATABASE_URL` | temporary SQLite | Test database override for acceptance suites. |
| `BROWSER_CHANNEL` | empty/auto | Playwright channel for the Chrome smoke test. |

Keep real keys out of the repository. `.env.example` documents the names without values.

## Container (PostgreSQL)

A multi-stage `Dockerfile` compiles the client with Node and serves it with FastAPI/Python. `compose.yaml` defines an `app` service and a `postgres:17` `db` service with a named volume.

```powershell
docker compose up --build
```

The app is published on `127.0.0.1:8010` only. The compose file sets `DATABASE_URL` for the container network and `COOKIE_SECURE=false` for local HTTP. The image runs `backend.serve:app` on `0.0.0.0:8010` and defines a health check against `/api/health`.

Adjust the compose credentials before any shared deployment. The Docker path has not been executed in this checkout; build it and confirm `/api/health`, sign-in, upload and export before relying on it.

## CI

`.github/workflows/verify.yml` runs on push and pull request with Python 3.14 and Node 24:

1. install `requirements.lock.txt` and `requirements-test.txt`
2. `npm ci`
3. `npm run build`
4. `pytest`
5. install Chromium and run `backend.browser_smoke`
6. run `backend.acceptance`, `acceptance_v2`, `acceptance_v3`
7. run `backend.evaluate`

The same commands run locally. Hosted execution, caching and platform differences are outside this checkout.

## Production checklist

Public deployment needs work that is deliberately out of scope here:

- TLS termination and `COOKIE_SECURE=true`.
- A reverse proxy that forwards the original host/protocol and sets sensible body-size and timeout limits.
- Secret management for AI/job keys and database credentials.
- A shared session/auth strategy before running multiple API workers; the current SQLite path is intended for a local single-user workspace.
- Authentication abuse controls (rate limiting/lockout) sized for the expected audience.
- PostgreSQL backups, migration rollout checks and log collection.
- A privacy review for the résumé text and any optional external AI or job provider.

Do not describe the app as production-hardened or fully accessible until those items are implemented and tested.

## Troubleshooting

- **Port 8010 in use.** Stop the existing PlacementPilot terminal first. `Start Placement Pilot.cmd` refuses to start when the port is occupied.
- **Blank page after a pull.** Re-run `npm.cmd run build`; the server serves the compiled `dist` folder.
- **`/api/health` fails.** Check the uvicorn terminal for a migration or import error. Confirm the virtual environment is the project `.venv`.
- **SQLite is locked.** Stop the app, confirm no second server is running, then restart. Back up the database and WAL/SHM files first.
- **Tests write to unexpected data.** The acceptance suites use a temporary database; set `PLACEMENT_TEST_DATABASE_URL` to another dedicated database if needed.

## Deployment Quick Reference

*Source: `guides/DEPLOYMENT_GUIDE.md`*

## 1. Deployment Modes
- **Local Laptop (Recommended & Fully Verified):** Run `Setup Placement Pilot.cmd` once, then `Start Placement Pilot.cmd` (or `Start Placement Pilot AI.cmd` for local Ollama). Serves `dist/` and `/api/*` from `http://127.0.0.1:8010` using SQLite (`placement-local.db`).
- **Private LAN / College Lab Demonstration:** Bind `--host 0.0.0.0 --port 8010` behind a trusted campus LAN or reverse proxy. Keep `COOKIE_SECURE=false` only on `http://127.0.0.1` / `localhost`; enable HTTPS + `COOKIE_SECURE=true` on any non-localhost hostname.
- **Containerized Deployment (Configuration Prepared, Runtime Unverified):** `Dockerfile` (multi-stage Node 24 + Python 3.14 slim with non-root `appuser` and `/api/health` check) and `compose.yaml` (PostgreSQL 17 + app) are provided. *Note: Docker is not installed on the current verification machine, so container runtime execution remains unverified.*
- **Cloud-Hosted Demonstration (Not Deployed):** A cloud backend **cannot** reach a student's `http://127.0.0.1:11434` Ollama instance; cloud deployments run in deterministic rules-only mode (or require an operator-hosted LLM endpoint). Never expose local Ollama publicly without authentication.

## 2. Recommended Zero-Cost Architecture (If Hosting Online)
- **Frontend + Backend (Single Service):** Render Free Web Service (`uvicorn backend.serve:app --host 0.0.0.0 --port $PORT`) OR **Frontend on Cloudflare Pages** + **Backend on Render**.
- **Persistent PostgreSQL:** **Neon Free Tier** (1 GB storage, 100 CU-hours/month, no 30-day expiry) instead of Render's 30-day expiring free Postgres.
- **Important Caveats:** Render free web services spin down after 15 min idle (~50s cold start). Ephemeral container filesystems lose SQLite files on restart — always use PostgreSQL for cloud hosting.

## Hosting Comparison

*Source: `guides/HOSTING_COMPARISON.md`*

| Service | Role | Free Allowance | Card Required? | Key Limitations | Suitability for PlacementPilot |
|---|---|---|---|---|---|
| **Local Windows / Laptop** | Full Stack + SQLite + Ollama | Unlimited | No | Single-machine | **Best** (100% verified, supports local AI) |
| **Cloudflare Pages** | React Static Frontend | Unlimited bandwidth, 500 builds/mo | No | Static assets + 100k Workers req/day (10 ms CPU) | **High** for `dist/` frontend |
| **Vercel (Hobby)** | Static / Serverless | 100 GB bandwidth/mo, 1M req/mo | No | **Non-commercial personal use only**; Python serverless timeouts | **Moderate** (frontend only) |
| **Render (Free Web Service)** | FastAPI Backend | 750 instance hrs/mo | No | **Sleeps after 15 min idle** (~50s cold start); ephemeral disk | **Good** for low-traffic student demo with external DB |
| **Render (Free PostgreSQL)** | Database | 1 GB storage | No | **Expires after 30 days** (+14-day grace before deletion) | **Poor** for long-term persistence |
| **Neon (Free Tier)** | Serverless PostgreSQL | 1 GB storage, 100 CU-hrs/mo, 5 GB egress | No | Scales to zero after 5 min idle | **Best** zero-cost persistent cloud DB |

## Database Deployment

*Source: `guides/DATABASE_DEPLOYMENT_GUIDE.md`*

## 1. SQLite (Default, Fully Verified)
- Location: `placement-local.db` (or `DATABASE_URL=sqlite:///path/to/db.sqlite`).
- Foreign keys enabled via `PRAGMA foreign_keys = ON` (`backend/db.py`).
- Migrations (`backend/migrations/001_*.sql` through `015_resume_versions.sql`) run idempotently inside `BEGIN IMMEDIATE` transactions.

## 2. PostgreSQL Compatibility (Code-Inspected, Runtime Unverified Locally)
- `requirements.txt` includes `psycopg[binary]`.
- `backend/db.py` uses `pg_advisory_xact_lock(1479625081)` during `db.migrate()` on PostgreSQL.
- `compose.yaml` configures `postgres:17` with persistent `placement_data` volume.
- **Honest Verification Note:** PostgreSQL is not installed on the verification machine, so runtime PostgreSQL migration execution was not performed locally; all SQLite migrations (`001`–`015`) passed runtime verification.
