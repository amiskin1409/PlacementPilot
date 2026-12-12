# Database design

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
