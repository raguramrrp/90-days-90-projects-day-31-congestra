# CONGESTRA Datasets & Schema

## 1. Reproducible Demo Dataset (`chennai_demo_traffic.csv`)
- **Source**: CONGESTRA deterministic generator (`utils/data_loader.py`, `seed=42`)
- **Label**: `DEMO / SYNTHETIC DATA` (never presented as live sensor telemetry)
- **Coverage**: 15 Chennai road corridors, 14 days at 15-minute intervals (20,160 rows)
- **Assumptions**:
  - Diurnal rush-hour peaks at 9:00 AM and 6:00 PM (evening ~18% stronger)
  - Weekends have ~22% lower demand than weekdays
  - Simulated rainfall events (>0.5 mm) correlate with ~14% lower speeds

## 2. Public Benchmark Adapter (METR-LA / PEMS-BAY CSV)
- Supports long-format sensor CSVs (`timestamp`, `sensor_id`, `speed` in `km/h` or `mph`, optional `volume`).
- When weather columns are absent, weather-dependent features and UI weather pills are automatically disabled.
