@echo off
setlocal
cd /d "%~dp0"
call npm.cmd run build
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8010 in your browser. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m uvicorn backend.serve:app --host 127.0.0.1 --port 8010
if not errorlevel 1 exit /b 0
:failed
pause
exit /b 1
