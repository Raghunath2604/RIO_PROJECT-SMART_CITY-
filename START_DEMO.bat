@echo off
title Fog-IDS Full Local Demo Server (12 Models + Phase-2)
cd /d "%~dp0"
echo ============================================================================
echo  FOG-IDS: ONE-CLICK LOCAL DEMO LAUNCHER
echo  Includes all 12 Phase-1 models (Binary/8-Class/34-Class), RandomForest,
echo  all 4 Phase-2 models, live psutil socket/fog simulation, enforced ACL API,
echo  and 10-tab web console (Working Flow + Fleet/MLOps + Phase-1/2 + APNG).
echo ============================================================================
echo.
python cli.py audit
if errorlevel 1 (
    echo.
    echo [ERROR] Audit failed. Verify Python environment and model files.
    pause
    exit /b 1
)
echo.
echo Starting FastAPI + 10-tab Web Console at http://127.0.0.1:8000 ...
echo Swagger OpenAPI Docs: http://127.0.0.1:8000/docs
echo Cloud Production URL: https://rio-project-smart-city.vercel.app
echo Press Ctrl+C in this window to stop the server.
echo.
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000"
python cli.py serve --host 127.0.0.1 --port 8000
pause
