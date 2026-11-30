"""Tests for ML training, evaluation, prediction probabilities, XAI, and scenario simulation."""

from __future__ import annotations

from pathlib import Path

from ml.predict import load_model_bundle, predict_congestion
from ml.train import train_and_compare_models
from services.prediction_service import build_latest_segment_features
from utils.data_loader import generate_demo_traffic_data


def test_train_predict_and_explain_pipeline(tmp_path: Path) -> None:
    _, traffic_df = generate_demo_traffic_data(days=4, interval_minutes=15, seed=42)
    traffic_df["road_segment_id"] = 1

    results = train_and_compare_models(
        df=traffic_df,
        dataset_name="Test Dataset",
        horizon_minutes=15,
        persist_to_db=False,
        models_dir=tmp_path,
    )
    assert len(results) == 3

    for res in results:
        m = res["metrics"]
        assert 0.0 <= m["accuracy"] <= 1.0
        assert 0.0 <= m["macro_f1"] <= 1.0
        assert len(m["confusion_matrix"]) == 4

    bundle = load_model_bundle(results[0]["artifact_path"])
    feats = build_latest_segment_features(traffic_df, "TNV-HGR-01")
    pred = predict_congestion(bundle, feats, include_explanation=True)

    prob_sum = sum(pred["probabilities"].values())
    assert 0.98 <= prob_sum <= 1.02
    assert pred["predicted_level"] in ("Low", "Moderate", "High", "Severe")
    assert not pred["explanation_df"].empty
