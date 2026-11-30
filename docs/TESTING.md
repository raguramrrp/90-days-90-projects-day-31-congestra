# Testing Guide

Run the automated test suite on Windows:

```powershell
.\test.bat
```

## Test Coverage
- `tests/test_preprocessing.py`: Congestion index bounds, threshold mapping, chronological split leakage check, unseen category handling.
- `tests/test_feature_engineering.py`: Target-leakage exclusion, missing weather handling, horizon resolution validation.
- `tests/test_predictions.py`: End-to-end training of Random Forest, HistGradientBoosting, and Logistic Regression baseline, probability sum checks, and local explanations.
- `tests/test_data_validation.py`: Duplicate removal, invalid speed/coordinate/timestamp rejection, METR-LA/PEMS-BAY `mph` adapter.
- `tests/test_hotspots.py`: Hotspot ranking and traceable insight generation.
- `tests/test_reports.py`: CSV and ReportLab PDF generation.
- `tests/test_database.py`: All 9 SQLAlchemy tables, transactional bulk import, and prediction persistence.
