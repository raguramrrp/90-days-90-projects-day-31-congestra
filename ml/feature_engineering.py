"""Leak-free temporal, lagged, and contextual feature engineering for traffic forecasting."""

from __future__ import annotations

import numpy as np
import pandas as pd


BASE_NUMERIC_FEATURES = [
    "hour",
    "day_of_week",
    "is_weekend",
    "traffic_volume",
    "average_speed_kmh",
    "speed_lag_1",
    "volume_lag_1",
    "speed_rolling_mean_4",
    "volume_rolling_mean_4",
    "free_flow_speed_kmh",
    "lanes",
]

WEATHER_NUMERIC_FEATURES = ["rainfall_mm", "temperature_c"]
CATEGORICAL_FEATURES = ["road_category", "segment_code"]


def infer_interval_minutes(df: pd.DataFrame) -> float | None:
    """Infer the median sampling interval in minutes across road segments."""
    if df.empty or "observed_at" not in df.columns:
        return None
    ordered = df.sort_values(["segment_code", "observed_at"])
    diffs = ordered.groupby("segment_code")["observed_at"].diff().dt.total_seconds().dropna() / 60.0
    positive_diffs = diffs[diffs > 0]
    if positive_diffs.empty:
        return None
    return float(positive_diffs.median())


def build_forecast_dataset(
    df: pd.DataFrame,
    horizon_minutes: int = 15,
    include_weather: bool = True,
) -> tuple[pd.DataFrame, list[str], list[str], dict[str, object]]:
    """Construct leak-free features at time t to predict congestion_level at t + horizon_minutes.

    - Strictly orders rows chronologically per segment_code.
    - Never uses target-derived columns (congestion_index, congestion_level at t+h) as inputs.
    - Lagged and rolling features only use observations at <= t.
    """
    if df.empty:
        return pd.DataFrame(), [], [], {"supported": False, "reason": "Empty dataset"}

    work = df.copy()
    work["observed_at"] = pd.to_datetime(work["observed_at"], utc=True, errors="coerce")
    work = work.dropna(subset=["observed_at", "segment_code", "average_speed_kmh", "traffic_volume"])
    work = work.sort_values(["segment_code", "observed_at"]).reset_index(drop=True)

    interval_min = infer_interval_minutes(work)
    if interval_min is None or interval_min <= 0:
        return pd.DataFrame(), [], [], {
            "supported": False,
            "reason": "Insufficient temporal spacing to compute forecast horizons.",
        }

    if horizon_minutes == 0:
        steps_ahead = 0
    else:
        if interval_min > horizon_minutes * 1.5:
            return pd.DataFrame(), [], [], {
                "supported": False,
                "reason": (
                    f"Dataset sampling interval (~{interval_min:.0f} min) is coarser than "
                    f"requested {horizon_minutes}-minute horizon."
                ),
            }
        steps_ahead = max(1, int(round(horizon_minutes / interval_min)))

    # Local time features (IST +5:30 if Chennai, or UTC hour otherwise; consistent across train & inference)
    local_ts = work["observed_at"] + pd.Timedelta(hours=5, minutes=30)
    work["hour"] = local_ts.dt.hour.astype(int)
    work["day_of_week"] = local_ts.dt.day_of_week.astype(int)
    work["is_weekend"] = (work["day_of_week"] >= 5).astype(int)

    # Past-only lagged & rolling features per segment
    grp = work.groupby("segment_code", sort=False)
    work["speed_lag_1"] = grp["average_speed_kmh"].shift(1)
    work["volume_lag_1"] = grp["traffic_volume"].shift(1)
    work["speed_rolling_mean_4"] = grp["average_speed_kmh"].transform(
        lambda s: s.rolling(window=4, min_periods=1).mean()
    )
    work["volume_rolling_mean_4"] = grp["traffic_volume"].transform(
        lambda s: s.rolling(window=4, min_periods=1).mean()
    )

    if "free_flow_speed_kmh" not in work.columns:
        work["free_flow_speed_kmh"] = 60.0
    if "lanes" not in work.columns:
        work["lanes"] = 2
    if "road_category" not in work.columns:
        work["road_category"] = "Arterial"

    # Target at t + steps_ahead (future congestion_level)
    if steps_ahead > 0:
        work["target_level"] = grp["congestion_level"].shift(-steps_ahead)
    else:
        work["target_level"] = work["congestion_level"]

    numeric_features = list(BASE_NUMERIC_FEATURES)
    has_weather = (
        include_weather
        and "rainfall_mm" in work.columns
        and "temperature_c" in work.columns
        and work["rainfall_mm"].notna().any()
        and work["temperature_c"].notna().any()
    )
    if has_weather:
        numeric_features.extend(WEATHER_NUMERIC_FEATURES)

    categorical_features = list(CATEGORICAL_FEATURES)

    required = ["observed_at", "target_level"] + numeric_features + categorical_features
    model_df = work.dropna(subset=required).sort_values("observed_at").reset_index(drop=True)

    meta = {
        "supported": not model_df.empty,
        "interval_minutes": interval_min,
        "steps_ahead": steps_ahead,
        "horizon_minutes": horizon_minutes,
        "has_weather_features": has_weather,
        "reason": "OK" if not model_df.empty else "Insufficient rows after lag/horizon alignment.",
    }
    return model_df, numeric_features, categorical_features, meta
