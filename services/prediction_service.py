"""Prediction orchestration and short-term road trajectory service."""

from __future__ import annotations

from typing import Any

import pandas as pd

from database.repository import list_model_versions, save_prediction_record
from ml.predict import load_model_bundle, predict_congestion
from services.traffic_service import add_local_time_columns


def get_active_model_record() -> dict[str, Any] | None:
    """Fetch the active model metadata row from the database."""
    models_df = list_model_versions()
    if models_df.empty:
        return None
    active = models_df[models_df["status"] == "active"]
    row = active.iloc[0] if not active.empty else models_df.iloc[0]
    return row.to_dict()


def build_latest_segment_features(df: pd.DataFrame, segment_code: str) -> dict[str, Any]:
    """Extract the most recent leak-free feature vector for a road segment."""
    seg_df = df[df["segment_code"] == segment_code].sort_values("observed_at")
    if seg_df.empty:
        return {}
    seg_df = add_local_time_columns(seg_df)
    latest = seg_df.iloc[-1]
    prev = seg_df.iloc[-2] if len(seg_df) >= 2 else latest
    tail4 = seg_df.tail(4)

    features: dict[str, Any] = {
        "road_segment_id": int(latest["road_segment_id"]),
        "segment_code": str(latest["segment_code"]),
        "road_name": str(latest["road_name"]),
        "road_category": str(latest["road_category"]),
        "hour": int(latest["hour"]),
        "day_of_week": int(latest["day_of_week"]),
        "is_weekend": int(latest["is_weekend"]),
        "traffic_volume": int(latest["traffic_volume"]),
        "average_speed_kmh": float(latest["average_speed_kmh"]),
        "speed_lag_1": float(prev["average_speed_kmh"]),
        "volume_lag_1": int(prev["traffic_volume"]),
        "speed_rolling_mean_4": float(tail4["average_speed_kmh"].mean()),
        "volume_rolling_mean_4": float(tail4["traffic_volume"].mean()),
        "free_flow_speed_kmh": float(latest["free_flow_speed_kmh"]),
        "lanes": int(latest["lanes"]),
    }
    if pd.notna(latest.get("rainfall_mm")):
        features["rainfall_mm"] = float(latest["rainfall_mm"])
    if pd.notna(latest.get("temperature_c")):
        features["temperature_c"] = float(latest["temperature_c"])
    return features


def run_forecast_for_segment(
    input_features: dict[str, Any],
    model_record: dict[str, Any] | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Run congestion prediction using the active (or specified) model bundle."""
    rec = model_record or get_active_model_record()
    if rec is None:
        raise RuntimeError("No trained model is available. Train a model in Data & Models first.")

    bundle = load_model_bundle(rec["artifact_path"])
    result = predict_congestion(bundle, input_features, include_explanation=True)
    result["model_name"] = rec["model_name"]
    result["model_version"] = rec["version"]
    result["model_version_id"] = int(rec["id"])

    if persist and "road_segment_id" in input_features:
        expl_list = (
            result["explanation_df"].head(8).to_dict(orient="records")
            if not result["explanation_df"].empty
            else []
        )
        save_prediction_record(
            road_segment_id=int(input_features["road_segment_id"]),
            model_version_id=int(rec["id"]),
            horizon_minutes=result["horizon_minutes"],
            predicted_level=result["predicted_level"],
            probabilities=result["probabilities"],
            confidence=result["confidence"],
            input_features={k: v for k, v in input_features.items() if k != "road_segment_id"},
            explanation={"method": result["explanation_method"], "top_features": expl_list},
        )
    return result


def compute_road_trend_and_forecast(
    df: pd.DataFrame,
    segment_code: str,
    model_record: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Return actual recent historical Congestion Index + ML forecast point for the selected road."""
    seg_df = df[df["segment_code"] == segment_code].sort_values("observed_at").tail(6)
    if seg_df.empty:
        return pd.DataFrame(columns=["slot", "value", "kind"])

    seg_df = add_local_time_columns(seg_df)
    points: list[dict[str, Any]] = []
    for _, row in seg_df.iterrows():
        lts = row["local_ts"]
        points.append(
            {
                "slot": lts.strftime("%I:%M%p").lstrip("0"),
                "value": round(float(row["congestion_index"]), 1),
                "kind": "Observed",
            }
        )

    rec = model_record or get_active_model_record()
    base_feats = build_latest_segment_features(df, segment_code)
    if rec is not None and base_feats:
        bundle = load_model_bundle(rec["artifact_path"])
        res = predict_congestion(bundle, base_feats, include_explanation=False)
        probs = res["probabilities"]
        # Expected severity index from actual predicted class probabilities
        expected_ci = (
            probs.get("Low", 0.0) * 12.5
            + probs.get("Moderate", 0.0) * 37.5
            + probs.get("High", 0.0) * 62.5
            + probs.get("Severe", 0.0) * 87.5
        )
        horizon_min = int(res.get("horizon_minutes", 15))
        last_lts = seg_df.iloc[-1]["local_ts"] + pd.Timedelta(minutes=horizon_min)
        points.append(
            {
                "slot": f"{last_lts.strftime('%I:%M%p').lstrip('0')} (+{horizon_min}m)",
                "value": round(float(expected_ci), 1),
                "kind": "Model Forecast",
            }
        )

    return pd.DataFrame(points)
