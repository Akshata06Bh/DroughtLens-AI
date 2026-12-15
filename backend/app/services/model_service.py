"""
Online Model Inference Service (loads persisted joblib pipelines once; never retrains per request).
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config.settings import MODELS_DIR, MONTH_SEASON_MAP
from src.explainability.xai_engine import explain_drought_prediction, explain_yield_prediction
from src.simulation.scenario_simulator import get_training_bounds, run_scenario_simulation


@lru_cache(maxsize=1)
def get_drought_model():
    path = MODELS_DIR / "drought_classifier.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Persisted drought classifier not found at {path}. Run pipeline first.")
    return joblib.load(path)


@lru_cache(maxsize=1)
def get_yield_model():
    path = MODELS_DIR / "yield_regressor.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Persisted yield regressor not found at {path}. Run pipeline first.")
    return joblib.load(path)


def get_model_metadata() -> dict:
    path = MODELS_DIR / "model_metadata.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def predict_drought(payload: dict) -> dict:
    # Ensure model loads cleanly from cache
    _ = get_drought_model()
    temp = float(payload["temperature_c"])
    tmax = float(payload["temp_max_c"]) if payload.get("temp_max_c") is not None else round(temp + 5.2, 2)
    tmin = float(payload["temp_min_c"]) if payload.get("temp_min_c") is not None else round(temp - 5.2, 2)
    month = int(payload["month"])
    season = MONTH_SEASON_MAP[month]

    model_input = {
        "District": payload["district"],
        "Month": month,
        "Season": season,
        "Rainfall_mm": float(payload["rainfall_mm"]),
        "Temperature_C": temp,
        "Temp_Max_C": tmax,
        "Temp_Min_C": tmin,
        "Humidity_pct": float(payload["humidity_pct"]),
        "Soil_Moisture_pct": float(payload["soil_moisture_pct"]),
        "Solar_Radiation_MJ_m2_day": float(payload["solar_radiation_mj_m2_day"]),
        "Diurnal_Temp_Range_C": round(max(0.5, tmax - tmin), 2),
    }

    explanation = explain_drought_prediction(model_input)
    bounds = get_training_bounds()["monthly"]
    warnings = []
    for k, m_col in [
        ("rainfall_mm", "Rainfall_mm"),
        ("temperature_c", "Temperature_C"),
        ("humidity_pct", "Humidity_pct"),
        ("soil_moisture_pct", "Soil_Moisture_pct"),
    ]:
        val = float(payload[k])
        if val < bounds[m_col]["min"] or val > bounds[m_col]["max"]:
            warnings.append(f"{m_col}={val} is outside training range [{bounds[m_col]['min']}, {bounds[m_col]['max']}].")

    meta = get_model_metadata().get("classification", {})
    return {
        "model_used": meta.get("selected_model", "Drought Classifier"),
        "season": season,
        "input_features": model_input,
        "predicted_severity": explanation["predicted_severity"],
        "class_probabilities": explanation["probabilities"],
        "feature_contributions": explanation["contributions"],
        "explanation_summary": explanation["explanation_summary"],
        "out_of_distribution_warnings": warnings,
        "disclaimer": "Analytical current-condition severity estimate based on dataset-tertile thresholds, NOT an official government/IMD drought declaration.",
    }


def predict_yield(payload: dict) -> dict:
    _ = get_yield_model()
    model_input = {
        "District": payload["district"],
        "Season": payload["season"],
        "Crop_Name": payload["crop_name"],
        "Seasonal_Rainfall_mm": float(payload["seasonal_rainfall_mm"]),
        "Mean_Temperature_C": float(payload["mean_temperature_c"]),
        "Mean_Humidity_pct": float(payload["mean_humidity_pct"]),
        "Mean_Soil_Moisture_pct": float(payload["mean_soil_moisture_pct"]),
        "Mean_Solar_Rad_MJ": float(payload["mean_solar_rad_mj"]),
        "Synthetic_NDVI_Proxy": float(payload["synthetic_ndvi_proxy"]),
    }

    explanation = explain_yield_prediction(model_input)
    bounds = get_training_bounds()["seasonal"]
    warnings = []
    for k, s_col in [
        ("seasonal_rainfall_mm", "Seasonal_Rainfall_mm"),
        ("mean_temperature_c", "Mean_Temperature_C"),
        ("mean_humidity_pct", "Mean_Humidity_pct"),
        ("mean_soil_moisture_pct", "Mean_Soil_Moisture_pct"),
        ("synthetic_ndvi_proxy", "Synthetic_NDVI_Proxy"),
    ]:
        val = float(payload[k])
        if val < bounds[s_col]["min"] or val > bounds[s_col]["max"]:
            warnings.append(f"{s_col}={val} is outside training range [{bounds[s_col]['min']}, {bounds[s_col]['max']}].")

    meta = get_model_metadata().get("regression", {})
    return {
        "model_used": meta.get("selected_model", "Yield Regressor"),
        "unit": "tonnes/ha",
        "is_synthetic_model": True,
        "input_features": model_input,
        "predicted_yield_ton_ha": explanation["predicted_yield_ton_ha"],
        "feature_contributions": explanation["contributions"],
        "explanation_summary": explanation["explanation_summary"],
        "out_of_distribution_warnings": warnings,
        "disclaimer": "Crop yield prediction comes from the separately labelled synthetic agronomic demonstration model, NOT official agricultural survey forecasts.",
    }
