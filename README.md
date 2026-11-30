# CONGESTRA — Predictive Traffic Analytics

**Day 31 of the 90 Days – 90 Projects Challenge**

CONGESTRA is an urban traffic intelligence and congestion forecasting application built with **Streamlit**, **Scikit-learn**, **Folium / OpenStreetMap**, **Plotly**, and **SQLAlchemy**. It focuses on 15 road corridors across **Tirunelveli and Palayamkottai**, combining curved OpenStreetMap road visualization, chronologically validated ML forecasting, non-destructive what-if scenario simulation, and hourly/weekly trend analysis.

---

## Problem Statement & Motivation

Commuters and local mobility planners need an intuitive way to inspect road-level traffic bottlenecks, see hourly rush-hour patterns, and estimate short-term congestion without relying on paid traffic APIs or deciphering raw sensor tables.

## Objectives & Intended Users

- **Commuters & General Public**: Check road-level traffic conditions, rush-hour windows, and short-term congestion forecasts across Tirunelveli & Palayamkottai.
- **Portfolio & Engineering Evaluators**: Demonstrate end-to-end geospatial visualization, leak-free chronological ML pipelines, relational persistence, and automated Pytest verification.

## Key Features

1. **Overview Workstation**: Deep teal sidebar and light workspace with 4 dynamically calculated KPI cards (`Current Traffic`, `Congestion Hotspots`, `Peak Traffic Period`, `Model Performance`), interactive OpenStreetMap corridor map, selected-road congestion probability donut + recent/forecast trend, `Traffic Trends` (`Today | 7D | 30D`), 7×24 `Congestion Heatmap` (`24H | 7D | 30D`), and plain-English `Key Insights`.
2. **Traffic Map Explorer**: OpenStreetMap-backed Folium corridor map with curved road-following polylines (`data/demo/tirunelveli_osrm_routes.json`) color-coded by congestion severity (`Low`, `Moderate`, `High`, `Severe`), filterable by congestion level, road type, and locality.
3. **Forecast Lab & What-If Scenario Simulator**: Predicts `Low`, `Moderate`, `High`, or `Severe` congestion probabilities from corridor, hour, day of week, traffic volume, speed, and rainfall, plus a non-destructive simulator for testing `-20%` to `+30%` traffic surges, rain, and weekday/weekend shifts.
4. **Trend Analysis**: Hourly congestion curves, 7×24 Mon–Sun congestion heatmap, and Weekday vs. Weekend comparison.

## Screenshots

| Overview | Traffic Map |
| :---: | :---: |
| ![Overview](<img width="1024" height="649" alt="01_overview" src="https://github.com/user-attachments/assets/9e71345b-3c23-47fb-8d96-d09e7cd74ae5" />
) | ![Traffic Map](<img width="1024" height="576" alt="02_traffic_map" src="https://github.com/user-attachments/assets/3edaec8a-9392-4c51-bfb8-0b0e788ce5f8" />
) |

| Forecast Lab | Trend Analysis |
| :---: | :---: |
| ![Forecast Lab](<img width="1906" height="1053" alt="03_forecast_lab" src="https://github.com/user-attachments/assets/0fcad132-909d-4efb-9cc9-5d85aee3c222" />
) | ![Trend Analysis](<img width="1024" height="649" alt="04_trend_analysis" src="https://github.com/user-attachments/assets/0781dc6d-0ffb-4aa9-ade2-2e1f12311327" />
) |

## Architecture Overview

```
app.py (Streamlit Entrypoint)
 ├── components/       # Deep teal sidebar (Lucide SVGs), header, KPI cards, OpenStreetMap map, Plotly charts
 ├── pages/            # 4 navigation modules (Overview, Traffic Map, Forecast Lab, Trend Analysis)
 ├── services/         # Traffic analytics, prediction orchestration, hotspots, insights, scenarios, CSV/PDF reports
 ├── ml/               # Congestion Index labeling, leak-free features, chronological split, train/predict/explain
 ├── database/         # SQLAlchemy 9-table ORM (PostgreSQL primary + SQLite fallback) & transactional repository
 └── utils/            # Deterministic Tirunelveli–Palayamkottai generator (seed=42), OSRM curved routes, validators
```

## Technology Stack

- **Frontend & Visualization**: Streamlit, Custom CSS (`Inter`), Plotly, Folium, `streamlit-folium`
- **Machine Learning**: Scikit-learn (`RandomForestClassifier`, `HistGradientBoostingClassifier`, `LogisticRegression`), `joblib`
- **Geospatial**: OpenStreetMap standard tiles, OSRM curved `LineString` geometries, Shapely
- **Database**: SQLAlchemy 2.x (PostgreSQL primary, SQLite local fallback)
- **Reporting & Testing**: ReportLab (PDF), CSV export, Pytest

## Prerequisites

- **OS**: Windows 10 / 11 (or Linux/macOS with Python 3.11+)
- **Python**: 3.11 – 3.14
- **Optional**: PostgreSQL 14+ (defaults to local SQLite `congestra.db`)

## Step-by-Step Windows Installation & Quick Start

```powershell
cd "D:\90 days\90-days-90-projects-day-31-congestra"
.\setup.bat
.\run.bat
```

Open `http://localhost:8501` in your browser.

## Environment Variables (`.env.example`)

Copy `.env.example` to `.env` (handled automatically by `setup.bat`):
- `DATABASE_URL`: SQLAlchemy connection string (default `sqlite:///congestra.db`; PostgreSQL example: `postgresql+psycopg2://postgres:password@localhost:5432/congestra`)
- `CONGESTRA_DEFAULT_CITY`: Default display city (`Tirunelveli (Palayamkottai)`)
- `OPENWEATHER_API_KEY`: Optional API key (core application runs offline without external APIs)

## Dataset & ML Notes

- **Built-in Demonstration Dataset**: Reproducible synthetic traffic network (`seed=42`, 15 Tirunelveli–Palayamkottai corridors, 14 days at 15-minute intervals = 20,160 rows) with curved OpenStreetMap road geometry.
- **Leakage Prevention**: Chronological train/test split (`ml/preprocessing.py`) and past-only lagged/rolling features (`ml/feature_engineering.py`). Active `RandomForestClassifier` achieved `91.95%` accuracy (`0.6988` macro-F1) on the held-out chronological split.

## Testing Instructions

```powershell
.\test.bat
# Or:
.\.venv\Scripts\pytest.exe -v
```

All **12/12** unit and integration tests pass.

## Known Limitations

- Built-in traffic observations are synthetic demonstration data (`seed=42`), not live municipal sensor feeds.
- OpenStreetMap is used for map rendering and road geometry, not real-time traffic speeds.

## License

MIT License — see [LICENSE](LICENSE).
