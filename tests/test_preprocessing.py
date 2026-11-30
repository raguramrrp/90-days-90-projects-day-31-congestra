"""Tests for congestion labeling, chronological splitting, and preprocessing."""

from __future__ import annotations

import pandas as pd
import pytest

from ml.congestion_labels import classify_congestion, compute_congestion_index
from ml.preprocessing import build_preprocessor, split_chronological
from utils.data_loader import generate_demo_traffic_data


def test_congestion_index_and_classification() -> None:
    assert compute_congestion_index(55.0, 55.0) == 0.0
    assert compute_congestion_index(27.5, 55.0) == 50.0
    assert compute_congestion_index(0.0, 55.0) == 100.0
    assert classify_congestion(10.0) == "Low"
    assert classify_congestion(35.0) == "Moderate"
    assert classify_congestion(60.0) == "High"
    assert classify_congestion(85.0) == "Severe"

    with pytest.raises(ValueError):
        compute_congestion_index(20.0, 0.0)
    with pytest.raises(ValueError):
        compute_congestion_index(-5.0, 50.0)


def test_chronological_split_prevents_leakage() -> None:
    _, traffic_df = generate_demo_traffic_data(days=3, interval_minutes=15, seed=42)
    traffic_df["observed_at"] = pd.to_datetime(traffic_df["observed_at"], utc=True)
    train_df, test_df = split_chronological(traffic_df, test_ratio=0.2)

    assert not train_df.empty and not test_df.empty
    assert train_df["observed_at"].max() < test_df["observed_at"].min()


def test_preprocessor_handles_unseen_categories() -> None:
    train_df = pd.DataFrame(
        {
            "hour": [8, 9, 17, 18],
            "traffic_volume": [100, 200, 300, 400],
            "road_category": ["Arterial", "Highway", "Arterial", "Highway"],
        }
    )
    test_df = pd.DataFrame(
        {
            "hour": [10],
            "traffic_volume": [250],
            "road_category": ["Expressway"],  # unseen in train
        }
    )
    pre = build_preprocessor(["hour", "traffic_volume"], ["road_category"])
    X_train = pre.fit_transform(train_df)
    X_test = pre.transform(test_df)
    assert X_train.shape[1] == X_test.shape[1]
