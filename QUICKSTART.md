# CONGESTRA — Quick Start Guide (Windows)

## Option A: One-Click Batch Scripts
```powershell
.\setup.bat
.\run.bat
```

## Option B: Manual PowerShell Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from services.traffic_service import ensure_app_initialized; ensure_app_initialized()"
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Run Tests
```powershell
.\test.bat
```
