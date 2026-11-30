"""Chronological splitting and leak-free scikit-learn preprocessing pipelines."""

from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def split_chronological(
    df: pd.DataFrame,
    test_ratio: float = 0.2,
    time_col: str = "observed_at",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split DataFrame chronologically without shuffling so future rows never leak into training."""
    if df.empty:
        return df.copy(), df.copy()
    if not 0.05 <= test_ratio <= 0.5:
        raise ValueError("test_ratio must be between 0.05 and 0.5.")

    ordered = df.sort_values(time_col).reset_index(drop=True)
    split_idx = int(len(ordered) * (1.0 - test_ratio))
    split_idx = max(1, min(split_idx, len(ordered) - 1))

    # Ensure identical timestamps don't straddle train and test
    boundary_ts = ordered.loc[split_idx, time_col]
    train_df = ordered[ordered[time_col] < boundary_ts].copy()
    test_df = ordered[ordered[time_col] >= boundary_ts].copy()

    if train_df.empty or test_df.empty:
        train_df = ordered.iloc[:split_idx].copy()
        test_df = ordered.iloc[split_idx:].copy()

    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)


def build_preprocessor(
    numeric_features: list[str],
    categorical_features: list[str],
) -> ColumnTransformer:
    """Create a scikit-learn ColumnTransformer fitted strictly on training data."""
    num_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, numeric_features),
            ("cat", cat_pipe, categorical_features),
        ],
        remainder="drop",
    )
