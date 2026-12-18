# Testing Guide

Run all verification commands against an isolated synthetic SQLite database (`DATABASE_URL=sqlite:///...`) so `placement-local.db` is never touched:

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHON_DOTENV_DISABLED = '1'
$env:DATABASE_URL = 'sqlite:///local_tests/test-run.db'
npm.cmd run build
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs
.\.venv\Scripts\python.exe -m backend.acceptance
.\.venv\Scripts\python.exe -m backend.acceptance_v2
.\.venv\Scripts\python.exe -m backend.acceptance_v3
.\.venv\Scripts\python.exe -m backend.evaluate
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m backend.browser_smoke
.\.venv\Scripts\python.exe -m backend.ollama_api_smoke
.\.venv\Scripts\python.exe -m backend.ollama_ui_smoke
git diff --check
```
