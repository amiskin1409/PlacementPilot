# Installation Guide

PlacementPilot runs locally on Windows, macOS, and Linux with zero paid services.

## 1. Prerequisites
- **Python 3.11+** (tested on Python 3.14)
- **Node.js 20+** and **npm**
- **Git**
- Optional: **Ollama** (`http://127.0.0.1:11434/v1`) with `qwen2.5:1.5b` for local AI assistance
- Optional: **Google Chrome** for headless browser smoke tests

## 2. Fresh Installation
```powershell
git clone <repository-url> placement-pilot
cd placement-pilot

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
npm.cmd run build
```

For running tests, also install test dependencies:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
```

## 3. Database Initialization
SQLite (`placement-local.db`) is used by default and initialized automatically on startup via `backend/db.py` (`db.migrate()`).

## 4. Launch Options
1. **Offline rules-only mode (default):**
   ```powershell
   & '.\Start Placement Pilot.cmd'
   ```
   Opens on `http://127.0.0.1:8010`.
2. **With local Ollama (`qwen2.5:1.5b`):**
   ```powershell
   & '.\Start Placement Pilot.cmd' ollama
   ```
3. **With live public employer job boards (zero API key):**
   ```powershell
   $env:JOBS_PROVIDER = 'greenhouse,ashby'
   $env:JOBS_GREENHOUSE_BOARDS = 'databricks'
   $env:JOBS_ASHBY_BOARDS = 'aiprise'
   & '.\Start Placement Pilot.cmd'
   ```
   See `JOB_PROVIDER_SETUP_GUIDE.md` for Lever, Adzuna, JSearch, and Jooble options.

## 5. Common Errors & Solutions
- **Port 8010 in use:** Stop any existing `Start Placement Pilot.cmd` terminal (`Ctrl+C`) or run `uvicorn backend.serve:app --port 8025`.
- **Ollama shows `Rules only`:** Ensure Ollama is running (`ollama serve`) and `qwen2.5:1.5b` is pulled (`ollama pull qwen2.5:1.5b`).
- **Windows paths with spaces:** Always quote paths in PowerShell (`& '.\Start Placement Pilot.cmd'`).
