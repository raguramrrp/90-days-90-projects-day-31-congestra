"""Chronological ML training pipeline for Random Forest, HistGradientBoosting, and Baseline."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from config.settings import MODELS_DIR
from database.repository import save_model_version
from ml.evaluate import evaluate_classifier
from ml.explainability import compute_global_importance
from ml.feature_engineering import build_forecast_dataset
from ml.preprocessing import build_preprocessor, split_chronological


MODEL_REGISTRY_SPECS = {
    "Random Forest Classifier": lambda: RandomForestClassifier(
        n_estimators=120,
        max_depth=14,
        min_samples_leaf=3,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    ),
    "HistGradientBoosting Classifier": lambda: HistGradientBoostingClassifier(
        max_iter=150,
        learning_rate=0.08,
        max_depth=8,
        random_state=42,
    ),
    "Baseline (Logistic Regression)": lambda: LogisticRegression(
        max_iter=500,
        class_weight="balanced",
        random_state=42,
    ),
}


def _compute_reference_stats(train_df: pd.DataFrame, feature_columns: list[str]) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    for col in feature_columns:
        if pd.api.types.is_numeric_dtype(train_df[col]):
            stats[col] = float(train_df[col].median())
        else:
            mode = train_df[col].mode()
            stats[col] = str(mode.iloc[0]) if not mode.empty else ""
    return stats


def train_and_compare_models(
    df: pd.DataFrame,
    dataset_name: str,
    horizon_minutes: int = 15,
    selected_algorithms: list[str] | None = None,
    persist_to_db: bool = True,
    models_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Train selected models chronologically without leakage, evaluate, and save artifacts."""
    target_dir = models_dir or MODELS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    model_df, num_features, cat_features, meta = build_forecast_dataset(
        df, horizon_minutes=horizon_minutes, include_weather=True
    )
    if not meta.get("supported", False) or len(model_df) < 40:
        raise ValueError(meta.get("reason", "Insufficient data to train forecasting models."))

    feature_columns = num_features + cat_features
    train_df, test_df = split_chronological(model_df, test_ratio=0.2)
    X_train = train_df[feature_columns]
    y_train = train_df["target_level"]
    X_test = test_df[feature_columns]
    y_test = test_df["target_level"]

    ref_stats = _compute_reference_stats(train_df, feature_columns)
    algos = selected_algorithms or list(MODEL_REGISTRY_SPECS.keys())
    timestamp_tag = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    results: list[dict[str, Any]] = []
    best_idx = 0
    best_f1 = -1.0

    for idx, algo_name in enumerate(algos):
        if algo_name not in MODEL_REGISTRY_SPECS:
            continue
        preprocessor = build_preprocessor(num_features, cat_features)
        clf = MODEL_REGISTRY_SPECS[algo_name]()
        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("classifier", clf),
            ]
        )
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)
        metrics = evaluate_classifier(y_test, y_pred)

        global_imp_df, imp_method = compute_global_importance(
            pipeline, X_test, y_test, feature_columns
        )
        metrics["global_importance"] = global_imp_df.to_dict(orient="records")
        metrics["importance_method"] = imp_method
        metrics["has_weather_features"] = bool(meta.get("has_weather_features", False))

        safe_name = algo_name.lower().replace(" ", "_").replace("(", "").replace(")", "")
        version = f"v{timestamp_tag}_{horizon_minutes}m"
        artifact_path = target_dir / f"{safe_name}_{version}.joblib"

        bundle = {
            "pipeline": pipeline,
            "feature_columns": feature_columns,
            "numeric_features": num_features,
            "categorical_features": cat_features,
            "reference_stats": ref_stats,
            "horizon_minutes": horizon_minutes,
            "algorithm": algo_name,
            "dataset_name": dataset_name,
            "metrics": metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        }
        joblib.dump(bundle, artifact_path)

        if metrics["macro_f1"] > best_f1:
            best_f1 = metrics["macro_f1"]
            best_idx = len(results)

        results.append(
            {
                "model_name": algo_name,
                "version": version,
                "algorithm": algo_name,
                "dataset_name": dataset_name,
                "training_observations": len(train_df),
                "test_observations": len(test_df),
                "forecast_horizon_minutes": horizon_minutes,
                "metrics": metrics,
                "feature_list": feature_columns,
                "artifact_path": str(artifact_path),
            }
        )

    if persist_to_db and results:
        for i, res in enumerate(results):
            mv_id = save_model_version(
                model_name=res["model_name"],
                version=res["version"],
                algorithm=res["algorithm"],
                dataset_name=res["dataset_name"],
                training_observations=res["training_observations"],
                test_observations=res["test_observations"],
                forecast_horizon_minutes=res["forecast_horizon_minutes"],
                metrics=res["metrics"],
                feature_list=res["feature_list"],
                artifact_path=res["artifact_path"],
                set_active=(i == best_idx),
            )
            res["model_version_id"] = mv_id
            res["is_active"] = i == best_idx

    return results
