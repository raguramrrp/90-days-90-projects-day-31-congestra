"""Reproducible demo dataset generator and public traffic dataset adapters."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd

from config.settings import DEMO_DATA_DIR
from ml.congestion_labels import apply_congestion_labels


DEMO_DATASET_NAME = "Tirunelveli – Palayamkottai Demo Network (Synthetic)"
DEMO_CSV_PATH = DEMO_DATA_DIR / "tirunelveli_palayamkottai_demo_traffic.csv"

DATASET_CATALOG: list[dict[str, str]] = [
    {
        "name": DEMO_DATASET_NAME,
        "source": "CONGESTRA Reproducible Generator (seed=42)",
        "license": "MIT (Synthetic Demonstration Data)",
        "fields": "segment_code, road_name, area_name, city, road_category, observed_at, traffic_volume, average_speed_kmh, free_flow_speed_kmh, rainfall_mm, weather_condition, temperature_c",
        "coverage": "14 days at 15-minute resolution (15 Tirunelveli–Palayamkottai corridors, 20,160 rows)",
        "limitations": "DEMO / SYNTHETIC DATA. Models realistic diurnal, weekday/weekend, and rainfall patterns, but does NOT represent live city sensor feeds.",
    },
    {
        "name": "METR-LA / PEMS-BAY CSV Adapter",
        "source": "Caltrans PeMS / LA Metro (User-supplied CSV)",
        "license": "Public Research Benchmark (check upstream terms)",
        "fields": "timestamp/observed_at, sensor_id/segment_code, speed (mph or km/h), optional volume",
        "coverage": "User-provided time range",
        "limitations": "Public benchmark datasets often lack weather measurements and exact lane counts; weather-dependent features are automatically disabled when absent.",
    },
]


CHENNAI_SEGMENTS: list[dict[str, Any]] = [
    {
        "segment_code": "TNV-HGR-01",
        "road_name": "High Ground Road",
        "area_name": "Palayamkottai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Arterial",
        "free_flow_speed_kmh": 50.0,
        "lanes": 4,
        "length_km": 2.4,
        "base_demand": 0.92,
        "coords": [[8.7185, 77.7445], [8.7155, 77.7488], [8.7128, 77.7532]],
    },
    {
        "segment_code": "TNV-TRV-02",
        "road_name": "Trivandrum Road",
        "area_name": "Palayamkottai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Arterial",
        "free_flow_speed_kmh": 55.0,
        "lanes": 4,
        "length_km": 2.8,
        "base_demand": 0.94,
        "coords": [[8.7220, 77.7520], [8.7165, 77.7545], [8.7105, 77.7570]],
    },
    {
        "segment_code": "TNV-VNR-03",
        "road_name": "Vannarpettai Junction Link",
        "area_name": "Vannarpettai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Urban Corridor",
        "free_flow_speed_kmh": 45.0,
        "lanes": 4,
        "length_km": 1.9,
        "base_demand": 0.96,
        "coords": [[8.7278, 77.7355], [8.7252, 77.7408], [8.7228, 77.7462]],
    },
    {
        "segment_code": "TNV-STH-04",
        "road_name": "South Bypass Road",
        "area_name": "Palayamkottai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Highway",
        "free_flow_speed_kmh": 65.0,
        "lanes": 4,
        "length_km": 3.6,
        "base_demand": 0.78,
        "coords": [[8.7025, 77.7340], [8.7010, 77.7465], [8.7032, 77.7590]],
    },
    {
        "segment_code": "TNV-NH44-05",
        "road_name": "NH-44 Tirunelveli Bypass",
        "area_name": "Melapalayam",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Expressway",
        "free_flow_speed_kmh": 75.0,
        "lanes": 6,
        "length_km": 4.2,
        "base_demand": 0.72,
        "coords": [[8.7360, 77.7110], [8.7215, 77.7165], [8.7070, 77.7210]],
    },
    {
        "segment_code": "TNV-JNC-06",
        "road_name": "Tirunelveli Junction – Town Road",
        "area_name": "Tirunelveli Junction",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Urban Corridor",
        "free_flow_speed_kmh": 45.0,
        "lanes": 4,
        "length_km": 2.2,
        "base_demand": 0.91,
        "coords": [[8.7295, 77.7085], [8.7282, 77.7020], [8.7265, 77.6948]],
    },
    {
        "segment_code": "TNV-SNK-07",
        "road_name": "Sankarankoil Road",
        "area_name": "Thachanallur",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Highway",
        "free_flow_speed_kmh": 60.0,
        "lanes": 4,
        "length_km": 3.0,
        "base_demand": 0.74,
        "coords": [[8.7380, 77.7180], [8.7465, 77.7160], [8.7550, 77.7145]],
    },
    {
        "segment_code": "TNV-MUR-08",
        "road_name": "Murugankurichi – VOC Ground Road",
        "area_name": "Palayamkottai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Collector",
        "free_flow_speed_kmh": 45.0,
        "lanes": 2,
        "length_km": 1.6,
        "base_demand": 0.85,
        "coords": [[8.7212, 77.7485], [8.7180, 77.7525], [8.7148, 77.7568]],
    },
    {
        "segment_code": "TNV-KTC-09",
        "road_name": "KTC Nagar Main Road",
        "area_name": "KTC Nagar",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Arterial",
        "free_flow_speed_kmh": 55.0,
        "lanes": 4,
        "length_km": 2.7,
        "base_demand": 0.68,
        "coords": [[8.7140, 77.7685], [8.7122, 77.7765], [8.7105, 77.7845]],
    },
    {
        "segment_code": "TNV-THM-10",
        "road_name": "Thamirabarani Sulochana Bridge",
        "area_name": "Vannarpettai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Urban Corridor",
        "free_flow_speed_kmh": 45.0,
        "lanes": 4,
        "length_km": 1.4,
        "base_demand": 0.90,
        "coords": [[8.7285, 77.7260], [8.7280, 77.7305], [8.7276, 77.7350]],
    },
    {
        "segment_code": "TNV-PER-11",
        "road_name": "Perumalpuram Main Road",
        "area_name": "Perumalpuram",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Collector",
        "free_flow_speed_kmh": 45.0,
        "lanes": 2,
        "length_km": 1.8,
        "base_demand": 0.66,
        "coords": [[8.7065, 77.7435], [8.7032, 77.7458], [8.6998, 77.7482]],
    },
    {
        "segment_code": "TNV-NGO-12",
        "road_name": "NGO Colony Link Road",
        "area_name": "NGO Colony",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Collector",
        "free_flow_speed_kmh": 45.0,
        "lanes": 2,
        "length_km": 1.7,
        "base_demand": 0.58,
        "coords": [[8.7010, 77.7510], [8.6965, 77.7528], [8.6920, 77.7545]],
    },
    {
        "segment_code": "TNV-MEL-13",
        "road_name": "Melapalayam Bazaar Road",
        "area_name": "Melapalayam",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Urban Corridor",
        "free_flow_speed_kmh": 40.0,
        "lanes": 2,
        "length_km": 1.5,
        "base_demand": 0.88,
        "coords": [[8.7115, 77.7250], [8.7082, 77.7285], [8.7048, 77.7320]],
    },
    {
        "segment_code": "TNV-SAM-14",
        "road_name": "Samathanapuram – Market Road",
        "area_name": "Palayamkottai",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Collector",
        "free_flow_speed_kmh": 45.0,
        "lanes": 2,
        "length_km": 1.5,
        "base_demand": 0.72,
        "coords": [[8.7168, 77.7585], [8.7138, 77.7615], [8.7108, 77.7645]],
    },
    {
        "segment_code": "TNV-MAH-15",
        "road_name": "Maharaja Nagar Main Road",
        "area_name": "Maharaja Nagar",
        "city": "Tirunelveli (Palayamkottai)",
        "road_category": "Arterial",
        "free_flow_speed_kmh": 50.0,
        "lanes": 4,
        "length_km": 2.1,
        "base_demand": 0.64,
        "coords": [[8.7072, 77.7575], [8.7045, 77.7625], [8.7018, 77.7675]],
    },
]


def build_segments_dataframe() -> pd.DataFrame:
    """Return the road segment metadata DataFrame with curved OSM GeoJSON LineStrings."""
    osrm_path = DEMO_DATA_DIR / "tirunelveli_osrm_routes.json"
    osrm_routes: dict[str, list[list[float]]] = {}
    if osrm_path.exists():
        import json

        osrm_routes = json.loads(osrm_path.read_text(encoding="utf-8"))

    rows = []
    for seg in CHENNAI_SEGMENTS:
        code = seg["segment_code"]
        coords = osrm_routes.get(code) or seg["coords"]
        geojson = {
            "type": "LineString",
            "coordinates": [[lon, lat] for lat, lon in coords],
        }
        rows.append(
            {
                "segment_code": seg["segment_code"],
                "road_name": seg["road_name"],
                "area_name": seg["area_name"],
                "city": seg["city"],
                "road_category": seg["road_category"],
                "free_flow_speed_kmh": seg["free_flow_speed_kmh"],
                "lanes": seg["lanes"],
                "length_km": seg["length_km"],
                "start_lat": coords[0][0],
                "start_lon": coords[0][1],
                "end_lat": coords[-1][0],
                "end_lon": coords[-1][1],
                "geometry_geojson": geojson,
            }
        )
    return pd.DataFrame(rows)


def generate_demo_traffic_data(
    days: int = 14,
    interval_minutes: int = 15,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate reproducible synthetic urban traffic data for demonstration.

    Assumptions (documented for transparency):
    - Fixed random seed ensures identical outputs across runs.
    - Diurnal curve peaks at 9:00 AM (morning) and 18:00 (evening, ~18% stronger).
    - Weekends experience ~22% lower traffic volume than weekdays.
    - Simulated rainfall events (~12% of intervals) reduce observed speed by ~14%.
    """
    rng = np.random.default_rng(seed)
    segments_df = build_segments_dataframe()

    end_ts = datetime(2026, 11, 30, 5, 15, tzinfo=timezone.utc)  # 10:45 IST
    steps = int((days * 24 * 60) / interval_minutes)
    timestamps = [end_ts - timedelta(minutes=interval_minutes * (steps - 1 - i)) for i in range(steps)]

    # City-wide weather profile per timestamp
    rain_events = np.zeros(steps, dtype=float)
    i = 0
    while i < steps:
        if rng.random() < 0.035:
            duration = int(rng.integers(4, 14))
            intensity = float(rng.uniform(2.5, 16.0))
            rain_events[i : min(i + duration, steps)] = intensity + rng.normal(0, 0.8, min(duration, steps - i))
            i += duration + 8
        else:
            i += 1
    rain_events = np.clip(rain_events, 0.0, 25.0)

    records: list[dict[str, Any]] = []
    for seg in CHENNAI_SEGMENTS:
        ff_speed = float(seg["free_flow_speed_kmh"])
        lanes = int(seg["lanes"])
        base_demand = float(seg["base_demand"])
        capacity = lanes * 450

        for idx, ts in enumerate(timestamps):
            # Convert UTC to IST (+5:30) for realistic local rush hours
            local_ts = ts + timedelta(hours=5, minutes=30)
            hour_float = local_ts.hour + local_ts.minute / 60.0
            is_weekend = local_ts.weekday() >= 5

            morning_peak = 0.42 * np.exp(-0.5 * ((hour_float - 9.0) / 1.4) ** 2)
            evening_peak = 0.62 * np.exp(-0.5 * ((hour_float - 18.0) / 1.6) ** 2)
            midday_base = 0.30 * np.exp(-0.5 * ((hour_float - 13.0) / 3.2) ** 2)
            night_floor = 0.12

            demand_ratio = base_demand * (night_floor + morning_peak + evening_peak + midday_base)
            if is_weekend:
                demand_ratio *= 0.78
            demand_ratio += float(rng.normal(0, 0.045))
            demand_ratio = float(np.clip(demand_ratio, 0.08, 1.15))

            rain_mm = float(round(rain_events[idx], 1))
            if rain_mm > 0.5:
                weather_cond = "Light Rain" if rain_mm < 7.0 else "Heavy Rain"
            elif 6 <= local_ts.hour <= 18:
                weather_cond = "Partly Cloudy"
            else:
                weather_cond = "Clear"

            temp_c = round(26.0 + 4.5 * np.sin((hour_float - 6.0) * np.pi / 12.0) - (1.8 if rain_mm > 0.5 else 0.0), 1)

            volume = int(max(30, round(capacity * demand_ratio * (interval_minutes / 60.0) * 1.1)))
            rain_penalty = 0.14 if rain_mm > 1.0 else 0.0
            speed_factor = np.clip(1.04 - 0.72 * (demand_ratio ** 1.25) - rain_penalty + rng.normal(0, 0.03), 0.14, 1.0)
            avg_speed = round(float(ff_speed * speed_factor), 1)

            records.append(
                {
                    "segment_code": seg["segment_code"],
                    "road_name": seg["road_name"],
                    "area_name": seg["area_name"],
                    "city": seg["city"],
                    "road_category": seg["road_category"],
                    "free_flow_speed_kmh": ff_speed,
                    "lanes": lanes,
                    "length_km": seg["length_km"],
                    "start_lat": seg["coords"][0][0],
                    "start_lon": seg["coords"][0][1],
                    "end_lat": seg["coords"][-1][0],
                    "end_lon": seg["coords"][-1][1],
                    "observed_at": ts.isoformat(),
                    "traffic_volume": volume,
                    "average_speed_kmh": avg_speed,
                    "rainfall_mm": rain_mm,
                    "weather_condition": weather_cond,
                    "temperature_c": temp_c,
                    "is_synthetic": True,
                }
            )

    traffic_df = pd.DataFrame(records)
    traffic_df = apply_congestion_labels(traffic_df)
    return segments_df, traffic_df


def ensure_demo_csv(force: bool = False) -> pd.DataFrame:
    """Create or load the downloadable demo CSV file."""
    if DEMO_CSV_PATH.exists() and not force:
        return pd.read_csv(DEMO_CSV_PATH)
    _, traffic_df = generate_demo_traffic_data()
    traffic_df.to_csv(DEMO_CSV_PATH, index=False)
    return traffic_df


def adapt_benchmark_csv(raw_df: pd.DataFrame, speed_unit: str = "kmh") -> pd.DataFrame:
    """Adapt public sensor-style CSVs (e.g. METR-LA / PEMS-BAY long format) to CONGESTRA schema."""
    df = raw_df.copy()
    col_map = {}
    for c in df.columns:
        lc = c.strip().lower()
        if lc in ("timestamp", "time", "datetime", "date_time", "observed_at"):
            col_map[c] = "observed_at"
        elif lc in ("sensor_id", "station_id", "segment_id", "segment_code"):
            col_map[c] = "segment_code"
        elif lc in ("road", "road_name", "station_name", "corridor"):
            col_map[c] = "road_name"
        elif lc in ("speed", "avg_speed", "average_speed", "average_speed_kmh"):
            col_map[c] = "average_speed_kmh"
        elif lc in ("volume", "flow", "traffic_volume", "count"):
            col_map[c] = "traffic_volume"
    df = df.rename(columns=col_map)
    if "road_name" not in df.columns and "segment_code" in df.columns:
        df["road_name"] = "Sensor " + df["segment_code"].astype(str)
    if "average_speed_kmh" in df.columns and speed_unit.lower() == "mph":
        df["average_speed_kmh"] = pd.to_numeric(df["average_speed_kmh"], errors="coerce") * 1.60934
    if "traffic_volume" not in df.columns:
        df["traffic_volume"] = 0
    return df
