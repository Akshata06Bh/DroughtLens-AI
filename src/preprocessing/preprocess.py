"""
Phase 2: Reproducible Data Cleaning, Feature Engineering & Integration Pipeline.

Separates general data cleaning from model-specific scaling (scaling parameters
for ML are fitted strictly inside training pipelines during Phase 12).
Maintains separate monthly climate and seasonal crop yield datasets, and creates
an integrated seasonal dataset only at compatible (District, Year, Season) grain.
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    CLIMATE_RAW_FILE,
    CROP_YIELD_PROCESSED_FILE,
    CROP_YIELD_RAW_FILE,
    DROUGHT_HIGH_PERCENTILE,
    DROUGHT_LOW_PERCENTILE,
    FIGURES_DIR,
    INTEGRATED_SEASONAL_FILE,
    METADATA_DIR,
    MONTH_QUARTER_MAP,
    MONTH_SEASON_MAP,
    PROCESSED_DIR,
    TRAIN_END_YEAR,
)
from src.preprocessing.data_quality import generate_full_quality_report


def compute_analytical_drought_index(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Compute a transparent, project-specific analytical Drought_Index (0 to 5)
    using district-month climatological baselines fitted ONLY on the training
    years (<= TRAIN_END_YEAR) to prevent future temporal leakage.
    """
    out = df.copy()
    train_mask = out["Year"] <= TRAIN_END_YEAR
    train_df = out.loc[train_mask]

    # Fit regional month climatology strictly on training years (2015-2022)
    # Using Month-level regional baseline captures both seasonal cycle and
    # genuine spatial moisture deficit (e.g. Scarcity Zone vs Western Ghats).
    stats = (
        train_df.groupby(["Month"], as_index=False)
        .agg(
            rain_mu=("Rainfall_mm", "mean"),
            rain_sd=("Rainfall_mm", "std"),
            temp_mu=("Temperature_C", "mean"),
            temp_sd=("Temperature_C", "std"),
            hum_mu=("Humidity_pct", "mean"),
            hum_sd=("Humidity_pct", "std"),
            sm_mu=("Soil_Moisture_pct", "mean"),
            sm_sd=("Soil_Moisture_pct", "std"),
        )
    )
    # Safe std floors for near-zero dry-month rainfall variance
    stats["rain_sd"] = stats["rain_sd"].fillna(1.0).clip(lower=10.0)
    stats["temp_sd"] = stats["temp_sd"].fillna(1.0).clip(lower=0.8)
    stats["hum_sd"] = stats["hum_sd"].fillna(1.0).clip(lower=3.0)
    stats["sm_sd"] = stats["sm_sd"].fillna(1.0).clip(lower=3.0)

    out = out.merge(stats, on=["Month"], how="left")

    z_rain_def = (out["rain_mu"] - out["Rainfall_mm"]) / out["rain_sd"]
    z_temp_exc = (out["Temperature_C"] - out["temp_mu"]) / out["temp_sd"]
    z_hum_def = (out["hum_mu"] - out["Humidity_pct"]) / out["hum_sd"]
    z_sm_def = (out["sm_mu"] - out["Soil_Moisture_pct"]) / out["sm_sd"]

    anom_stress = 0.35 * z_rain_def + 0.20 * z_temp_exc + 0.20 * z_hum_def + 0.25 * z_sm_def
    abs_aridity = (
        0.40 * np.maximum(0.0, (60.0 - out["Rainfall_mm"]) / 60.0)
        + 0.35 * np.maximum(0.0, (75.0 - out["Soil_Moisture_pct"]) / 35.0)
        + 0.25 * np.maximum(0.0, (out["Temperature_C"] - 22.0) / 14.0)
    )

    out["Rainfall_Anomaly_pct"] = np.where(
        out["rain_mu"] > 1.0,
        ((out["Rainfall_mm"] - out["rain_mu"]) / out["rain_mu"]) * 100.0,
        0.0,
    ).round(2)

    out["Drought_Index"] = np.clip(2.0 + 0.85 * anom_stress + 1.15 * (abs_aridity - 0.55), 0.0, 5.0).round(3)

    # Drop temporary baseline columns
    out = out.drop(columns=["rain_mu", "rain_sd", "temp_mu", "temp_sd", "hum_mu", "hum_sd", "sm_mu", "sm_sd"])

    # Compute percentile thresholds strictly on training split
    train_di = out.loc[out["Year"] <= TRAIN_END_YEAR, "Drought_Index"].dropna()
    p33 = float(np.percentile(train_di, DROUGHT_LOW_PERCENTILE))
    p67 = float(np.percentile(train_di, DROUGHT_HIGH_PERCENTILE))

    def classify_severity(val: float) -> tuple[str, int]:
        if val <= p33:
            return "Low", 0
        if val >= p67:
            return "High", 2
        return "Moderate", 1

    labels_codes = out["Drought_Index"].apply(classify_severity)
    out["Drought_Severity_Label"] = labels_codes.apply(lambda x: x[0])
    out["Drought_Severity_Code"] = labels_codes.apply(lambda x: x[1])

    thresholds = {
        "method": "Analytical composite anomaly + moisture aridity index; tertile thresholds fitted on 2015-2022 training years",
        "disclaimer": "Relative dataset-based severity categories, NOT official government/IMD drought declarations.",
        "train_years": f"2015-{TRAIN_END_YEAR}",
        "p33_low_cutoff": round(p33, 4),
        "p67_high_cutoff": round(p67, 4),
    }
    return out, thresholds


def generate_preprocessing_figures(climate_df: pd.DataFrame) -> None:
    """Create missing-value and outlier diagnostic plots."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Missing values summary bar chart
    miss = climate_df.isna().sum()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(miss.index.tolist(), miss.values, color="#174D3C")
    ax.set_title("Missing Value Audit — Monthly Climate Dataset (NASA POWER)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Missing Record Count")
    ax.set_xlim(0, max(5, int(miss.max()) + 1))
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "preprocessing_missing_values.png", dpi=150)
    plt.close(fig)

    # 2. Outlier Boxplot across core meteorological variables
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.5))
    cols = [
        ("Rainfall_mm", "Rainfall (mm)"),
        ("Temperature_C", "Temperature (°C)"),
        ("Humidity_pct", "Humidity (%)"),
        ("Soil_Moisture_pct", "Soil Moisture (%)"),
    ]
    for ax, (col, label) in zip(axes, cols):
        ax.boxplot(climate_df[col].dropna(), patch_artist=True, boxprops=dict(facecolor="#789C85", color="#174D3C"))
        ax.set_title(label, fontsize=10, fontweight="bold")
        ax.set_xticks([])
        ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.suptitle("IQR Outlier Inspection (Valid Extremes Retained)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "preprocessing_outliers_boxplot.png", dpi=150)
    plt.close(fig)


def run_preprocessing() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Execute complete Phase 2 preprocessing pipeline."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    climate_raw = pd.read_csv(CLIMATE_RAW_FILE)
    crop_raw = pd.read_csv(CROP_YIELD_RAW_FILE)

    # Clean & standardize monthly climate data
    climate = climate_raw.drop_duplicates(subset=["District", "Year", "Month"], keep="first").copy()
    climate["District"] = climate["District"].astype(str).str.strip()
    climate["Quarter"] = climate["Month"].map(MONTH_QUARTER_MAP)
    climate["Season"] = climate["Month"].map(MONTH_SEASON_MAP)
    climate["Observation_Date"] = pd.to_datetime(
        climate["Year"].astype(str) + "-" + climate["Month"].astype(str).str.zfill(2) + "-01"
    ).dt.strftime("%Y-%m-%d")
    climate["Diurnal_Temp_Range_C"] = (climate["Temp_Max_C"] - climate["Temp_Min_C"]).round(2)

    # Handle any hypothetical missing numeric values cleanly (if any exist)
    for col in ["Rainfall_mm", "Temperature_C", "Temp_Max_C", "Temp_Min_C", "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day"]:
        if climate[col].isna().any():
            climate[col] = climate.groupby(["District", "Month"])[col].transform(lambda s: s.fillna(s.median()))

    climate, thresholds = compute_analytical_drought_index(climate)
    climate = climate.sort_values(["District", "Year", "Month"]).reset_index(drop=True)
    climate.to_csv(CLIMATE_PROCESSED_FILE, index=False)

    # Save thresholds metadata
    with open(METADATA_DIR / "thresholds.json", "w", encoding="utf-8") as f:
        json.dump(thresholds, f, indent=2)

    # Clean seasonal crop yield demonstration dataset
    crop = crop_raw.drop_duplicates(subset=["District", "Year", "Season", "Crop_Name"], keep="first").copy()
    crop["District"] = crop["District"].astype(str).str.strip()
    crop["Season"] = crop["Season"].astype(str).str.strip()
    crop = crop.sort_values(["District", "Year", "Season", "Crop_Name"]).reset_index(drop=True)
    crop.to_csv(CROP_YIELD_PROCESSED_FILE, index=False)

    # Scientifically compatible seasonal integration (District x Year x Season)
    seasonal_climate = (
        climate.groupby(["District", "Year", "Season"], as_index=False)
        .agg(
            Seasonal_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Temp_Max_C=("Temp_Max_C", "mean"),
            Mean_Temp_Min_C=("Temp_Min_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
            Mean_Solar_Rad_MJ=("Solar_Radiation_MJ_m2_day", "mean"),
            Mean_Drought_Index=("Drought_Index", "mean"),
            High_Drought_Months=("Drought_Severity_Code", lambda s: int((s == 2).sum())),
        )
    )
    for c in ["Seasonal_Rainfall_mm", "Mean_Temperature_C", "Mean_Temp_Max_C", "Mean_Temp_Min_C", "Mean_Humidity_pct", "Mean_Soil_Moisture_pct", "Mean_Solar_Rad_MJ", "Mean_Drought_Index"]:
        seasonal_climate[c] = seasonal_climate[c].round(3)

    integrated = crop.merge(seasonal_climate, on=["District", "Year", "Season"], how="inner")
    integrated.to_csv(INTEGRATED_SEASONAL_FILE, index=False)

    generate_full_quality_report(climate_raw, crop_raw, climate, crop)
    generate_preprocessing_figures(climate)

    print(f"[OK] Processed climate saved ({climate.shape}) -> {CLIMATE_PROCESSED_FILE}")
    print(f"[OK] Processed crop yield saved ({crop.shape}) -> {CROP_YIELD_PROCESSED_FILE}")
    print(f"[OK] Integrated seasonal saved ({integrated.shape}) -> {INTEGRATED_SEASONAL_FILE}")
    print(f"[OK] Drought severity distribution:\n{climate['Drought_Severity_Label'].value_counts().to_string()}")
    return climate, crop, integrated


if __name__ == "__main__":
    run_preprocessing()
