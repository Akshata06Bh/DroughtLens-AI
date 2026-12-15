"""Tests for ML target leakage prevention, model persistence, and prediction validity."""

import json
import sys
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import MODELS_DIR, TABLES_DIR


def test_no_target_leakage_in_classifier_or_regressor():
    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    clf_feats = set(meta["classification"]["input_features"])
    assert "Drought_Index" not in clf_feats
    assert "Drought_Severity_Code" not in clf_feats
    assert "Rainfall_Anomaly_pct" not in clf_feats

    reg_excluded = set(meta["regression"]["excluded_leakage_columns"])
    assert {"Production_tonnes", "Cultivated_Area_ha"}.issubset(reg_excluded)


def test_cart_manual_matches_sklearn():
    clf_res = json.loads((TABLES_DIR / "classification_results.json").read_text(encoding="utf-8"))
    ed = clf_res["educational_tree_demos"]
    assert ed["cart_best_split"] == "Soil == Dry"
    assert "Soil_Dry" in ed["sklearn_cart_verification"]


def test_persisted_models_predict_valid_outputs():
    clf = joblib.load(MODELS_DIR / "drought_classifier.joblib")
    reg = joblib.load(MODELS_DIR / "yield_regressor.joblib")

    sample_c = pd.DataFrame([{
        "District": "Solapur", "Month": 7, "Season": "Kharif",
        "Rainfall_mm": 65.0, "Temperature_C": 28.5, "Temp_Max_C": 33.5, "Temp_Min_C": 23.5,
        "Humidity_pct": 62.0, "Soil_Moisture_pct": 54.0,
        "Solar_Radiation_MJ_m2_day": 17.0, "Diurnal_Temp_Range_C": 10.0,
    }])
    pred_c = clf.predict(sample_c)[0]
    assert pred_c in {"Low", "Moderate", "High"}

    sample_r = pd.DataFrame([{
        "District": "Pune", "Season": "Kharif", "Crop_Name": "Soybean",
        "Seasonal_Rainfall_mm": 650.0, "Mean_Temperature_C": 25.5,
        "Mean_Humidity_pct": 76.0, "Mean_Soil_Moisture_pct": 75.0,
        "Mean_Solar_Rad_MJ": 16.0, "Synthetic_NDVI_Proxy": 0.62,
    }])
    pred_r = float(reg.predict(sample_r)[0])
    assert 0.1 < pred_r < 10.0
