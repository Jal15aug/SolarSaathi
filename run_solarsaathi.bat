@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ================================================================
echo   SolarSaathi 2.1 - Startup Checks (FastAPI + React/Vite)
echo ================================================================

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment missing at .venv\Scripts\python.exe
    echo         Create it with:
    echo           python -m venv .venv
    echo           .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist "models\best_model.joblib" (
    echo [ERROR] Trained model missing at models\best_model.joblib
    echo         Run: .venv\Scripts\python.exe scripts\finalize_v3_blend.py
    pause
    exit /b 1
)

if not exist "models\model_metrics.json" (
    echo [ERROR] Model metrics missing at models\model_metrics.json
    pause
    exit /b 1
)

if exist "%cd%\tools\node\node.exe" (
    set "PATH=%cd%\tools\node;%PATH%"
)

where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js not found on PATH or in tools\node\.
    echo         Install Node.js LTS from https://nodejs.org/ and retry.
    pause
    exit /b 1
)

if not exist "solarsaathi\frontend\node_modules" (
    echo [ERROR] Frontend dependencies missing.
    echo         Run: cd solarsaathi\frontend ^&^& npm install
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, pandas, sklearn, joblib" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Backend Python packages missing in .venv.
    echo         Run: .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

echo [OK] Environment checks passed. Starting FastAPI (:8000) and React (:5173)...
start "SolarSaathi API (:8000)" cmd /k ""%cd%\.venv\Scripts\python.exe" -m uvicorn solarsaathi.backend.main:app --host 127.0.0.1 --port 8000"

set "API_READY=0"
for /L %%i in (1,1,15) do (
    ".venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)" >nul 2>nul
    if not errorlevel 1 (
        set "API_READY=1"
        goto :api_ok
    )
    timeout /t 1 >nul
)

:api_ok
if "%API_READY%"=="0" (
    echo [WARN] Backend did not answer /api/health within 15s. Check the "SolarSaathi API" window for errors.
) else (
    echo [OK] FastAPI backend is healthy at http://127.0.0.1:8000
)

start "SolarSaathi UI (:5173)" cmd /k "cd /d "%cd%\solarsaathi\frontend" && npm run dev -- --host 127.0.0.1 --port 5173"
timeout /t 3 >nul
start http://localhost:5173
echo [OK] Open http://localhost:5173 in your browser. Close the two terminal windows to stop.
