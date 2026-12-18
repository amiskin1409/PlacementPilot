# Release File Inventory (M19.1)

## Included Release Files
- **Frontend:** `index.html`, `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.js`, `public/**/*`, `src/**/*`
- **Backend:** `backend/*.py`, `backend/routes/*.py`, `backend/migrations/*.sql`, `backend/data/*`, `backend/fixtures/*`, `backend/windows_ocr.ps1`
- **Configuration & Dependencies:** `.env.example`, `.gitignore`, `.dockerignore`, `Dockerfile`, `compose.yaml`, `requirements.txt`, `requirements-test.txt`, `requirements.lock.txt`
- **Windows Launchers:** `Setup Placement Pilot.cmd`, `Start Placement Pilot.cmd`, `Start Placement Pilot AI.cmd`, `Check Placement Pilot.cmd`
- **Documentation & Demo Assets:** `README.md`, `INSTALLATION_GUIDE.md`, `USER_GUIDE.md`, `AI_SETUP_GUIDE.md`, `JOB_PROVIDER_SETUP_GUIDE.md`, `SYSTEM_ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `API_REFERENCE.md`, `TESTING_GUIDE.md`, `PROJECT_FEATURE_MATRIX.md`, `COLLEGE_DEMO_GUIDE.md`, `DESIGN_SYSTEM.md`, `docs/*`, `docs/demo/*`, `docs/academic/*`

## Excluded (Never Packaged or Committed)
- `.git/`, `.venv/`, `node_modules/`, `dist/`, `__pycache__/`, `.pytest_cache/`
- `.env` and any secrets/API keys
- `placement-local.db`, `*.db`, `*.sqlite*`, `*.db-wal`, `*.db-shm`
- `local_tests/` (development verification artifacts)
- Pre-existing unrelated untracked scratch files (`FINAL_CLEAN_RELEASE_REPORT.md`, `OVERNIGHT_PROGRESS.md`, `css_changes.txt`)
