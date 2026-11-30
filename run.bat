@echo off
setlocal
echo Starting CONGESTRA - Predictive Traffic Analytics...

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Please run setup.bat first.
    pause
    exit /b 1
)

echo Dashboard URL: http://localhost:8501
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] CONGESTRA exited with an error. Check output above.
    pause
    exit /b 1
)
endlocal
