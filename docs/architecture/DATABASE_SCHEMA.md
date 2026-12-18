# Database Schema & Design

## Database Design

*Source: `DATABASE_DESIGN.md`*

Ordered SQL migrations live in backend/migrations. The migrations table records applied filenames. Migration 005 adds interview_focus, keyed by student, role and skill. It stores practice topics without answer text. SQLite connections enforce foreign keys. Migrations take a write lock and group DDL with the ledger update in one transaction. PostgreSQL migrations acquire a transaction-scoped advisory lock. An existing database is opened in place during normal startup.

| Tables | Purpose |
|---|---|
| students, sessions | Accounts, password hashes, saved master profile, hashed session tokens and expiry |
| analyses | User-owned target and résumé snapshot plus revision |
| analysis_reviews | Cached review per analysis revision |
| roadmaps, attempts | Study steps and server-timed practice attempts |
| saved_jobs, applications | Saved listing relationships and tracked applications |
| imported_jobs | Licensed listing cache |
| interview_sessions | Interview history scoped to a student |

Account deletion requires an authenticated session and the current password. Dependent private rows are deleted before the account in one transaction. Shared catalogue records and imported job listings are independent of account ownership. Backups have their own retention lifecycle.

## Schema Reference

*Source: `guides/DATABASE_SCHEMA.md`*

PlacementPilot stores all student workspaces, analyses, roadmaps, practice attempts, interviews, jobs, and applications in SQLite (`placement-local.db`) managed by `backend/db.py`.

```mermaid
erDiagram
  students ||--o{ sessions : "has"
  students ||--o{ analyses : "owns"
  students ||--o{ opportunities : "imports"
  students ||--o{ saved_jobs : "saves"
  students ||--o{ applications : "tracks"
  students ||--o{ attempts : "submits"
  students ||--o{ interview_sessions : "schedules"
  analyses ||--o{ analysis_reviews : "caches"
  analyses ||--o{ roadmaps : "generates"
  analyses ||--o{ approved_exports : "exports"
  applications ||--o{ application_events : "logs"
```

Key tables: `students`, `sessions`, `analyses`, `analysis_reviews`, `approved_exports`, `roadmaps`, `preparation_preferences`, `preparation_tasks`, `attempts`, `interview_sessions`, `interview_focus`, `opportunities`, `imported_jobs`, `saved_jobs`, `job_preferences`, `applications`, `application_events`.

See `docs/DATABASE_DESIGN.md` for column-level details.
