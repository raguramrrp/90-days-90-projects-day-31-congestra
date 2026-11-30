"""Tests for CSV validation, duplicate removal, coordinate checks, and benchmark adapter."""

from __future__ import annotations

import pandas as pd

from utils.data_loader import adapt_benchmark_csv
from utils.validators import validate_traffic_dataframe


def test_validation_rejects_bad_rows_and_duplicates() -> None:
    df = pd.DataFrame(
        [
            # Valid
            {
                "segment_code": "S1",
                "road_name": "Main St",
                "observed_at": "2026-11-30T10:00:00Z",
                "traffic_volume": 300,
                "average_speed_kmh": 35.0,
                "start_lat": 13.05,
                "start_lon": 80.25,
                "end_lat": 13.06,
                "end_lon": 80.26,
            },
            # Duplicate of S1 at same timestamp
            {
                "segment_code": "S1",
                "road_name": "Main St",
                "observed_at": "2026-11-30T10:00:00Z",
                "traffic_volume": 300,
                "average_speed_kmh": 35.0,
                "start_lat": 13.05,
                "start_lon": 80.25,
                "end_lat": 13.06,
                "end_lon": 80.26,
            },
            # Invalid negative speed
            {
                "segment_code": "S2",
                "road_name": "Second St",
                "observed_at": "2026-11-30T10:15:00Z",
                "traffic_volume": 200,
                "average_speed_kmh": -10.0,
                "start_lat": 13.05,
                "start_lon": 80.25,
                "end_lat": 13.06,
                "end_lon": 80.26,
            },
            # Invalid latitude > 90
            {
                "segment_code": "S3",
                "road_name": "Third St",
                "observed_at": "2026-11-30T10:30:00Z",
                "traffic_volume": 200,
                "average_speed_kmh": 40.0,
                "start_lat": 130.0,
                "start_lon": 80.25,
                "end_lat": 13.06,
                "end_lon": 80.26,
            },
        ]
    )

    report = validate_traffic_dataframe(df)
    assert report.is_valid is True
    assert report.valid_rows == 1
    assert report.rejected_rows == 3
    assert report.duplicate_count == 1
    assert report.invalid_measurements_count == 1
    assert report.invalid_coordinates_count == 1


def test_benchmark_adapter_converts_mph_to_kmh() -> None:
    raw = pd.DataFrame(
        {
            "timestamp": ["2026-11-30T10:00:00Z"],
            "sensor_id": ["717001"],
            "speed": [50.0],
        }
    )
    adapted = adapt_benchmark_csv(raw, speed_unit="mph")
    assert "segment_code" in adapted.columns
    assert "average_speed_kmh" in adapted.columns
    assert round(float(adapted["average_speed_kmh"].iloc[0]), 1) == 80.5
