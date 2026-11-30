@echo off
setlocal enabledelayedexpansion
echo ============================================
echo   CONGESTRA - Predictive Traffic Analytics
echo   Windows Setup
echo ============================================

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not on PATH. Install Python 3.11+ and retry.
    exit /b 1
)

python --version

if not exist ".venv" (
    echo [1/4] Creating virtual environment .venv...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create .venv
        exit /b 1
    )
) else (
    echo [1/4] Using existing .venv
)

echo [2/4] Installing dependencies from requirements.txt...
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Dependency installation failed.
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        echo [3/4] Creating .env from .env.example...
        copy .env.example .env >nul
    )
) else (
    echo [3/4] Existing .env preserved.
)

echo [4/4] Initializing database and baseline ML models...
.\.venv\Scripts\python.exe -c "from services.traffic_service import ensure_app_initialized; ensure_app_initialized(); print('Initialization complete.')"
if %errorlevel% neq 0 (
    echo [ERROR] Initialization failed.
    exit /b 1
)

echo.
echo [SUCCESS] CONGESTRA setup complete! Run run.bat to start the dashboard.
endlocal
