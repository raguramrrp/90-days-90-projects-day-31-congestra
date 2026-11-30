"""Congestion Index (CI) calculation and configurable classification thresholds."""

from __future__ import annotations

import numpy as np
import pandas as pd

from config.settings import CongestionThresholds, DEFAULT_THRESHOLDS


def compute_congestion_index(
    observed_speed_kmh: float | pd.Series,
    free_flow_speed_kmh: float | pd.Series,
) -> float | pd.Series:
    """Compute Congestion Index: ((V_free_flow - V_observed) / V_free_flow) * 100.

    Values are clipped to [0.0, 100.0] so speeds above free-flow map to 0% congestion.
    """
    if isinstance(observed_speed_kmh, pd.Series) or isinstance(free_flow_speed_kmh, pd.Series):
        v_obs = pd.to_numeric(observed_speed_kmh, errors="coerce")
        v_ff = pd.to_numeric(free_flow_speed_kmh, errors="coerce")
        valid = (v_ff > 0) & (v_obs >= 0)
        ci = pd.Series(np.nan, index=v_obs.index if isinstance(v_obs, pd.Series) else v_ff.index, dtype=float)
        ci.loc[valid] = (((v_ff.loc[valid] - v_obs.loc[valid]) / v_ff.loc[valid]) * 100.0).clip(0.0, 100.0)
        return ci

    if free_flow_speed_kmh <= 0:
        raise ValueError("free_flow_speed_kmh must be positive.")
    if observed_speed_kmh < 0:
        raise ValueError("observed_speed_kmh cannot be negative.")
    raw = ((free_flow_speed_kmh - observed_speed_kmh) / free_flow_speed_kmh) * 100.0
    return float(np.clip(raw, 0.0, 100.0))


def classify_congestion(
    congestion_index: float,
    thresholds: CongestionThresholds = DEFAULT_THRESHOLDS,
) -> str:
    """Map numeric Congestion Index [0, 100] to a discrete congestion category."""
    if congestion_index < thresholds.low_max:
        return "Low"
    if congestion_index < thresholds.moderate_max:
        return "Moderate"
    if congestion_index < thresholds.high_max:
        return "High"
    return "Severe"


def apply_congestion_labels(
    df: pd.DataFrame,
    thresholds: CongestionThresholds = DEFAULT_THRESHOLDS,
) -> pd.DataFrame:
    """Compute congestion_index and congestion_level columns on a traffic DataFrame."""
    out = df.copy()
    if "free_flow_speed_kmh" not in out.columns:
        out["free_flow_speed_kmh"] = 60.0
    out["congestion_index"] = compute_congestion_index(
        out["average_speed_kmh"], out["free_flow_speed_kmh"]
    )
    out["congestion_level"] = out["congestion_index"].apply(
        lambda val: classify_congestion(float(val), thresholds) if pd.notna(val) else None
    )
    return out
