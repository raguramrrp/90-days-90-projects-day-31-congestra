"""Central configuration and domain constants for CONGESTRA."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
DEMO_DATA_DIR = DATA_DIR / "demo"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = BASE_DIR / "models_artifacts"
ASSETS_DIR = BASE_DIR / "assets"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

for _d in (DEMO_DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, MODELS_DIR, SCREENSHOTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class CongestionThresholds:
    """Explicit, configurable Congestion Index (CI) thresholds.

    CI = ((V_free_flow - V_observed) / V_free_flow) * 100
    Note: These thresholds are configurable application defaults, not claimed as
    a universal official traffic engineering standard.
    """

    low_max: float = 25.0
    moderate_max: float = 50.0
    high_max: float = 75.0


DEFAULT_THRESHOLDS = CongestionThresholds()

CONGESTION_LEVELS = ("Low", "Moderate", "High", "Severe")

CONGESTION_COLORS = {
    "Low": "#22C55E",       # Green
    "Moderate": "#F59E0B",  # Amber / Yellow
    "High": "#F97316",      # Orange
    "Severe": "#EF4444",    # Red
}

CONGESTION_BG_COLORS = {
    "Low": "#DCFCE7",
    "Moderate": "#FEF3C7",
    "High": "#FFEDD5",
    "Severe": "#FEE2E2",
}

ROAD_CATEGORIES = (
    "Arterial",
    "Highway",
    "Collector",
    "Urban Corridor",
    "Expressway",
)

SUPPORTED_HORIZONS_MINUTES = (15, 30, 60)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'congestra.db').as_posix()}",
)

DEFAULT_CITY = os.getenv("CONGESTRA_DEFAULT_CITY", "Tirunelveli (Palayamkottai)")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()
