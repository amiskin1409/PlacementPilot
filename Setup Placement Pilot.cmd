@echo off
setlocal
cd /d "%~dp0"
echo === PlacementPilot Setup ===

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python is not installed or not on PATH. Install Python 3.11+ and retry.
  pause
  exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js is not installed or not on PATH. Install Node.js 20+ and retry.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment in .venv...
  python -m venv .venv
  if errorlevel 1 goto failed
)

echo Installing Python dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

echo Installing Node dependencies...
call npm.cmd ci
if errorlevel 1 goto failed

echo Building frontend...
call npm.cmd run build
if errorlevel 1 goto failed

echo Initializing database and applying migrations...
".venv\Scripts\python.exe" -c "from backend import db; db.migrate()"
if errorlevel 1 goto failed

echo Verifying application health...
".venv\Scripts\python.exe" -c "from fastapi.testclient import TestClient; from backend import main; r=TestClient(main.app).get('/api/health'); assert r.status_code==200, r.text; print('Health check OK:', r.json())"
if errorlevel 1 goto failed

echo.
echo Setup complete! Run "Start Placement Pilot.cmd" to launch.
pause
exit /b 0

:failed
echo [ERROR] Setup failed. Review the messages above.
pause
exit /b 1
