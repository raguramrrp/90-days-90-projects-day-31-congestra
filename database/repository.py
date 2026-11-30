"""Repository layer abstracting database reads and transactional writes."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
from sqlalchemy import desc, select
from sqlalchemy.engine import Engine

from database.connection import get_session
from database.models import (
    AuditLog,
    CongestionPrediction,
    DataImportJob,
    HotspotRecord,
    ModelVersion,
    RoadSegment,
    ScenarioSimulation,
    TrafficRecord,
    WeatherRecord,
)


def log_audit_event(
    event_type: str,
    details: str,
    actor: str = "system",
    metadata: dict[str, Any] | None = None,
    engine: Engine | None = None,
) -> None:
    """Persist an audit log entry."""
    with get_session(engine) as session:
        session.add(
            AuditLog(
                event_type=event_type,
                actor=actor,
                details=details,
                metadata_json=metadata or {},
            )
        )


def list_road_segments(city: str | None = None, engine: Engine | None = None) -> pd.DataFrame:
    """Return all monitored road segments as a DataFrame."""
    with get_session(engine) as session:
        stmt = select(RoadSegment).order_by(RoadSegment.road_name)
        if city:
            stmt = stmt.where(RoadSegment.city == city)
        rows = session.scalars(stmt).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(
            [
                {
                    "id": r.id,
                    "segment_code": r.segment_code,
                    "road_name": r.road_name,
                    "area_name": r.area_name,
                    "city": r.city,
                    "road_category": r.road_category,
                    "free_flow_speed_kmh": r.free_flow_speed_kmh,
                    "lanes": r.lanes,
                    "length_km": r.length_km,
                    "start_lat": r.start_lat,
                    "start_lon": r.start_lon,
                    "end_lat": r.end_lat,
                    "end_lon": r.end_lon,
                    "geometry_geojson": r.geometry_geojson,
                    "data_source_type": r.data_source_type,
                }
                for r in rows
            ]
        )


def load_traffic_dataframe(
    dataset_name: str | None = None,
    city: str | None = None,
    engine: Engine | None = None,
) -> pd.DataFrame:
    """Load joined traffic observations and road segment metadata into a DataFrame."""
    with get_session(engine) as session:
        stmt = (
            select(TrafficRecord, RoadSegment)
            .join(RoadSegment, TrafficRecord.road_segment_id == RoadSegment.id)
            .order_by(TrafficRecord.observed_at.asc())
        )
        if dataset_name:
            stmt = stmt.where(TrafficRecord.dataset_name == dataset_name)
        if city:
            stmt = stmt.where(RoadSegment.city == city)
        results = session.execute(stmt).all()
        if not results:
            return pd.DataFrame()
        records = []
        for tr, seg in results:
            records.append(
                {
                    "record_id": tr.id,
                    "road_segment_id": seg.id,
                    "segment_code": seg.segment_code,
                    "road_name": seg.road_name,
                    "area_name": seg.area_name,
                    "city": seg.city,
                    "road_category": seg.road_category,
                    "free_flow_speed_kmh": seg.free_flow_speed_kmh,
                    "lanes": seg.lanes,
                    "length_km": seg.length_km,
                    "start_lat": seg.start_lat,
                    "start_lon": seg.start_lon,
                    "end_lat": seg.end_lat,
                    "end_lon": seg.end_lon,
                    "geometry_geojson": seg.geometry_geojson,
                    "observed_at": tr.observed_at,
                    "traffic_volume": tr.traffic_volume,
                    "average_speed_kmh": tr.average_speed_kmh,
                    "congestion_index": tr.congestion_index,
                    "congestion_level": tr.congestion_level,
                    "rainfall_mm": tr.rainfall_mm,
                    "weather_condition": tr.weather_condition,
                    "temperature_c": tr.temperature_c,
                    "is_synthetic": tr.is_synthetic,
                    "dataset_name": tr.dataset_name,
                }
            )
        df = pd.DataFrame(records)
        df["observed_at"] = pd.to_datetime(df["observed_at"], utc=True, errors="coerce")
        return df


def list_datasets(engine: Engine | None = None) -> list[str]:
    """Return distinct dataset names currently stored in traffic_records."""
    with get_session(engine) as session:
        stmt = select(TrafficRecord.dataset_name).distinct()
        return sorted(session.scalars(stmt).all())


def bulk_import_traffic_data(
    segments_df: pd.DataFrame,
    traffic_df: pd.DataFrame,
    dataset_name: str,
    source_filename: str,
    source_type: str = "DEMO_SYNTHETIC",
    validation_summary: dict[str, Any] | None = None,
    replace_dataset: bool = False,
    engine: Engine | None = None,
) -> int:
    """Transactionally upsert road segments, insert traffic records, and log an import job."""
    with get_session(engine) as session:
        if replace_dataset:
            existing = session.scalars(
                select(TrafficRecord).where(TrafficRecord.dataset_name == dataset_name)
            ).all()
            for item in existing:
                session.delete(item)
            session.flush()

        job = DataImportJob(
            dataset_name=dataset_name,
            source_filename=source_filename,
            source_type=source_type,
            rows_total=int(len(traffic_df)),
            rows_imported=int(len(traffic_df)),
            rows_rejected=int((validation_summary or {}).get("rejected_rows", 0)),
            validation_summary_json=validation_summary or {},
            status="completed",
        )
        session.add(job)
        session.flush()

        existing_segments = {
            seg.segment_code: seg
            for seg in session.scalars(select(RoadSegment)).all()
        }

        for row in segments_df.to_dict(orient="records"):
            code = str(row["segment_code"])
            if code in existing_segments:
                seg = existing_segments[code]
                seg.road_name = str(row["road_name"])
                seg.area_name = str(row.get("area_name", row.get("city", "Chennai")))
                seg.city = str(row.get("city", "Chennai"))
                seg.road_category = str(row.get("road_category", "Arterial"))
                seg.free_flow_speed_kmh = float(row.get("free_flow_speed_kmh", 60.0))
                seg.lanes = int(row.get("lanes", 2))
                seg.length_km = float(row.get("length_km", 1.5))
                seg.start_lat = float(row["start_lat"])
                seg.start_lon = float(row["start_lon"])
                seg.end_lat = float(row["end_lat"])
                seg.end_lon = float(row["end_lon"])
                seg.geometry_geojson = row.get("geometry_geojson")
                seg.data_source_type = source_type
            else:
                seg = RoadSegment(
                    segment_code=code,
                    road_name=str(row["road_name"]),
                    area_name=str(row.get("area_name", row.get("city", "Chennai"))),
                    city=str(row.get("city", "Chennai")),
                    road_category=str(row.get("road_category", "Arterial")),
                    free_flow_speed_kmh=float(row.get("free_flow_speed_kmh", 60.0)),
                    lanes=int(row.get("lanes", 2)),
                    length_km=float(row.get("length_km", 1.5)),
                    start_lat=float(row["start_lat"]),
                    start_lon=float(row["start_lon"]),
                    end_lat=float(row["end_lat"]),
                    end_lon=float(row["end_lon"]),
                    geometry_geojson=row.get("geometry_geojson"),
                    data_source_type=source_type,
                )
                session.add(seg)
                existing_segments[code] = seg

        session.flush()

        traffic_objects: list[TrafficRecord] = []
        weather_cache: dict[tuple[str, datetime], WeatherRecord] = {}
        for row in traffic_df.to_dict(orient="records"):
            code = str(row["segment_code"])
            seg = existing_segments[code]
            obs_ts = pd.to_datetime(row["observed_at"], utc=True).to_pydatetime()
            rain = None if pd.isna(row.get("rainfall_mm")) else float(row["rainfall_mm"])
            temp = None if pd.isna(row.get("temperature_c")) else float(row["temperature_c"])
            cond = None if pd.isna(row.get("weather_condition")) else str(row["weather_condition"])

            traffic_objects.append(
                TrafficRecord(
                    road_segment_id=seg.id,
                    observed_at=obs_ts,
                    traffic_volume=int(row["traffic_volume"]),
                    average_speed_kmh=float(row["average_speed_kmh"]),
                    congestion_index=float(row["congestion_index"]),
                    congestion_level=str(row["congestion_level"]),
                    rainfall_mm=rain,
                    weather_condition=cond,
                    temperature_c=temp,
                    is_synthetic=bool(row.get("is_synthetic", source_type == "DEMO_SYNTHETIC")),
                    dataset_name=dataset_name,
                    import_job_id=job.id,
                )
            )
            if temp is not None or rain is not None or cond is not None:
                key = (seg.city, obs_ts)
                if key not in weather_cache:
                    weather_cache[key] = WeatherRecord(
                        city=seg.city,
                        observed_at=obs_ts,
                        temperature_c=temp,
                        condition=cond,
                        rainfall_mm=rain,
                        source=source_type,
                    )

        session.bulk_save_objects(traffic_objects)
        if weather_cache:
            session.bulk_save_objects(list(weather_cache.values()))
        session.add(
            AuditLog(
                event_type="DATASET_IMPORT",
                actor="system",
                details=f"Imported {len(traffic_objects)} traffic records into '{dataset_name}' from {source_filename}.",
                metadata_json={"job_id": job.id, "source_type": source_type},
            )
        )
        return int(job.id)


def save_model_version(
    model_name: str,
    version: str,
    algorithm: str,
    dataset_name: str,
    training_observations: int,
    test_observations: int,
    forecast_horizon_minutes: int,
    metrics: dict[str, Any],
    feature_list: list[str],
    artifact_path: str,
    set_active: bool = True,
    engine: Engine | None = None,
) -> int:
    """Register a trained model version in the database."""
    with get_session(engine) as session:
        if set_active:
            for existing in session.scalars(select(ModelVersion).where(ModelVersion.status == "active")).all():
                existing.status = "archived"

        mv = ModelVersion(
            model_name=model_name,
            version=version,
            algorithm=algorithm,
            dataset_name=dataset_name,
            training_observations=training_observations,
            test_observations=test_observations,
            forecast_horizon_minutes=forecast_horizon_minutes,
            accuracy=float(metrics.get("accuracy", 0.0)),
            macro_f1=float(metrics.get("macro_f1", 0.0)),
            weighted_f1=float(metrics.get("weighted_f1", 0.0)),
            precision_macro=float(metrics.get("precision_macro", 0.0)),
            recall_macro=float(metrics.get("recall_macro", 0.0)),
            metrics_json=metrics,
            feature_list=feature_list,
            artifact_path=artifact_path,
            status="active" if set_active else "candidate",
        )
        session.add(mv)
        session.flush()
        session.add(
            AuditLog(
                event_type="MODEL_TRAINED",
                actor="system",
                details=f"Trained {model_name} ({version}) with accuracy={mv.accuracy:.4f}, macro_f1={mv.macro_f1:.4f}.",
                metadata_json={"model_version_id": mv.id, "algorithm": algorithm},
            )
        )
        return int(mv.id)


def list_model_versions(engine: Engine | None = None) -> pd.DataFrame:
    """Return all registered model versions ordered by most recent."""
    with get_session(engine) as session:
        rows = session.scalars(select(ModelVersion).order_by(desc(ModelVersion.trained_at))).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(
            [
                {
                    "id": m.id,
                    "model_name": m.model_name,
                    "version": m.version,
                    "algorithm": m.algorithm,
                    "dataset_name": m.dataset_name,
                    "training_observations": m.training_observations,
                    "test_observations": m.test_observations,
                    "forecast_horizon_minutes": m.forecast_horizon_minutes,
                    "accuracy": m.accuracy,
                    "macro_f1": m.macro_f1,
                    "weighted_f1": m.weighted_f1,
                    "precision_macro": m.precision_macro,
                    "recall_macro": m.recall_macro,
                    "metrics_json": m.metrics_json,
                    "feature_list": m.feature_list,
                    "artifact_path": m.artifact_path,
                    "status": m.status,
                    "trained_at": m.trained_at,
                }
                for m in rows
            ]
        )


def set_active_model_version(model_version_id: int, engine: Engine | None = None) -> None:
    """Activate a chosen model version and archive others."""
    with get_session(engine) as session:
        models = session.scalars(select(ModelVersion)).all()
        for m in models:
            m.status = "active" if m.id == model_version_id else "archived"
        session.add(
            AuditLog(
                event_type="MODEL_ACTIVATED",
                actor="user",
                details=f"Activated model_version_id={model_version_id}.",
            )
        )


def save_prediction_record(
    road_segment_id: int,
    model_version_id: int | None,
    horizon_minutes: int,
    predicted_level: str,
    probabilities: dict[str, float],
    confidence: float,
    input_features: dict[str, Any],
    explanation: dict[str, Any] | None = None,
    engine: Engine | None = None,
) -> int:
    """Persist a forecast prediction."""
    with get_session(engine) as session:
        pred = CongestionPrediction(
            road_segment_id=road_segment_id,
            model_version_id=model_version_id,
            horizon_minutes=horizon_minutes,
            predicted_level=predicted_level,
            probabilities_json=probabilities,
            confidence=confidence,
            input_features_json=input_features,
            explanation_json=explanation or {},
        )
        session.add(pred)
        session.flush()
        return int(pred.id)


def list_recent_predictions(limit: int = 50, engine: Engine | None = None) -> pd.DataFrame:
    """Return recent saved predictions joined with road names."""
    with get_session(engine) as session:
        stmt = (
            select(CongestionPrediction, RoadSegment)
            .join(RoadSegment, CongestionPrediction.road_segment_id == RoadSegment.id)
            .order_by(desc(CongestionPrediction.prediction_timestamp))
            .limit(limit)
        )
        rows = session.execute(stmt).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(
            [
                {
                    "id": p.id,
                    "road_name": seg.road_name,
                    "segment_code": seg.segment_code,
                    "horizon_minutes": p.horizon_minutes,
                    "predicted_level": p.predicted_level,
                    "confidence": p.confidence,
                    "probabilities_json": p.probabilities_json,
                    "prediction_timestamp": p.prediction_timestamp,
                }
                for p, seg in rows
            ]
        )


def save_hotspot_records(
    hotspots_df: pd.DataFrame,
    dataset_name: str,
    ci_threshold: float,
    engine: Engine | None = None,
) -> None:
    """Replace hotspot records for a dataset with freshly computed hotspots."""
    with get_session(engine) as session:
        existing = session.scalars(
            select(HotspotRecord).where(HotspotRecord.dataset_name == dataset_name)
        ).all()
        for item in existing:
            session.delete(item)
        session.flush()
        for row in hotspots_df.to_dict(orient="records"):
            session.add(
                HotspotRecord(
                    road_segment_id=int(row["road_segment_id"]),
                    dataset_name=dataset_name,
                    congested_observations=int(row["congested_observations"]),
                    total_observations=int(row["total_observations"]),
                    avg_congestion_index=float(row["avg_congestion_index"]),
                    peak_hour=int(row["peak_hour"]),
                    severity_classification=str(row["severity_classification"]),
                    ci_threshold_used=float(ci_threshold),
                )
            )


def save_scenario_simulation(
    road_segment_id: int,
    model_version_id: int | None,
    scenario_name: str,
    volume_multiplier: float,
    rainfall_override_mm: float | None,
    day_type_override: str | None,
    baseline_level: str,
    scenario_level: str,
    baseline_probabilities: dict[str, float],
    scenario_probabilities: dict[str, float],
    engine: Engine | None = None,
) -> int:
    """Persist a hypothetical scenario simulation without modifying historical traffic."""
    with get_session(engine) as session:
        sim = ScenarioSimulation(
            road_segment_id=road_segment_id,
            model_version_id=model_version_id,
            scenario_name=scenario_name,
            volume_multiplier=volume_multiplier,
            rainfall_override_mm=rainfall_override_mm,
            day_type_override=day_type_override,
            baseline_level=baseline_level,
            scenario_level=scenario_level,
            baseline_probabilities_json=baseline_probabilities,
            scenario_probabilities_json=scenario_probabilities,
        )
        session.add(sim)
        session.flush()
        return int(sim.id)


def list_import_jobs(limit: int = 20, engine: Engine | None = None) -> pd.DataFrame:
    """Return recent dataset import jobs."""
    with get_session(engine) as session:
        rows = session.scalars(select(DataImportJob).order_by(desc(DataImportJob.created_at)).limit(limit)).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(
            [
                {
                    "id": j.id,
                    "dataset_name": j.dataset_name,
                    "source_filename": j.source_filename,
                    "source_type": j.source_type,
                    "rows_total": j.rows_total,
                    "rows_imported": j.rows_imported,
                    "rows_rejected": j.rows_rejected,
                    "status": j.status,
                    "created_at": j.created_at,
                }
                for j in rows
            ]
        )
