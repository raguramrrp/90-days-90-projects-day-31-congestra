"""Inference helper loading persisted joblib model bundles."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from config.settings import CONGESTION_LEVELS
from ml.explainability import explain_single_prediction


def load_model_bundle(artifact_path: str | Path) -> dict[str, Any]:
    """Load a persisted model bundle from disk."""
    path = Path(artifact_path)
    if not path.exists():
        raise FileNotFoundError(f"Model artifact not found: {path}")
    return joblib.load(path)


def predict_congestion(
    bundle: dict[str, Any],
    input_features: dict[str, Any],
    include_explanation: bool = True,
) -> dict[str, Any]:
    """Run inference on a single feature dictionary and return probabilities + explanation."""
    pipeline = bundle["pipeline"]
    feature_columns: list[str] = bundle["feature_columns"]
    ref_stats: dict[str, Any] = bundle.get("reference_stats", {})

    row_dict = {}
    for col in feature_columns:
        val = input_features.get(col, ref_stats.get(col))
        row_dict[col] = val

    input_df = pd.DataFrame([row_dict])
    probs_arr = pipeline.predict_proba(input_df[feature_columns])[0]
    classes = list(pipeline.classes_)

    probabilities = {lvl: 0.0 for lvl in CONGESTION_LEVELS}
    for cls, p in zip(classes, probs_arr):
        probabilities[str(cls)] = round(float(p), 4)

    predicted_level = max(probabilities.items(), key=lambda kv: kv[1])[0]
    confidence = float(probabilities[predicted_level])

    explanation_df = pd.DataFrame()
    explanation_method = "None"
    if include_explanation:
        explanation_df, explanation_method = explain_single_prediction(
            pipeline=pipeline,
            input_row=input_df,
            reference_stats=ref_stats,
            feature_columns=feature_columns,
            predicted_class=predicted_level,
        )

    return {
        "predicted_level": predicted_level,
        "probabilities": probabilities,
        "confidence": round(confidence, 4),
        "horizon_minutes": int(bundle.get("horizon_minutes", 15)),
        "algorithm": str(bundle.get("algorithm", "Unknown")),
        "explanation_df": explanation_df,
        "explanation_method": explanation_method,
    }
