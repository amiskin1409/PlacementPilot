# Running and deployment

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
