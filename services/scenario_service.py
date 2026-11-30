"""Traffic Scenario Simulator service (non-destructive hypothetical modeling)."""

from __future__ import annotations

from typing import Any

from database.repository import save_scenario_simulation
from ml.predict import load_model_bundle, predict_congestion


def run_what_if_scenario(
    model_record: dict[str, Any],
    baseline_features: dict[str, Any],
    scenario_name: str,
    volume_multiplier: float = 1.0,
    rainfall_override_mm: float | None = None,
    day_type_override: str | None = None,
    hour_override: int | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Compare baseline vs hypothetical scenario predictions without altering historical data."""
    bundle = load_model_bundle(model_record["artifact_path"])

    baseline_res = predict_congestion(bundle, baseline_features, include_explanation=False)

    scenario_feats = dict(baseline_features)
    scenario_feats["traffic_volume"] = int(max(0, round(float(baseline_features["traffic_volume"]) * volume_multiplier)))
    scenario_feats["volume_rolling_mean_4"] = float(
        baseline_features.get("volume_rolling_mean_4", baseline_features["traffic_volume"])
    ) * (0.5 + 0.5 * volume_multiplier)

    # Approximate speed response when volume changes noticeably
    if volume_multiplier > 1.0:
        speed_scale = max(0.35, 1.0 - 0.55 * (volume_multiplier - 1.0))
        scenario_feats["average_speed_kmh"] = round(float(baseline_features["average_speed_kmh"]) * speed_scale, 1)
    elif volume_multiplier < 1.0:
        ff = float(baseline_features.get("free_flow_speed_kmh", 60.0))
        speed_scale = 1.0 + 0.35 * (1.0 - volume_multiplier)
        scenario_feats["average_speed_kmh"] = round(min(ff, float(baseline_features["average_speed_kmh"]) * speed_scale), 1)

    if rainfall_override_mm is not None and "rainfall_mm" in bundle["feature_columns"]:
        scenario_feats["rainfall_mm"] = float(rainfall_override_mm)
        if rainfall_override_mm > 2.0:
            scenario_feats["average_speed_kmh"] = round(float(scenario_feats["average_speed_kmh"]) * 0.90, 1)

    if day_type_override == "Weekend":
        scenario_feats["is_weekend"] = 1
        scenario_feats["day_of_week"] = 6
    elif day_type_override == "Weekday":
        scenario_feats["is_weekend"] = 0
        scenario_feats["day_of_week"] = 2

    if hour_override is not None:
        scenario_feats["hour"] = int(hour_override) % 24

    scenario_res = predict_congestion(bundle, scenario_feats, include_explanation=False)

    prob_deltas = {
        lvl: round((scenario_res["probabilities"][lvl] - baseline_res["probabilities"][lvl]) * 100.0, 2)
        for lvl in baseline_res["probabilities"]
    }

    if persist and "road_segment_id" in baseline_features:
        save_scenario_simulation(
            road_segment_id=int(baseline_features["road_segment_id"]),
            model_version_id=int(model_record["id"]),
            scenario_name=scenario_name,
            volume_multiplier=float(volume_multiplier),
            rainfall_override_mm=rainfall_override_mm,
            day_type_override=day_type_override,
            baseline_level=baseline_res["predicted_level"],
            scenario_level=scenario_res["predicted_level"],
            baseline_probabilities=baseline_res["probabilities"],
            scenario_probabilities=scenario_res["probabilities"],
        )

    return {
        "scenario_name": scenario_name,
        "baseline": baseline_res,
        "scenario": scenario_res,
        "probability_deltas_pct": prob_deltas,
        "category_changed": baseline_res["predicted_level"] != scenario_res["predicted_level"],
        "scenario_inputs": scenario_feats,
    }
