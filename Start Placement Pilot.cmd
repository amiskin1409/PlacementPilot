@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="ollama" (
  set "OPENAI_API_KEY="
  set "LLM_API_KEY="
  set "LLM_BASE_URL=http://127.0.0.1:11434/v1"
  set "LLM_MODEL=qwen2.5:1.5b"
)
.venv\Scripts\python.exe -c "import socket,sys; s=socket.socket(); sys.exit(int(s.connect_ex(('127.0.0.1',8010)) == 0))"
if errorlevel 1 (
  echo Port 8010 is already in use. Stop the existing PlacementPilot server before starting a new version.
  goto failed
)
call npm.cmd run build
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8010 in your browser. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m uvicorn backend.serve:app --host 127.0.0.1 --port 8010 --reload --reload-dir backend
if not errorlevel 1 exit /b 0
:failed
pause
exit /b 1
