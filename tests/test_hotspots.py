"""Tests for configurable hotspot detection and traceable insight engine."""

from __future__ import annotations

from services.hotspot_service import detect_hotspots
from services.insight_service import generate_analytical_insights
from utils.data_loader import generate_demo_traffic_data


def test_hotspot_detection_and_insights() -> None:
    _, traffic_df = generate_demo_traffic_data(days=4, interval_minutes=15, seed=42)
    traffic_df["road_segment_id"] = traffic_df["segment_code"].astype("category").cat.codes + 1

    hotspots = detect_hotspots(traffic_df, ci_threshold=50.0, min_congested_obs=5)
    assert not hotspots.empty
    assert hotspots["avg_congestion_index"].is_monotonic_decreasing

    insights = generate_analytical_insights(traffic_df, hotspots)
    assert len(insights) >= 3
    assert all("headline" in item and "trace" in item for item in insights)
