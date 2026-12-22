"""
DroughtLens AI - Central Configuration
All filesystem paths, geographical scope, analytical constants, and ML settings.
"""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Project Root & Directory Paths
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
METADATA_DIR = DATA_DIR / "metadata"
SAMPLE_DIR = DATA_DIR / "sample"

CLIMATE_RAW_FILE = RAW_DIR / "climate_monthly_raw.csv"
CLIMATE_DAILY_RAW_FILE = RAW_DIR / "climate_daily_raw.csv"
CROP_YIELD_RAW_FILE = RAW_DIR / "crop_yield_seasonal_raw.csv"
NASA_POWER_RAW_JSON = RAW_DIR / "nasa_power_raw.json"

CLIMATE_PROCESSED_FILE = PROCESSED_DIR / "climate_monthly_processed.csv"
CLIMATE_DAILY_PROCESSED_FILE = PROCESSED_DIR / "climate_daily_processed.csv"
CROP_YIELD_PROCESSED_FILE = PROCESSED_DIR / "crop_yield_seasonal_processed.csv"
INTEGRATED_SEASONAL_FILE = PROCESSED_DIR / "integrated_seasonal_dataset.csv"

DATABASE_DIR = ROOT_DIR / "database"
WAREHOUSE_DB = DATABASE_DIR / "warehouse.db"
SCHEMAS_DIR = DATABASE_DIR / "schemas"

MODELS_DIR = ROOT_DIR / "models"

OUTPUTS_DIR = ROOT_DIR / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"
REPORTS_DIR = OUTPUTS_DIR / "reports"

# ---------------------------------------------------------------------------
# Geographical & Temporal Scope (Maharashtra, India)
# ---------------------------------------------------------------------------
STATE = "Maharashtra"
COUNTRY = "India"

# Verified district headquarters coordinates (Decimal Degrees, WGS84)
DISTRICT_COORDS = {
    "Pune": {"lat": 18.5204, "lon": 73.8567, "agro_zone": "Western Maharashtra Transition / Scarcity"},
    "Solapur": {"lat": 17.6599, "lon": 75.9064, "agro_zone": "Scarcity Zone"},
    "Ahilyanagar": {"lat": 19.0948, "lon": 74.7480, "agro_zone": "Scarcity Zone"},
    "Nashik": {"lat": 19.9975, "lon": 73.7898, "agro_zone": "Sub-montane / Plain Zone"},
    "Satara": {"lat": 17.6805, "lon": 74.0183, "agro_zone": "Western Ghats / Assured & Scarcity"},
}
DISTRICTS = list(DISTRICT_COORDS.keys())

STUDY_YEAR_START = 2015
STUDY_YEAR_END = 2025

# Standard Indian agricultural seasons in Maharashtra
SEASONS = ["Kharif", "Rabi", "Zaid"]
MONTH_SEASON_MAP = {
    1: "Rabi", 2: "Rabi", 3: "Rabi",
    4: "Zaid", 5: "Zaid",
    6: "Kharif", 7: "Kharif", 8: "Kharif", 9: "Kharif", 10: "Kharif",
    11: "Rabi", 12: "Rabi",
}

MONTH_QUARTER_MAP = {
    1: "Q1", 2: "Q1", 3: "Q1",
    4: "Q2", 5: "Q2", 6: "Q2",
    7: "Q3", 8: "Q3", 9: "Q3",
    10: "Q4", 11: "Q4", 12: "Q4",
}

# Major crops per season in these 5 Maharashtra districts
CROP_CATALOG = {
    "Kharif": [
        {"crop": "Soybean", "category": "Oilseed"},
        {"crop": "Bajra", "category": "Cereal"},
        {"crop": "Cotton", "category": "Cash Crop"},
    ],
    "Rabi": [
        {"crop": "Jowar", "category": "Cereal"},
        {"crop": "Wheat", "category": "Cereal"},
        {"crop": "Gram", "category": "Pulse"},
    ],
    "Zaid": [
        {"crop": "Groundnut", "category": "Oilseed"},
    ],
}

# ---------------------------------------------------------------------------
# Analytical Drought Classification Settings
# IMPORTANT: Relative dataset-percentile severity labels for academic analysis,
# NOT official government / IMD drought declarations.
# ---------------------------------------------------------------------------
DROUGHT_SEVERITY_LABELS = {0: "Low", 1: "Moderate", 2: "High"}
DROUGHT_LOW_PERCENTILE = 33.33
DROUGHT_HIGH_PERCENTILE = 66.67

# ---------------------------------------------------------------------------
# Statistical, Association Mining & ML Settings
# ---------------------------------------------------------------------------
ALPHA = 0.05
RANDOM_SEED = 42
TRAIN_END_YEAR = 2022     # Chronological train split: 2015-2022 (8 years)
VAL_YEAR = 2023           # Chronological validation split: 2023 (1 year)
TEST_START_YEAR = 2024    # Chronological unseen test split: 2024-2025 (2 years)
CV_FOLDS = 5

MIN_SUPPORT = 0.12
MIN_CONFIDENCE = 0.55
MIN_LIFT = 1.05

# Regional Agricultural Vulnerability Index (RAVI) equal baseline weights
RAVI_WEIGHTS = {
    "rainfall_deficiency": 1.0 / 6.0,
    "temperature_stress": 1.0 / 6.0,
    "soil_moisture_deficiency": 1.0 / 6.0,
    "vegetation_stress": 1.0 / 6.0,
    "drought_frequency": 1.0 / 6.0,
    "yield_variability": 1.0 / 6.0,
}

# ---------------------------------------------------------------------------
# API Settings
# ---------------------------------------------------------------------------
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8001"))
API_PREFIX = os.getenv("API_PREFIX", "/api/v1")
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
).split(",")
