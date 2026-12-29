@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python was not found. Opening the offline interface.
  start "" "%~dp0index.html"
  pause
  exit /b
)
echo Open http://127.0.0.1:8765 in your browser after the server starts.
python server.py
pause
