"""Integration tests for SQLAlchemy 9-table schema and transactional repository."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import inspect

from database.connection import build_engine, init_db
from database.repository import (
    bulk_import_traffic_data,
    list_import_jobs,
    list_recent_predictions,
    load_traffic_dataframe,
    save_model_version,
    save_prediction_record,
)
from utils.data_loader import generate_demo_traffic_data


def test_nine_tables_and_transactional_import(tmp_path: Path) -> None:
    db_file = tmp_path / "test_congestra.db"
    engine = build_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(engine)

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected = {
        "road_segments",
        "traffic_records",
        "weather_records",
        "congestion_predictions",
        "model_versions",
        "data_import_jobs",
        "hotspot_records",
        "scenario_simulations",
        "audit_logs",
    }
    assert expected.issubset(tables)

    segments_df, traffic_df = generate_demo_traffic_data(days=1, interval_minutes=60, seed=42)
    job_id = bulk_import_traffic_data(
        segments_df=segments_df,
        traffic_df=traffic_df,
        dataset_name="UnitTestDS",
        source_filename="unit.csv",
        engine=engine,
    )
    assert job_id > 0

    loaded = load_traffic_dataframe(dataset_name="UnitTestDS", engine=engine)
    assert len(loaded) == len(traffic_df)

    jobs = list_import_jobs(engine=engine)
    assert len(jobs) == 1

    mv_id = save_model_version(
        model_name="Random Forest Classifier",
        version="vtest",
        algorithm="Random Forest Classifier",
        dataset_name="UnitTestDS",
        training_observations=100,
        test_observations=25,
        forecast_horizon_minutes=15,
        metrics={"accuracy": 0.85, "macro_f1": 0.82, "weighted_f1": 0.84, "precision_macro": 0.83, "recall_macro": 0.81},
        feature_list=["hour", "traffic_volume"],
        artifact_path="dummy.joblib",
        engine=engine,
    )
    seg_id = int(loaded["road_segment_id"].iloc[0])
    save_prediction_record(
        road_segment_id=seg_id,
        model_version_id=mv_id,
        horizon_minutes=15,
        predicted_level="Moderate",
        probabilities={"Low": 0.2, "Moderate": 0.6, "High": 0.15, "Severe": 0.05},
        confidence=0.6,
        input_features={"hour": 17},
        engine=engine,
    )
    preds = list_recent_predictions(engine=engine)
    assert len(preds) == 1
