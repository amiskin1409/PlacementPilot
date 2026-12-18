# Production Configuration Checklist

All secrets remain server-side environment variables (never in `src/` or `dist/`).

```ini
# Database (use PostgreSQL in cloud/multi-user deployments)
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME

# Security
COOKIE_SECURE=true
PYTHONUTF8=1

# Optional Job Providers (disabled by default)
JOBS_PROVIDER=greenhouse,ashby
JOBS_GREENHOUSE_BOARDS=databricks
JOBS_ASHBY_BOARDS=aiprise
JOBS_COUNTRY=in
JOBS_TTL_HOURS=6

# Optional AI (disabled by default in cloud; local-only via 127.0.0.1)
# LLM_BASE_URL=
# LLM_MODEL=
```

## Notes
- `backend/main.py` enforces same-origin `sec-fetch-site != cross-site` protection, `APIBodyLimit`, `Cache-Control: no-store`, and HTTP-only `SameSite=strict` session cookies (`pp_session`).
- `GET /api/health` returns `200 OK` (`{"ok": true, ...}`) for load-balancer and container health checks.
