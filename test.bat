@echo off
setlocal
if not exist ".venv\Scripts\pytest.exe" (
    echo [ERROR] pytest not found in .venv. Run setup.bat first.
    exit /b 1
)
.\.venv\Scripts\pytest.exe -v
exit /b %errorlevel%
