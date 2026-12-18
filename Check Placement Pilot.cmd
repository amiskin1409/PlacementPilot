@echo off
setlocal
cd /d "%~dp0"
echo === PlacementPilot Diagnostics ===
python --version 2>nul || echo Python: NOT FOUND
node --version 2>nul || echo Node.js: NOT FOUND
call npm.cmd --version 2>nul || echo npm: NOT FOUND

if exist ".venv\Scripts\python.exe" (
  echo Virtual environment: OK (.venv)
  ".venv\Scripts\python.exe" -m pip check
) else (
  echo Virtual environment: MISSING (.venv)
)

if exist "dist\index.html" (
  echo Frontend build: OK (dist\index.html)
) else (
  echo Frontend build: MISSING (run npm run build)
)

if exist "placement-local.db" (
  echo Local database: PRESENT (placement-local.db)
) else (
  echo Local database: NOT YET CREATED (will initialize on first run)
)

".venv\Scripts\python.exe" -c "import socket; s=socket.socket(); busy=(s.connect_ex(('127.0.0.1',8010))==0); s.close(); print('Port 8010:', 'IN USE' if busy else 'AVAILABLE')" 2>nul
".venv\Scripts\python.exe" -c "import urllib.request, json; r=urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=2); tags=[m.get('name','') for m in json.loads(r.read()).get('models',[])]; print('Ollama:', 'READY', tags)" 2>nul || echo Ollama: UNAVAILABLE (offline rules mode will be used)
".venv\Scripts\python.exe" -c "from backend import job_sources; s=job_sources.status(); print('Jobs provider:', s['provider'] or 'offline-curated', 'enabled=', s['enabled'])" 2>nul
pause
