"""Data and preprocessing validation tests."""

import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    CROP_YIELD_PROCESSED_FILE,
    DISTRICTS,
    INTEGRATED_SEASONAL_FILE,
)


def test_climate_grain_and_completeness():
    df = pd.read_csv(CLIMATE_PROCESSED_FILE)
    assert len(df) == 660, "5 districts x 11 years x 12 months must equal 660 rows"
    assert df.duplicated(subset=["District", "Year", "Month"]).sum() == 0
    assert set(df["District"].unique()) == set(DISTRICTS)
    assert df["Is_Synthetic"].eq(False).all()
    assert df["Rainfall_mm"].min() >= 0
    assert df["Humidity_pct"].between(0, 100).all()
    assert df["Soil_Moisture_pct"].between(0, 100).all()


def test_crop_yield_separate_grain_and_synthetic_tag():
    crop = pd.read_csv(CROP_YIELD_PROCESSED_FILE)
    assert len(crop) == 385, "5 districts x 11 years x 7 seasonal crops must equal 385 rows"
    assert crop.duplicated(subset=["District", "Year", "Season", "Crop_Name"]).sum() == 0
    assert crop["Is_Synthetic"].eq(True).all()
    assert (crop["Crop_Yield_ton_ha"] > 0).all()


def test_integrated_seasonal_preserves_seasonal_grain():
    integ = pd.read_csv(INTEGRATED_SEASONAL_FILE)
    assert len(integ) == 385
    assert "Seasonal_Rainfall_mm" in integ.columns
