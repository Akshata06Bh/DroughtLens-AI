
"""
Phase 2: Reproducible Data Cleaning, Feature Engineering & Integration Pipeline.

Processes daily NASA POWER climate data separately from the existing
monthly climate and seasonal crop-yield pipeline.
Model-specific scaling remains inside training pipelines.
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
    CLIMATE_RAW_FILE,
    CLIMATE_PROCESSED_FILE,
    CLIMATE_DAILY_RAW_FILE,
    CLIMATE_DAILY_PROCESSED_FILE,
    CROP_YIELD_RAW_FILE,
    CROP_YIELD_PROCESSED_FILE,
    DROUGHT_HIGH_PERCENTILE,
    DROUGHT_LOW_PERCENTILE,
    FIGURES_DIR,
    INTEGRATED_SEASONAL_FILE,
    METADATA_DIR,
    MONTH_QUARTER_MAP,
    MONTH_SEASON_MAP,
    PROCESSED_DIR,
    REPORTS_DIR,
    TRAIN_END_YEAR,
)
from src.preprocessing.data_quality import generate_full_quality_report


def preprocess_daily_climate() -> pd.DataFrame:
    """Clean and engineer features for the separate daily climate dataset."""

    print("\n[START] Daily climate preprocessing...")

    daily = pd.read_csv(CLIMATE_DAILY_RAW_FILE)

    required_columns = [
        "District", "Date", "Rainfall_mm", "Temperature_C",
        "Temp_Max_C", "Temp_Min_C", "Humidity_pct",
        "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day",
        "Is_Synthetic",
    ]

    missing_columns = [
        col for col in required_columns if col not in daily.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Daily dataset is missing required columns: {missing_columns}"
        )

    daily["District"] = daily["District"].astype(str).str.strip()
    daily["Date"] = pd.to_datetime(daily["Date"], errors="coerce")

    daily = daily.dropna(subset=["District", "Date"])
    daily = daily.drop_duplicates(
        subset=["District", "Date"], keep="first"
    ).copy()

    daily["Year"] = daily["Date"].dt.year
    daily["Month"] = daily["Date"].dt.month
    daily["Day"] = daily["Date"].dt.day
    daily["DayOfYear"] = daily["Date"].dt.dayofyear
    daily["Season"] = daily["Month"].map(MONTH_SEASON_MAP)

    numeric_columns = [
        "Rainfall_mm",
        "Temperature_C",
        "Temp_Max_C",
        "Temp_Min_C",
        "Humidity_pct",
        "Soil_Moisture_pct",
        "Solar_Radiation_MJ_m2_day",
    ]

    for col in numeric_columns:
        daily[col] = pd.to_numeric(daily[col], errors="coerce")

        if daily[col].isna().any():
            daily[col] = daily.groupby(
                ["District", "Month"]
            )[col].transform(
                lambda values: values.fillna(values.median())
            )

            daily[col] = daily[col].fillna(daily[col].median())

    daily = daily.sort_values(
        ["District", "Date"]
    ).reset_index(drop=True)

    # Daily temperature difference.
    daily["Diurnal_Temp_Range_C"] = (
        daily["Temp_Max_C"] - daily["Temp_Min_C"]
    ).round(2)

    # Rolling rainfall totals use the current day and previous days.
    daily["Rainfall_7Day_Sum_mm"] = (
        daily.groupby("District")["Rainfall_mm"]
        .transform(lambda values: values.rolling(7, min_periods=1).sum())
        .round(2)
    )

    daily["Rainfall_30Day_Sum_mm"] = (
        daily.groupby("District")["Rainfall_mm"]
        .transform(lambda values: values.rolling(30, min_periods=1).sum())
        .round(2)
    )

    # Count invalid values without deleting valid extreme weather events.
    range_checks = {
        "Rainfall_mm": (0, 500),
        "Humidity_pct": (0, 100),
        "Soil_Moisture_pct": (0, 100),
        "Solar_Radiation_MJ_m2_day": (0, None),
    }

    range_issues = {}

    for col, limits in range_checks.items():
        lower, upper = limits
        invalid = daily[col] < lower

        if upper is not None:
            invalid = invalid | (daily[col] > upper)

        range_issues[col] = int(invalid.sum())

    # Save the processed daily dataset.
    daily.to_csv(CLIMATE_DAILY_PROCESSED_FILE, index=False)

    # Create a separate quality report for daily climate data.
    synthetic_values = (
        daily["Is_Synthetic"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    quality_report = {
        "dataset": "Daily NASA POWER climate data",
        "total_records": int(len(daily)),
        "total_columns": int(len(daily.columns)),
        "date_start": str(daily["Date"].min().date()),
        "date_end": str(daily["Date"].max().date()),
        "district_record_counts": {
            str(key): int(value)
            for key, value in daily.groupby("District").size().items()
        },
        "missing_values": {
            str(key): int(value)
            for key, value in daily.isna().sum().items()
        },
        "duplicate_district_date_records": int(
            daily.duplicated(["District", "Date"]).sum()
        ),
        "synthetic_records": int(synthetic_values.sum()),
        "range_check_issues": range_issues,
        "data_source": "NASA POWER daily Agroclimatology API",
        "note": (
            "Daily gridded estimates at selected district coordinates. "
            "Daily data is maintained separately from monthly and "
            "seasonal model datasets."
        ),
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORTS_DIR / "daily_climate_quality_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(quality_report, file, indent=2)

    print(
        f"[OK] Daily climate processed: {daily.shape}"
    )
    print(
        f"[OK] Daily climate saved -> {CLIMATE_DAILY_PROCESSED_FILE}"
    )
    print(
        f"[OK] Daily quality report saved -> {report_path}"
    )
    print(
        f"[OK] Daily district counts:\n"
        f"{daily.groupby('District').size().to_string()}"
    )

    return daily


def compute_analytical_drought_index(
    df: pd.DataFrame
) -> tuple[pd.DataFrame, dict]:
    """Calculate the existing monthly analytical drought index."""

    out = df.copy()
    train_mask = out["Year"] <= TRAIN_END_YEAR
    train_df = out.loc[train_mask]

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

    stats["rain_sd"] = stats["rain_sd"].fillna(1.0).clip(lower=10.0)
    stats["temp_sd"] = stats["temp_sd"].fillna(1.0).clip(lower=0.8)
    stats["hum_sd"] = stats["hum_sd"].fillna(1.0).clip(lower=3.0)
    stats["sm_sd"] = stats["sm_sd"].fillna(1.0).clip(lower=3.0)

    out = out.merge(stats, on=["Month"], how="left")

    z_rain_def = (out["rain_mu"] - out["Rainfall_mm"]) / out["rain_sd"]
    z_temp_exc = (out["Temperature_C"] - out["temp_mu"]) / out["temp_sd"]
    z_hum_def = (out["hum_mu"] - out["Humidity_pct"]) / out["hum_sd"]
    z_sm_def = (out["sm_mu"] - out["Soil_Moisture_pct"]) / out["sm_sd"]

    anom_stress = (
        0.35 * z_rain_def
        + 0.20 * z_temp_exc
        + 0.20 * z_hum_def
        + 0.25 * z_sm_def
    )

    abs_aridity = (
        0.40 * np.maximum(0.0, (60.0 - out["Rainfall_mm"]) / 60.0)
        + 0.35 * np.maximum(
            0.0, (75.0 - out["Soil_Moisture_pct"]) / 35.0
        )
        + 0.25 * np.maximum(
            0.0, (out["Temperature_C"] - 22.0) / 14.0
        )
    )

    out["Rainfall_Anomaly_pct"] = np.where(
        out["rain_mu"] > 1.0,
        (
            (out["Rainfall_mm"] - out["rain_mu"])
            / out["rain_mu"]
        ) * 100.0,
        0.0,
    ).round(2)

    out["Drought_Index"] = np.clip(
        2.0 + 0.85 * anom_stress + 1.15 * (abs_aridity - 0.55),
        0.0,
        5.0,
    ).round(3)

    out = out.drop(
        columns=[
            "rain_mu", "rain_sd", "temp_mu", "temp_sd",
            "hum_mu", "hum_sd", "sm_mu", "sm_sd",
        ]
    )

    train_di = out.loc[
        out["Year"] <= TRAIN_END_YEAR, "Drought_Index"
    ].dropna()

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
        "method": (
            "Analytical composite anomaly + moisture aridity index; "
            "tertile thresholds fitted on training years"
        ),
        "disclaimer": (
            "Relative dataset-based severity categories, "
            "NOT official government/IMD drought declarations."
        ),
        "train_years": f"2015-{TRAIN_END_YEAR}",
        "p33_low_cutoff": round(p33, 4),
        "p67_high_cutoff": round(p67, 4),
    }

    return out, thresholds


def generate_preprocessing_figures(
    climate_df: pd.DataFrame
) -> None:
    """Create monthly missing-value and outlier diagnostic plots."""

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    miss = climate_df.isna().sum()

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(miss.index.tolist(), miss.values, color="#174D3C")
    ax.set_title(
        "Missing Value Audit - Monthly Climate Dataset (NASA POWER)",
        fontsize=12,
        fontweight="bold",
    )
    ax.set_xlabel("Missing Record Count")
    ax.set_xlim(0, max(5, int(miss.max()) + 1))
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(
        FIGURES_DIR / "preprocessing_missing_values.png", dpi=150
    )
    plt.close(fig)

    fig, axes = plt.subplots(1, 4, figsize=(14, 4.5))

    cols = [
        ("Rainfall_mm", "Rainfall (mm)"),
        ("Temperature_C", "Temperature (C)"),
        ("Humidity_pct", "Humidity (%)"),
        ("Soil_Moisture_pct", "Soil Moisture (%)"),
    ]

    for ax, (col, label) in zip(axes, cols):
        ax.boxplot(
            climate_df[col].dropna(),
            patch_artist=True,
            boxprops=dict(
                facecolor="#789C85", color="#174D3C"
            ),
        )
        ax.set_title(label, fontsize=10, fontweight="bold")
        ax.set_xticks([])
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle(
        "IQR Outlier Inspection (Valid Extremes Retained)",
        fontsize=12,
        fontweight="bold",
    )
    plt.tight_layout()
    plt.savefig(
        FIGURES_DIR / "preprocessing_outliers_boxplot.png", dpi=150
    )
    plt.close(fig)


def run_preprocessing() -> tuple[
    pd.DataFrame, pd.DataFrame, pd.DataFrame
]:
    """Execute daily and existing monthly Phase 2 preprocessing."""

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # First process the separate daily climate dataset.
    daily_climate = preprocess_daily_climate()

    # Existing monthly and crop-yield pipeline starts here.
    climate_raw = pd.read_csv(CLIMATE_RAW_FILE)
    crop_raw = pd.read_csv(CROP_YIELD_RAW_FILE)

    climate = climate_raw.drop_duplicates(
        subset=["District", "Year", "Month"], keep="first"
    ).copy()

    climate["District"] = climate["District"].astype(str).str.strip()
    climate["Quarter"] = climate["Month"].map(MONTH_QUARTER_MAP)
    climate["Season"] = climate["Month"].map(MONTH_SEASON_MAP)

    climate["Observation_Date"] = pd.to_datetime(
        climate["Year"].astype(str)
        + "-"
        + climate["Month"].astype(str).str.zfill(2)
        + "-01"
    ).dt.strftime("%Y-%m-%d")

    climate["Diurnal_Temp_Range_C"] = (
        climate["Temp_Max_C"] - climate["Temp_Min_C"]
    ).round(2)

    monthly_numeric_columns = [
        "Rainfall_mm",
        "Temperature_C",
        "Temp_Max_C",
        "Temp_Min_C",
        "Humidity_pct",
        "Soil_Moisture_pct",
        "Solar_Radiation_MJ_m2_day",
    ]

    for col in monthly_numeric_columns:
        if climate[col].isna().any():
            climate[col] = climate.groupby(
                ["District", "Month"]
            )[col].transform(
                lambda values: values.fillna(values.median())
            )

            climate[col] = climate[col].fillna(climate[col].median())

    climate, thresholds = compute_analytical_drought_index(climate)

    climate = climate.sort_values(
        ["District", "Year", "Month"]
    ).reset_index(drop=True)

    climate.to_csv(CLIMATE_PROCESSED_FILE, index=False)

    with open(
        METADATA_DIR / "thresholds.json", "w", encoding="utf-8"
    ) as file:
        json.dump(thresholds, file, indent=2)

    crop = crop_raw.drop_duplicates(
        subset=["District", "Year", "Season", "Crop_Name"],
        keep="first",
    ).copy()

    crop["District"] = crop["District"].astype(str).str.strip()
    crop["Season"] = crop["Season"].astype(str).str.strip()

    crop = crop.sort_values(
        ["District", "Year", "Season", "Crop_Name"]
    ).reset_index(drop=True)

    crop.to_csv(CROP_YIELD_PROCESSED_FILE, index=False)

    seasonal_climate = (
        climate.groupby(
            ["District", "Year", "Season"], as_index=False
        )
        .agg(
            Seasonal_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Temp_Max_C=("Temp_Max_C", "mean"),
            Mean_Temp_Min_C=("Temp_Min_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
            Mean_Solar_Rad_MJ=("Solar_Radiation_MJ_m2_day", "mean"),
            Mean_Drought_Index=("Drought_Index", "mean"),
            High_Drought_Months=(
                "Drought_Severity_Code",
                lambda values: int((values == 2).sum()),
            ),
        )
    )

    rounded_columns = [
        "Seasonal_Rainfall_mm",
        "Mean_Temperature_C",
        "Mean_Temp_Max_C",
        "Mean_Temp_Min_C",
        "Mean_Humidity_pct",
        "Mean_Soil_Moisture_pct",
        "Mean_Solar_Rad_MJ",
        "Mean_Drought_Index",
    ]

    for col in rounded_columns:
        seasonal_climate[col] = seasonal_climate[col].round(3)

    integrated = crop.merge(
        seasonal_climate,
        on=["District", "Year", "Season"],
        how="inner",
    )

    integrated.to_csv(INTEGRATED_SEASONAL_FILE, index=False)

    generate_full_quality_report(
        climate_raw, crop_raw, climate, crop
    )

    generate_preprocessing_figures(climate)

    print("\n[OK] DAILY AND MONTHLY PREPROCESSING COMPLETED")
    print(
        f"[OK] Daily climate: {daily_climate.shape} "
        f"-> {CLIMATE_DAILY_PROCESSED_FILE}"
    )
    print(
        f"[OK] Monthly climate: {climate.shape} "
        f"-> {CLIMATE_PROCESSED_FILE}"
    )
    print(
        f"[OK] Crop yield: {crop.shape} "
        f"-> {CROP_YIELD_PROCESSED_FILE}"
    )
    print(
        f"[OK] Integrated seasonal: {integrated.shape} "
        f"-> {INTEGRATED_SEASONAL_FILE}"
    )
    print(
        f"[OK] Drought severity distribution:\n"
        f"{climate['Drought_Severity_Label'].value_counts().to_string()}"
    )

    return climate, crop, integrated


if __name__ == "__main__":
    run_preprocessing()
