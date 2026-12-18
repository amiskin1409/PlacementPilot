@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] .venv not found. Run "Setup Placement Pilot.cmd" first.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -c "import urllib.request, json; r=urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=2); tags=[m.get('name','') for m in json.loads(r.read()).get('models',[])]; print('Ollama models:', tags); assert any('qwen2.5:1.5b' in t for t in tags)" >nul 2>nul
if errorlevel 1 (
  echo [INFO] Local Ollama or qwen2.5:1.5b not detected at http://127.0.0.1:11434.
  echo [INFO] Falling back to offline rules-only mode.
  call "%~dp0Start Placement Pilot.cmd"
) else (
  echo [OK] Local Ollama with qwen2.5:1.5b detected. Launching with AI assistance...
  call "%~dp0Start Placement Pilot.cmd" ollama
)
