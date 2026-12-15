"""
Phase 15: What-If Climate Scenario Simulator.
Allows users to perturb climate inputs around a District-Season historical baseline,
evaluates both the Drought Severity Classifier and Crop Yield Regressor,
checks training distribution bounds (OOD warnings), and returns explanations.

Clearly labels outputs as hypothetical model sensitivity estimates, NOT causal proofs.
"""

import sys
from pathlib import Path
from typing import Dict, List

import joblib
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    INTEGRATED_SEASONAL_FILE,
    MODELS_DIR,
    MONTH_SEASON_MAP,
    TRAIN_END_YEAR,
)
from src.explainability.xai_engine import explain_drought_prediction, explain_yield_prediction


def get_training_bounds() -> dict:
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)
    c_tr = climate[climate["Year"] <= TRAIN_END_YEAR]
    s_tr = seasonal[seasonal["Year"] <= TRAIN_END_YEAR]

    bounds = {"monthly": {}, "seasonal": {}}
    for col in ["Rainfall_mm", "Temperature_C", "Temp_Max_C", "Temp_Min_C", "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day"]:
        bounds["monthly"][col] = {
            "min": round(float(c_tr[col].min()), 2),
            "max": round(float(c_tr[col].max()), 2),
            "mean": round(float(c_tr[col].mean()), 2),
        }
    for col in ["Seasonal_Rainfall_mm", "Mean_Temperature_C", "Mean_Humidity_pct", "Mean_Soil_Moisture_pct", "Mean_Solar_Rad_MJ", "Synthetic_NDVI_Proxy"]:
        bounds["seasonal"][col] = {
            "min": round(float(s_tr[col].min()), 2),
            "max": round(float(s_tr[col].max()), 2),
            "mean": round(float(s_tr[col].mean()), 2),
        }
    return bounds


def run_scenario_simulation(
    district: str,
    month: int,
    crop_name: str,
    rainfall_mm: float,
    temperature_c: float,
    humidity_pct: float,
    soil_moisture_pct: float,
    solar_radiation: float = 18.0,
    ndvi_proxy: float = 0.48,
) -> dict:
    """Compare baseline District-Month/Season conditions against simulated user perturbation."""
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)
    c_tr = climate[climate["Year"] <= TRAIN_END_YEAR]
    s_tr = seasonal[seasonal["Year"] <= TRAIN_END_YEAR]

    season = MONTH_SEASON_MAP.get(int(month), "Kharif")
    season_months_count = 5 if season in ("Kharif", "Rabi") else 2

    # Baseline for selected District + Month / Season
    base_c = c_tr[(c_tr["District"] == district) & (c_tr["Month"] == int(month))]
    if base_c.empty:
        base_c = c_tr[c_tr["District"] == district]

    base_s = s_tr[(s_tr["District"] == district) & (s_tr["Season"] == season) & (s_tr["Crop_Name"] == crop_name)]
    if base_s.empty:
        base_s = s_tr[(s_tr["District"] == district) & (s_tr["Season"] == season)]
    if base_s.empty:
        base_s = s_tr

    avg_dtr = float(base_c["Diurnal_Temp_Range_C"].mean())
    base_monthly_input = {
        "District": district,
        "Month": int(month),
        "Season": season,
        "Rainfall_mm": float(base_c["Rainfall_mm"].mean()),
        "Temperature_C": float(base_c["Temperature_C"].mean()),
        "Temp_Max_C": float(base_c["Temp_Max_C"].mean()),
        "Temp_Min_C": float(base_c["Temp_Min_C"].mean()),
        "Humidity_pct": float(base_c["Humidity_pct"].mean()),
        "Soil_Moisture_pct": float(base_c["Soil_Moisture_pct"].mean()),
        "Solar_Radiation_MJ_m2_day": float(base_c["Solar_Radiation_MJ_m2_day"].mean()),
        "Diurnal_Temp_Range_C": avg_dtr,
    }

    sim_monthly_input = {
        "District": district,
        "Month": int(month),
        "Season": season,
        "Rainfall_mm": float(rainfall_mm),
        "Temperature_C": float(temperature_c),
        "Temp_Max_C": float(temperature_c + avg_dtr / 2.0),
        "Temp_Min_C": float(temperature_c - avg_dtr / 2.0),
        "Humidity_pct": float(humidity_pct),
        "Soil_Moisture_pct": float(soil_moisture_pct),
        "Solar_Radiation_MJ_m2_day": float(solar_radiation),
        "Diurnal_Temp_Range_C": avg_dtr,
    }

    # Seasonal yield inputs (scale monthly rainfall proportionally to season length)
    base_seasonal_input = {
        "District": district,
        "Season": season,
        "Crop_Name": crop_name,
        "Seasonal_Rainfall_mm": float(base_s["Seasonal_Rainfall_mm"].mean()),
        "Mean_Temperature_C": float(base_s["Mean_Temperature_C"].mean()),
        "Mean_Humidity_pct": float(base_s["Mean_Humidity_pct"].mean()),
        "Mean_Soil_Moisture_pct": float(base_s["Mean_Soil_Moisture_pct"].mean()),
        "Mean_Solar_Rad_MJ": float(base_s["Mean_Solar_Rad_MJ"].mean()),
        "Synthetic_NDVI_Proxy": float(base_s["Synthetic_NDVI_Proxy"].mean()),
    }

    sim_seasonal_input = {
        "District": district,
        "Season": season,
        "Crop_Name": crop_name,
        "Seasonal_Rainfall_mm": float(rainfall_mm) * season_months_count,
        "Mean_Temperature_C": float(temperature_c),
        "Mean_Humidity_pct": float(humidity_pct),
        "Mean_Soil_Moisture_pct": float(soil_moisture_pct),
        "Mean_Solar_Rad_MJ": float(solar_radiation),
        "Synthetic_NDVI_Proxy": float(ndvi_proxy),
    }

    base_drought = explain_drought_prediction(base_monthly_input)
    sim_drought = explain_drought_prediction(sim_monthly_input)

    base_yield = explain_yield_prediction(base_seasonal_input)
    sim_yield = explain_yield_prediction(sim_seasonal_input)

    # Check Out-Of-Distribution warnings
    bounds = get_training_bounds()
    warnings: List[str] = []
    for col, val in [
        ("Rainfall_mm", rainfall_mm),
        ("Temperature_C", temperature_c),
        ("Humidity_pct", humidity_pct),
        ("Soil_Moisture_pct", soil_moisture_pct),
        ("Solar_Radiation_MJ_m2_day", solar_radiation),
    ]:
        b = bounds["monthly"][col]
        if val < b["min"] or val > b["max"]:
            warnings.append(f"{col}={val} falls outside historical training range [{b['min']}, {b['max']}]; prediction involves extrapolation.")

    if ndvi_proxy < bounds["seasonal"]["Synthetic_NDVI_Proxy"]["min"] or ndvi_proxy > bounds["seasonal"]["Synthetic_NDVI_Proxy"]["max"]:
        b = bounds["seasonal"]["Synthetic_NDVI_Proxy"]
        warnings.append(f"NDVI={ndvi_proxy} falls outside training range [{b['min']}, {b['max']}].")

    return {
        "disclaimer": "Hypothetical model sensitivity simulation, NOT a causal or official government forecast. Crop yield estimate comes from the synthetic agronomic demonstration model.",
        "context": {"district": district, "month": month, "season": season, "crop": crop_name},
        "baseline": {
            "monthly_inputs": {k: round(v, 2) if isinstance(v, float) else v for k, v in base_monthly_input.items()},
            "seasonal_inputs": {k: round(v, 2) if isinstance(v, float) else v for k, v in base_seasonal_input.items()},
            "drought": base_drought,
            "yield": base_yield,
        },
        "simulated": {
            "monthly_inputs": {k: round(v, 2) if isinstance(v, float) else v for k, v in sim_monthly_input.items()},
            "seasonal_inputs": {k: round(v, 2) if isinstance(v, float) else v for k, v in sim_seasonal_input.items()},
            "drought": sim_drought,
            "yield": sim_yield,
        },
        "deltas": {
            "high_drought_prob_change": round(
                sim_drought["probabilities"].get("High", 0.0) - base_drought["probabilities"].get("High", 0.0), 4
            ),
            "yield_change_ton_ha": round(
                sim_yield["predicted_yield_ton_ha"] - base_yield["predicted_yield_ton_ha"], 3
            ),
        },
        "out_of_distribution_warnings": warnings,
    }


if __name__ == "__main__":
    import json
    sample = run_scenario_simulation("Solapur", 7, "Bajra", rainfall_mm=45.0, temperature_c=31.0, humidity_pct=52.0, soil_moisture_pct=48.0)
    print(json.dumps({"deltas": sample["deltas"], "sim_drought": sample["simulated"]["drought"]["predicted_severity"], "sim_yield": sample["simulated"]["yield"]["predicted_yield_ton_ha"]}, indent=2))
