"""Backend API configuration bridging central config/settings.py."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    ALLOWED_ORIGINS,
    API_HOST,
    API_PORT,
    API_PREFIX,
    CLIMATE_PROCESSED_FILE,
    CROP_YIELD_PROCESSED_FILE,
    DEBUG,
    DISTRICTS,
    FIGURES_DIR,
    INTEGRATED_SEASONAL_FILE,
    METADATA_DIR,
    MODELS_DIR,
    REPORTS_DIR,
    SEASONS,
    TABLES_DIR,
    WAREHOUSE_DB,
)

__all__ = [
    "ROOT_DIR",
    "ALLOWED_ORIGINS",
    "API_HOST",
    "API_PORT",
    "API_PREFIX",
    "DEBUG",
    "DISTRICTS",
    "SEASONS",
    "CLIMATE_PROCESSED_FILE",
    "CROP_YIELD_PROCESSED_FILE",
    "INTEGRATED_SEASONAL_FILE",
    "METADATA_DIR",
    "MODELS_DIR",
    "REPORTS_DIR",
    "TABLES_DIR",
    "FIGURES_DIR",
    "WAREHOUSE_DB",
]
