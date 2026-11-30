"""Core traffic analytics, KPI calculation, and initialization service."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd

from config.settings import CONGESTION_LEVELS
from database.connection import init_db
from database.repository import (
    bulk_import_traffic_data,
    list_datasets,
    list_model_versions,
    load_traffic_dataframe,
)
from ml.congestion_labels import classify_congestion
from ml.train import train_and_compare_models
from utils.data_loader import DEMO_DATASET_NAME, ensure_demo_csv, generate_demo_traffic_data
from utils.formatters import format_peak_window


def ensure_app_initialized() -> None:
    """Initialize database, seed reproducible demo data if empty, and train initial models."""
    init_db()
    datasets = list_datasets()
    if not datasets:
        segments_df, traffic_df = generate_demo_traffic_data()
        ensure_demo_csv(force=False)
        bulk_import_traffic_data(
            segments_df=segments_df,
            traffic_df=traffic_df,
            dataset_name=DEMO_DATASET_NAME,
            source_filename="tirunelveli_palayamkottai_demo_traffic.csv",
            source_type="DEMO_SYNTHETIC",
            validation_summary={"valid_rows": len(traffic_df), "rejected_rows": 0},
            replace_dataset=True,
        )

    models_df = list_model_versions()
    if models_df.empty:
        active_ds = list_datasets()[0]
        df = load_traffic_dataframe(dataset_name=active_ds)
        if not df.empty:
            train_and_compare_models(df=df, dataset_name=active_ds, horizon_minutes=15, persist_to_db=True)


def add_local_time_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Attach local hour, day_of_week, day_name, and weekend flags."""
    if df.empty:
        return df.copy()
    out = df.copy()
    out["observed_at"] = pd.to_datetime(out["observed_at"], utc=True)
    local_ts = out["observed_at"] + pd.Timedelta(hours=5, minutes=30)
    out["local_ts"] = local_ts
    out["hour"] = local_ts.dt.hour
    out["day_of_week"] = local_ts.dt.day_of_week
    out["day_name"] = local_ts.dt.strftime("%a")
    out["is_weekend"] = out["day_of_week"] >= 5
    return out


def compute_overview_kpis(
    df: pd.DataFrame,
    hotspots_df: pd.DataFrame,
    models_df: pd.DataFrame,
) -> dict[str, Any]:
    """Compute real KPIs from filtered traffic data, hotspots, and active model."""
    if df.empty:
        return {
            "current_traffic": "No Data",
            "traffic_delta_text": "0% vs last hour",
            "hotspot_count": 0,
            "hotspot_delta_text": "0 high-risk",
            "peak_period": "N/A",
            "peak_subtext": "No observations",
            "model_accuracy": None,
            "model_subtext": "No trained model",
            "total_segments": 0,
            "avg_speed_kmh": 0.0,
            "avg_ci": 0.0,
            "last_updated": "N/A",
            "is_synthetic": True,
        }

    work = add_local_time_columns(df)
    max_ts = work["observed_at"].max()
    latest_window = work[work["observed_at"] >= (max_ts - timedelta(minutes=30))]
    prev_window = work[
        (work["observed_at"] < (max_ts - timedelta(minutes=30)))
        & (work["observed_at"] >= (max_ts - timedelta(minutes=90)))
    ]

    latest_ci = float(latest_window["congestion_index"].mean())
    current_level = classify_congestion(latest_ci)

    if not prev_window.empty and prev_window["congestion_index"].mean() > 0:
        prev_ci = float(prev_window["congestion_index"].mean())
        pct_change = ((latest_ci - prev_ci) / prev_ci) * 100.0
        arrow = "↑" if pct_change >= 0 else "↓"
        traffic_delta_text = f"{arrow} {abs(pct_change):.0f}% vs last hour"
    else:
        traffic_delta_text = f"Avg CI {latest_ci:.1f}%"

    # Hotspots
    high_risk_hotspots = (
        hotspots_df[hotspots_df["severity_classification"].isin(["High", "Severe"])]
        if not hotspots_df.empty
        else pd.DataFrame()
    )
    hotspot_count = int(len(high_risk_hotspots))
    severe_count = int((high_risk_hotspots["severity_classification"] == "Severe").sum()) if hotspot_count else 0
    hotspot_delta_text = f"↑ {severe_count} severe" if severe_count > 0 else "0 severe"

    # Peak hour
    hourly_ci = work.groupby("hour")["congestion_index"].mean()
    peak_hour = int(hourly_ci.idxmax()) if not hourly_ci.empty else 17
    peak_period = format_peak_window(peak_hour)

    # Active model performance
    model_accuracy = None
    model_subtext = "No trained model"
    if not models_df.empty:
        active = models_df[models_df["status"] == "active"]
        row = active.iloc[0] if not active.empty else models_df.iloc[0]
        model_accuracy = round(float(row["accuracy"]) * 100.0, 1)
        model_subtext = f"Macro-F1: {float(row['macro_f1']) * 100:.1f}%"

    local_max_ts = max_ts + pd.Timedelta(hours=5, minutes=30)
    return {
        "current_traffic": current_level,
        "traffic_delta_text": traffic_delta_text,
        "hotspot_count": hotspot_count,
        "hotspot_delta_text": hotspot_delta_text,
        "peak_period": peak_period,
        "peak_hour": peak_hour,
        "peak_subtext": f"Avg CI {float(hourly_ci.max()):.1f}%",
        "model_accuracy": model_accuracy,
        "model_subtext": model_subtext,
        "total_segments": int(work["segment_code"].nunique()),
        "avg_speed_kmh": round(float(work["average_speed_kmh"].mean()), 1),
        "avg_ci": round(float(work["congestion_index"].mean()), 1),
        "last_updated": local_max_ts.strftime("%b %d, %I:%M %p"),
        "is_synthetic": bool(work["is_synthetic"].any()),
    }


def compute_hourly_trends(df: pd.DataFrame, window_mode: str = "Today") -> pd.DataFrame:
    """Compute hourly average Congestion Index, Speed, and Volume for the selected window."""
    cols = ["hour", "current_ci", "previous_ci", "avg_speed_kmh", "avg_volume"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    work = add_local_time_columns(df)
    max_ts = work["observed_at"].max()

    if window_mode == "Today":
        cur_start = max_ts - timedelta(hours=24)
        prev_start = max_ts - timedelta(hours=48)
    elif window_mode == "7D":
        cur_start = max_ts - timedelta(days=7)
        prev_start = max_ts - timedelta(days=14)
    else:  # 30D
        cur_start = max_ts - timedelta(days=30)
        prev_start = max_ts - timedelta(days=60)

    cur_df = work[work["observed_at"] >= cur_start]
    prev_df = work[(work["observed_at"] < cur_start) & (work["observed_at"] >= prev_start)]

    cur_hourly = cur_df.groupby("hour")["congestion_index"].mean()
    cur_spd = cur_df.groupby("hour")["average_speed_kmh"].mean()
    cur_vol = cur_df.groupby("hour")["traffic_volume"].mean()
    prev_hourly = prev_df.groupby("hour")["congestion_index"].mean() if not prev_df.empty else pd.Series(dtype=float)

    hours = list(range(24))
    return pd.DataFrame(
        {
            "hour": hours,
            "current_ci": [round(float(cur_hourly.get(h, np.nan)), 1) for h in hours],
            "previous_ci": [round(float(prev_hourly.get(h, np.nan)), 1) if h in prev_hourly else np.nan for h in hours],
            "avg_speed_kmh": [round(float(cur_spd.get(h, np.nan)), 1) for h in hours],
            "avg_volume": [round(float(cur_vol.get(h, np.nan)), 0) for h in hours],
        }
    )


def compute_heatmap_matrix(df: pd.DataFrame, window_mode: str = "7D") -> pd.DataFrame:
    """Compute 7x24 (Mon..Sun x 0..23) Congestion Index matrix."""
    days_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    if df.empty:
        return pd.DataFrame(0.0, index=days_order, columns=list(range(24)))

    work = add_local_time_columns(df)
    max_ts = work["observed_at"].max()
    if window_mode == "24H":
        work = work[work["observed_at"] >= (max_ts - timedelta(hours=24))]
    elif window_mode == "7D":
        work = work[work["observed_at"] >= (max_ts - timedelta(days=7))]

    pivot = work.pivot_table(
        index="day_of_week",
        columns="hour",
        values="congestion_index",
        aggfunc="mean",
    )
    pivot = pivot.reindex(index=list(range(7)), columns=list(range(24)))
    pivot.index = days_order
    return pivot.round(1)


def compute_category_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate congestion distribution by road category."""
    if df.empty:
        return pd.DataFrame()
    grouped = (
        df.groupby("road_category", as_index=False)
        .agg(
            avg_ci=("congestion_index", "mean"),
            avg_speed=("average_speed_kmh", "mean"),
            avg_volume=("traffic_volume", "mean"),
            observations=("congestion_index", "count"),
        )
        .sort_values("avg_ci", ascending=False)
    )
    return grouped.round(1)


def compute_congestion_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Count observations per congestion category in canonical order."""
    if df.empty:
        return pd.DataFrame({"congestion_level": list(CONGESTION_LEVELS), "count": [0, 0, 0, 0]})
    counts = df["congestion_level"].value_counts().to_dict()
    return pd.DataFrame(
        {
            "congestion_level": list(CONGESTION_LEVELS),
            "count": [int(counts.get(lvl, 0)) for lvl in CONGESTION_LEVELS],
        }
    )


def compute_top_congested_segments(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Return top N most congested road segments ranked by average Congestion Index."""
    if df.empty:
        return pd.DataFrame()
    grouped = (
        df.groupby(["segment_code", "road_name", "area_name", "road_category"], as_index=False)
        .agg(
            avg_ci=("congestion_index", "mean"),
            avg_speed=("average_speed_kmh", "mean"),
            avg_volume=("traffic_volume", "mean"),
            observations=("congestion_index", "count"),
        )
        .sort_values("avg_ci", ascending=False)
        .head(top_n)
    )
    grouped["severity"] = grouped["avg_ci"].apply(classify_congestion)
    return grouped.round(1)


def get_weather_context(df: pd.DataFrame) -> dict[str, Any]:
    """Return actual weather context from dataset if present; never fabricate weather."""
    if df.empty or "temperature_c" not in df.columns or df["temperature_c"].dropna().empty:
        return {"available": False, "city": "N/A", "temperature_c": None, "condition": "Unavailable"}

    latest = df.sort_values("observed_at").dropna(subset=["temperature_c"]).iloc[-1]
    return {
        "available": True,
        "city": str(latest.get("city", "Chennai")),
        "temperature_c": round(float(latest["temperature_c"]), 0),
        "condition": str(latest.get("weather_condition") or "Recorded"),
        "rainfall_mm": round(float(latest.get("rainfall_mm") or 0.0), 1),
    }
