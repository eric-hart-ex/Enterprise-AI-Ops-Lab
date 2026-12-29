@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python 3.10+ is required. Install Python and add it to PATH.
  pause
  exit /b 1
)
set "AI_PROVIDER=ollama"
set "AI_MODEL=qwen3.5:4b"
set "AI_TIMEOUT=600"
set "AI_API_KEY="
set "PORT=8765"
echo Keep Ollama running in the background.
echo Open http://127.0.0.1:8765 in your browser.
python server.py
pause
