"""Dataset schema, coordinate, timestamp, and measurement validation utilities."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from ml.congestion_labels import apply_congestion_labels


REQUIRED_TRAFFIC_COLUMNS = (
    "segment_code",
    "road_name",
    "observed_at",
    "traffic_volume",
    "average_speed_kmh",
)


@dataclass
class ValidationReport:
    """Structured validation outcome for uploaded or imported traffic datasets."""

    is_valid: bool
    total_rows: int
    valid_rows: int
    rejected_rows: int
    missing_values: dict[str, int] = field(default_factory=dict)
    duplicate_count: int = 0
    invalid_coordinates_count: int = 0
    invalid_timestamps_count: int = 0
    invalid_measurements_count: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    clean_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    rejected_df: pd.DataFrame = field(default_factory=pd.DataFrame)

    def to_summary_dict(self) -> dict[str, Any]:
        """Serialize summary metrics for database persistence."""
        return {
            "is_valid": self.is_valid,
            "total_rows": self.total_rows,
            "valid_rows": self.valid_rows,
            "rejected_rows": self.rejected_rows,
            "missing_values": self.missing_values,
            "duplicate_count": self.duplicate_count,
            "invalid_coordinates_count": self.invalid_coordinates_count,
            "invalid_timestamps_count": self.invalid_timestamps_count,
            "invalid_measurements_count": self.invalid_measurements_count,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def validate_traffic_dataframe(
    raw_df: pd.DataFrame,
    column_mapping: dict[str, str] | None = None,
) -> ValidationReport:
    """Validate and clean a traffic DataFrame without silently accepting invalid rows."""
    if raw_df is None or raw_df.empty:
        return ValidationReport(
            is_valid=False,
            total_rows=0,
            valid_rows=0,
            rejected_rows=0,
            errors=["Dataset is empty."],
        )

    df = raw_df.copy()
    if column_mapping:
        rename_map = {src: dst for dst, src in column_mapping.items() if src and src in df.columns}
        df = df.rename(columns=rename_map)

    missing_cols = [c for c in REQUIRED_TRAFFIC_COLUMNS if c not in df.columns]
    if missing_cols:
        return ValidationReport(
            is_valid=False,
            total_rows=len(df),
            valid_rows=0,
            rejected_rows=len(df),
            errors=[f"Missing required columns: {', '.join(missing_cols)}"],
            rejected_df=df,
        )

    total_rows = len(df)
    missing_values = {col: int(df[col].isna().sum()) for col in df.columns if df[col].isna().sum() > 0}

    # Timestamp validation
    parsed_ts = pd.to_datetime(df["observed_at"], utc=True, errors="coerce")
    invalid_ts_mask = parsed_ts.isna()
    df["observed_at"] = parsed_ts

    # Measurement validation
    df["traffic_volume"] = pd.to_numeric(df["traffic_volume"], errors="coerce")
    df["average_speed_kmh"] = pd.to_numeric(df["average_speed_kmh"], errors="coerce")
    if "free_flow_speed_kmh" not in df.columns:
        df["free_flow_speed_kmh"] = 60.0
    else:
        df["free_flow_speed_kmh"] = pd.to_numeric(df["free_flow_speed_kmh"], errors="coerce").fillna(60.0)

    invalid_meas_mask = (
        df["traffic_volume"].isna()
        | (df["traffic_volume"] < 0)
        | df["average_speed_kmh"].isna()
        | (df["average_speed_kmh"] < 0)
        | (df["average_speed_kmh"] > 180)
        | (df["free_flow_speed_kmh"] <= 0)
    )

    # Coordinate validation (if coordinate columns exist)
    invalid_coord_mask = pd.Series(False, index=df.index)
    for lat_col in ("start_lat", "end_lat"):
        if lat_col in df.columns:
            lat_vals = pd.to_numeric(df[lat_col], errors="coerce")
            invalid_coord_mask |= lat_vals.isna() | (lat_vals < -90) | (lat_vals > 90)
            df[lat_col] = lat_vals
    for lon_col in ("start_lon", "end_lon"):
        if lon_col in df.columns:
            lon_vals = pd.to_numeric(df[lon_col], errors="coerce")
            invalid_coord_mask |= lon_vals.isna() | (lon_vals < -180) | (lon_vals > 180)
            df[lon_col] = lon_vals

    # Missing required string identifiers
    invalid_id_mask = (
        df["segment_code"].isna()
        | (df["segment_code"].astype(str).str.strip() == "")
        | df["road_name"].isna()
        | (df["road_name"].astype(str).str.strip() == "")
    )

    # Duplicate detection
    dup_mask = df.duplicated(subset=["segment_code", "observed_at"], keep="first")

    reject_mask = invalid_ts_mask | invalid_meas_mask | invalid_coord_mask | invalid_id_mask | dup_mask
    rejected_df = df.loc[reject_mask].copy()
    clean_df = df.loc[~reject_mask].copy()

    # Fill optional defaults on clean_df
    if "city" not in clean_df.columns:
        clean_df["city"] = "Tirunelveli (Palayamkottai)"
    if "area_name" not in clean_df.columns:
        clean_df["area_name"] = clean_df["city"]
    if "road_category" not in clean_df.columns:
        clean_df["road_category"] = "Arterial"
    if "lanes" not in clean_df.columns:
        clean_df["lanes"] = 2
    if "length_km" not in clean_df.columns:
        clean_df["length_km"] = 1.5

    # Default coordinates only if not provided in uploaded CSV
    for col, default_val in (
        ("start_lat", 8.7155),
        ("start_lon", 77.7488),
        ("end_lat", 8.7220),
        ("end_lon", 77.7545),
    ):
        if col not in clean_df.columns:
            clean_df[col] = default_val

    clean_df = apply_congestion_labels(clean_df)

    warnings: list[str] = []
    if int(dup_mask.sum()) > 0:
        warnings.append(f"Removed {int(dup_mask.sum())} duplicate (segment_code, observed_at) rows.")
    if int(invalid_ts_mask.sum()) > 0:
        warnings.append(f"Rejected {int(invalid_ts_mask.sum())} rows with invalid timestamps.")
    if int(invalid_meas_mask.sum()) > 0:
        warnings.append(f"Rejected {int(invalid_meas_mask.sum())} rows with invalid speed/volume measurements.")
    if int(invalid_coord_mask.sum()) > 0:
        warnings.append(f"Rejected {int(invalid_coord_mask.sum())} rows with out-of-range coordinates.")

    errors: list[str] = []
    if clean_df.empty:
        errors.append("No valid rows remained after validation.")

    return ValidationReport(
        is_valid=len(clean_df) > 0 and len(errors) == 0,
        total_rows=total_rows,
        valid_rows=len(clean_df),
        rejected_rows=len(rejected_df),
        missing_values=missing_values,
        duplicate_count=int(dup_mask.sum()),
        invalid_coordinates_count=int(invalid_coord_mask.sum()),
        invalid_timestamps_count=int(invalid_ts_mask.sum()),
        invalid_measurements_count=int(invalid_meas_mask.sum()),
        errors=errors,
        warnings=warnings,
        clean_df=clean_df.reset_index(drop=True),
        rejected_df=rejected_df.reset_index(drop=True),
    )
