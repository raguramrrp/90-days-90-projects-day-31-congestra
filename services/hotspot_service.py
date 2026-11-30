"""Configurable, transparent recurring congestion hotspot detection."""

from __future__ import annotations

import pandas as pd

from ml.congestion_labels import classify_congestion
from services.traffic_service import add_local_time_columns


def detect_hotspots(
    df: pd.DataFrame,
    ci_threshold: float = 50.0,
    min_congested_obs: int = 5,
) -> pd.DataFrame:
    """Identify recurring congestion hotspots from historical observations.

    A segment qualifies as a hotspot when it has at least `min_congested_obs`
    observations with `congestion_index >= ci_threshold`.
    """
    if df.empty:
        return pd.DataFrame()

    work = add_local_time_columns(df)
    work["is_congested"] = work["congestion_index"] >= float(ci_threshold)

    grouped = (
        work.groupby(
            ["road_segment_id", "segment_code", "road_name", "area_name", "road_category"],
            as_index=False,
        )
        .agg(
            congested_observations=("is_congested", "sum"),
            total_observations=("congestion_index", "count"),
            avg_congestion_index=("congestion_index", "mean"),
            avg_speed_kmh=("average_speed_kmh", "mean"),
            avg_volume=("traffic_volume", "mean"),
        )
    )

    # Most frequent congested hour per segment
    congested_only = work[work["is_congested"]]
    if not congested_only.empty:
        peak_hours = (
            congested_only.groupby("segment_code")["hour"]
            .agg(lambda s: int(s.mode().iloc[0]) if not s.mode().empty else 17)
            .to_dict()
        )
    else:
        peak_hours = {}

    grouped["peak_hour"] = grouped["segment_code"].map(lambda c: peak_hours.get(c, 17))
    grouped["congested_pct"] = (
        (grouped["congested_observations"] / grouped["total_observations"]) * 100.0
    ).round(1)
    grouped["avg_congestion_index"] = grouped["avg_congestion_index"].round(1)
    grouped["avg_speed_kmh"] = grouped["avg_speed_kmh"].round(1)
    grouped["avg_volume"] = grouped["avg_volume"].round(0).astype(int)
    grouped["severity_classification"] = grouped["avg_congestion_index"].apply(classify_congestion)

    hotspots = grouped[grouped["congested_observations"] >= int(min_congested_obs)].copy()
    if hotspots.empty:
        hotspots = grouped.copy()

    return hotspots.sort_values(
        ["avg_congestion_index", "congested_observations"], ascending=[False, False]
    ).reset_index(drop=True)
