# Development Notes

- **Leakage Prevention**: `ml/feature_engineering.py` shifts targets forward (`shift(-steps_ahead)`) while keeping all lag/rolling features strictly at `<= t`. `ml/preprocessing.py` splits chronologically by timestamp and fits scalers/encoders only on training data.
- **Congestion Index**: `CI = ((V_free_flow - V_observed) / V_free_flow) * 100`, clipped to `[0, 100]`, with configurable thresholds (`<25 Low`, `<50 Moderate`, `<75 High`, `>=75 Severe`).
- **Explainability**: Uses `shap.TreeExplainer` when `shap` is installed and compatible; otherwise computes exact permutation importance (global) and baseline-perturbation probability deltas (local).
