@echo off
setlocal
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "PY=%BACKEND%\.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo Virtual environment not found at "%PY%".
    pause
    exit /b 1
)

powershell -NoProfile -Command "try { Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if %errorlevel%==0 (
    echo TiffinTrack server is already running. Opening browser...
    start "" "http://127.0.0.1:8000/"
    exit /b 0
)

echo Starting TiffinTrack server...
start "TiffinTrack Server" /D "%BACKEND%" "%PY%" -m uvicorn app.main:app --host 0.0.0.0 --port 8000

powershell -NoProfile -Command "for ($i = 0; $i -lt 20; $i++) { Start-Sleep -Milliseconds 500; try { Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 1 | Out-Null; exit 0 } catch {} }; exit 1"
if %errorlevel%==0 (
    start "" "http://127.0.0.1:8000/"
) else (
    echo Server took too long to respond. Check the "TiffinTrack Server" window.
    pause
)
