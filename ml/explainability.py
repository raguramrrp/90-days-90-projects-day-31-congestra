"""Model-driven global and local prediction explainability (SHAP or Permutation/Perturbation)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline


def _try_shap_available() -> bool:
    try:
        import shap  # noqa: F401
        return True
    except Exception:
        return False


def compute_global_importance(
    pipeline: Pipeline,
    X_test: pd.DataFrame,
    y_test: pd.Series | np.ndarray,
    feature_columns: list[str],
    random_state: int = 42,
) -> tuple[pd.DataFrame, str]:
    """Compute global feature importance from the trained model without fabricated values."""
    if X_test.empty:
        return pd.DataFrame(columns=["feature", "importance"]), "Unavailable"

    sample_X = X_test.iloc[: min(400, len(X_test))].copy()
    sample_y = np.asarray(y_test)[: len(sample_X)]

    # Use permutation importance on original input columns for direct interpretability
    result = permutation_importance(
        pipeline,
        sample_X[feature_columns],
        sample_y,
        n_repeats=5,
        random_state=random_state,
        scoring="f1_macro",
    )
    imp_df = (
        pd.DataFrame(
            {
                "feature": feature_columns,
                "importance": np.maximum(0.0, result.importances_mean),
            }
        )
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )
    return imp_df, "Permutation Importance (Macro-F1)"


def explain_single_prediction(
    pipeline: Pipeline,
    input_row: pd.DataFrame,
    reference_stats: dict[str, Any],
    feature_columns: list[str],
    predicted_class: str,
) -> tuple[pd.DataFrame, str]:
    """Explain an individual prediction by measuring each feature's directional probability impact.

    Uses SHAP TreeExplainer when installed and compatible, otherwise uses exact
    reference-baseline perturbation: P(class | x) - P(class | x with feature_j = baseline).
    """
    classes = list(pipeline.classes_)
    if predicted_class not in classes:
        return pd.DataFrame(columns=["feature", "contribution", "value"]), "Unavailable"
    cls_idx = classes.index(predicted_class)

    if _try_shap_available():
        try:
            import shap

            clf = pipeline.named_steps.get("classifier")
            pre = pipeline.named_steps.get("preprocessor")
            if clf is not None and pre is not None and hasattr(clf, "estimators_"):
                transformed = pre.transform(input_row[feature_columns])
                explainer = shap.TreeExplainer(clf)
                shap_vals = explainer.shap_values(transformed)
                if isinstance(shap_vals, list):
                    vec = np.asarray(shap_vals[cls_idx])[0]
                else:
                    arr = np.asarray(shap_vals)
                    vec = arr[0, :, cls_idx] if arr.ndim == 3 else arr[0]
                names = list(pre.get_feature_names_out())
                # Aggregate one-hot back to original feature name
                agg: dict[str, float] = {f: 0.0 for f in feature_columns}
                for name, val in zip(names, vec):
                    clean = name.split("__", 1)[-1]
                    matched = next((f for f in feature_columns if clean == f or clean.startswith(f + "_")), None)
                    if matched:
                        agg[matched] += float(val)
                rows = [
                    {
                        "feature": f,
                        "contribution": round(agg[f], 4),
                        "value": str(input_row[f].iloc[0]),
                    }
                    for f in feature_columns
                ]
                out = pd.DataFrame(rows).reindex(
                    pd.Series([abs(r["contribution"]) for r in rows]).sort_values(ascending=False).index
                )
                return out.reset_index(drop=True), "SHAP TreeExplainer"
        except Exception:
            pass

    # Exact baseline-perturbation contribution in probability space
    base_prob = float(pipeline.predict_proba(input_row[feature_columns])[0][cls_idx])
    contributions: list[dict[str, Any]] = []
    for feat in feature_columns:
        perturbed = input_row[feature_columns].copy()
        if feat in reference_stats:
            perturbed[feat] = reference_stats[feat]
        pert_prob = float(pipeline.predict_proba(perturbed)[0][cls_idx])
        diff = base_prob - pert_prob
        contributions.append(
            {
                "feature": feat,
                "contribution": round(diff, 4),
                "value": str(input_row[feat].iloc[0]),
            }
        )

    out_df = pd.DataFrame(contributions)
    out_df["abs_contrib"] = out_df["contribution"].abs()
    out_df = out_df.sort_values("abs_contrib", ascending=False).drop(columns=["abs_contrib"]).reset_index(drop=True)
    return out_df, "Feature Perturbation (Δ Probability)"
