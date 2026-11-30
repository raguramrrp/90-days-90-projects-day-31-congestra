"""Tests for leak-free feature engineering and horizon support."""

from __future__ import annotations

import pandas as pd

from ml.feature_engineering import build_forecast_dataset
from utils.data_loader import generate_demo_traffic_data


def test_build_forecast_dataset_excludes_target_leakage() -> None:
    _, traffic_df = generate_demo_traffic_data(days=3, interval_minutes=15, seed=42)
    model_df, num_feats, cat_feats, meta = build_forecast_dataset(traffic_df, horizon_minutes=15)

    assert meta["supported"] is True
    assert not model_df.empty
    all_feats = num_feats + cat_feats
    assert "congestion_index" not in all_feats
    assert "congestion_level" not in all_feats
    assert "target_level" not in all_feats
    assert "speed_lag_1" in all_feats
    assert "rainfall_mm" in all_feats


def test_weather_features_omitted_when_absent() -> None:
    _, traffic_df = generate_demo_traffic_data(days=2, interval_minutes=15, seed=42)
    no_weather = traffic_df.drop(columns=["rainfall_mm", "temperature_c"])
    _, num_feats, _, meta = build_forecast_dataset(no_weather, horizon_minutes=15)

    assert meta["has_weather_features"] is False
    assert "rainfall_mm" not in num_feats
    assert "temperature_c" not in num_feats


def test_coarse_dataset_rejects_short_horizon() -> None:
    _, traffic_df = generate_demo_traffic_data(days=3, interval_minutes=60, seed=42)
    _, _, _, meta = build_forecast_dataset(traffic_df, horizon_minutes=15)
    assert meta["supported"] is False
