"""SQLAlchemy ORM models for CONGESTRA's 9-table schema."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""


class RoadSegment(Base):
    """Monitored urban road corridor or sensor segment."""

    __tablename__ = "road_segments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    segment_code = Column(String(64), unique=True, nullable=False, index=True)
    road_name = Column(String(160), nullable=False, index=True)
    area_name = Column(String(120), nullable=False, default="Chennai")
    city = Column(String(80), nullable=False, default="Chennai", index=True)
    road_category = Column(String(64), nullable=False, index=True)
    free_flow_speed_kmh = Column(Float, nullable=False)
    lanes = Column(Integer, nullable=False, default=2)
    length_km = Column(Float, nullable=False, default=1.5)
    start_lat = Column(Float, nullable=False)
    start_lon = Column(Float, nullable=False)
    end_lat = Column(Float, nullable=False)
    end_lon = Column(Float, nullable=False)
    geometry_geojson = Column(JSON, nullable=True)
    data_source_type = Column(String(32), nullable=False, default="DEMO_SYNTHETIC")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    traffic_records = relationship("TrafficRecord", back_populates="road_segment", cascade="all, delete-orphan")
    predictions = relationship("CongestionPrediction", back_populates="road_segment", cascade="all, delete-orphan")
    hotspots = relationship("HotspotRecord", back_populates="road_segment", cascade="all, delete-orphan")


class WeatherRecord(Base):
    """Weather observations aligned by timestamp and city."""

    __tablename__ = "weather_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(80), nullable=False, default="Chennai", index=True)
    observed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    temperature_c = Column(Float, nullable=True)
    condition = Column(String(64), nullable=True)
    rainfall_mm = Column(Float, nullable=True)
    humidity_pct = Column(Float, nullable=True)
    source = Column(String(64), nullable=False, default="DEMO_SYNTHETIC")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (Index("ix_weather_city_time", "city", "observed_at"),)


class TrafficRecord(Base):
    """Historical or uploaded traffic observation for a road segment."""

    __tablename__ = "traffic_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_segment_id = Column(Integer, ForeignKey("road_segments.id", ondelete="CASCADE"), nullable=False, index=True)
    observed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    traffic_volume = Column(Integer, nullable=False)
    average_speed_kmh = Column(Float, nullable=False)
    congestion_index = Column(Float, nullable=False)
    congestion_level = Column(String(24), nullable=False, index=True)
    rainfall_mm = Column(Float, nullable=True)
    weather_condition = Column(String(64), nullable=True)
    temperature_c = Column(Float, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    dataset_name = Column(String(120), nullable=False, default="Chennai Demo Traffic Network")
    import_job_id = Column(Integer, ForeignKey("data_import_jobs.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    road_segment = relationship("RoadSegment", back_populates="traffic_records")

    __table_args__ = (
        Index("ix_traffic_segment_time", "road_segment_id", "observed_at"),
        Index("ix_traffic_dataset_time", "dataset_name", "observed_at"),
    )


class ModelVersion(Base):
    """Trained ML model registry and evaluation metadata."""

    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False, index=True)
    version = Column(String(40), nullable=False)
    algorithm = Column(String(80), nullable=False)
    dataset_name = Column(String(120), nullable=False)
    training_observations = Column(Integer, nullable=False)
    test_observations = Column(Integer, nullable=False)
    forecast_horizon_minutes = Column(Integer, nullable=False, default=15)
    accuracy = Column(Float, nullable=False)
    macro_f1 = Column(Float, nullable=False)
    weighted_f1 = Column(Float, nullable=False)
    precision_macro = Column(Float, nullable=False)
    recall_macro = Column(Float, nullable=False)
    metrics_json = Column(JSON, nullable=False)
    feature_list = Column(JSON, nullable=False)
    artifact_path = Column(String(255), nullable=False)
    status = Column(String(32), nullable=False, default="active", index=True)
    trained_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    predictions = relationship("CongestionPrediction", back_populates="model_version")


class CongestionPrediction(Base):
    """Saved ML congestion prediction records."""

    __tablename__ = "congestion_predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_segment_id = Column(Integer, ForeignKey("road_segments.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version_id = Column(Integer, ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True)
    prediction_timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    horizon_minutes = Column(Integer, nullable=False, default=15)
    predicted_level = Column(String(24), nullable=False)
    probabilities_json = Column(JSON, nullable=False)
    confidence = Column(Float, nullable=False)
    input_features_json = Column(JSON, nullable=False)
    explanation_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    road_segment = relationship("RoadSegment", back_populates="predictions")
    model_version = relationship("ModelVersion", back_populates="predictions")


class DataImportJob(Base):
    """Audit trail for dataset imports and validation summaries."""

    __tablename__ = "data_import_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_name = Column(String(120), nullable=False)
    source_filename = Column(String(255), nullable=False)
    source_type = Column(String(40), nullable=False, default="UPLOADED_CSV")
    rows_total = Column(Integer, nullable=False, default=0)
    rows_imported = Column(Integer, nullable=False, default=0)
    rows_rejected = Column(Integer, nullable=False, default=0)
    validation_summary_json = Column(JSON, nullable=True)
    status = Column(String(32), nullable=False, default="completed")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class HotspotRecord(Base):
    """Detected recurring congestion hotspot summary."""

    __tablename__ = "hotspot_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_segment_id = Column(Integer, ForeignKey("road_segments.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_name = Column(String(120), nullable=False)
    congested_observations = Column(Integer, nullable=False)
    total_observations = Column(Integer, nullable=False)
    avg_congestion_index = Column(Float, nullable=False)
    peak_hour = Column(Integer, nullable=False)
    severity_classification = Column(String(24), nullable=False)
    ci_threshold_used = Column(Float, nullable=False, default=50.0)
    computed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    road_segment = relationship("RoadSegment", back_populates="hotspots")


class ScenarioSimulation(Base):
    """Hypothetical what-if traffic scenario simulations (never mutates historical data)."""

    __tablename__ = "scenario_simulations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_segment_id = Column(Integer, ForeignKey("road_segments.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version_id = Column(Integer, ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True)
    scenario_name = Column(String(120), nullable=False)
    volume_multiplier = Column(Float, nullable=False, default=1.0)
    rainfall_override_mm = Column(Float, nullable=True)
    day_type_override = Column(String(24), nullable=True)
    baseline_level = Column(String(24), nullable=False)
    scenario_level = Column(String(24), nullable=False)
    baseline_probabilities_json = Column(JSON, nullable=False)
    scenario_probabilities_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    """System audit log for imports, model training, and report exports."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String(64), nullable=False, index=True)
    actor = Column(String(80), nullable=False, default="system")
    details = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
