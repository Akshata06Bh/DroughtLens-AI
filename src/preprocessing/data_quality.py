"""
Phase 2: Data Quality & Validation Module for DroughtLens AI.
Audits missing values, duplicates, invalid domain ranges, IQR/Z-score outliers,
and demonstrates Mean/Median/Mode imputation, Min-Max scaling, and Z-score standardization.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import DISTRICTS, REPORTS_DIR, SEASONS

CLIMATE_BOUNDS = {
    "Rainfall_mm": (0.0, 2000.0),
    "Temperature_C": (5.0, 50.0),
    "Temp_Max_C": (5.0, 55.0),
    "Temp_Min_C": (-5.0, 45.0),
    "Humidity_pct": (0.0, 100.0),
    "Soil_Moisture_pct": (0.0, 100.0),
    "Solar_Radiation_MJ_m2_day": (0.0, 40.0),
}

CROP_BOUNDS = {
    "Cultivated_Area_ha": (1.0, 5_000_000.0),
    "Production_tonnes": (0.0, 20_000_000.0),
    "Crop_Yield_ton_ha": (0.01, 25.0),
    "Synthetic_NDVI_Proxy": (0.0, 1.0),
}


def compute_iqr_zscore_outliers(df: pd.DataFrame, numeric_cols: List[str]) -> Dict[str, dict]:
    """Compute IQR and Z-score outlier diagnostics without deleting valid extremes."""
    summary: Dict[str, dict] = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        iqr_outliers = int(((series < lower) | (series > upper)).sum())

        mean = float(series.mean())
        std = float(series.std(ddof=1)) if len(series) > 1 else 0.0
        if std > 0:
            z_scores = (series - mean) / std
            z_outliers = int((z_scores.abs() > 3.0).sum())
        else:
            z_outliers = 0

        summary[col] = {
            "count": int(len(series)),
            "mean": round(mean, 4),
            "median": round(float(series.median()), 4),
            "std": round(std, 4),
            "q1": round(q1, 4),
            "q3": round(q3, 4),
            "iqr": round(iqr, 4),
            "lower_bound": round(lower, 4),
            "upper_bound": round(upper, 4),
            "iqr_outlier_count": iqr_outliers,
            "iqr_outlier_pct": round((iqr_outliers / len(series)) * 100.0, 2),
            "zscore_outlier_count": z_outliers,
            "retained_reason": "Valid meteorological/agronomic extremes (monsoon peaks & dry spells) retained.",
        }
    return summary


def demonstrate_imputation_and_scaling(df: pd.DataFrame) -> dict:
    """
    Create an explicit educational demonstration of:
    - Mean, Median, Mode imputation on a small 6-row sample
    - Min-Max normalization: X' = (X - Xmin) / (Xmax - Xmin)
    - Z-score standardization: Z = (X - mu) / sigma
    """
    sample_rain = [42.5, 58.0, np.nan, 110.2, 58.0, 14.3]
    non_null = [x for x in sample_rain if not np.isnan(x)]
    mean_val = float(np.mean(non_null))
    median_val = float(np.median(non_null))
    mode_val = float(pd.Series(non_null).mode().iloc[0])

    x_arr = np.array(non_null, dtype=float)
    x_min, x_max = float(x_arr.min()), float(x_arr.max())
    minmax = [round(float((v - x_min) / (x_max - x_min)), 4) for v in x_arr]

    mu, sigma = float(x_arr.mean()), float(x_arr.std(ddof=0))
    z_std = [round(float((v - mu) / sigma), 4) for v in x_arr]

    return {
        "imputation_demo": {
            "sample_with_missing": [None if np.isnan(v) else v for v in sample_rain],
            "mean_imputed": round(mean_val, 4),
            "median_imputed": round(median_val, 4),
            "mode_imputed": round(mode_val, 4),
        },
        "scaling_demo": {
            "original_values": non_null,
            "min": x_min,
            "max": x_max,
            "minmax_normalized": minmax,
            "population_mean": round(mu, 4),
            "population_std": round(sigma, 4),
            "zscore_standardized": z_std,
        },
    }


def audit_dataset(
    df: pd.DataFrame,
    name: str,
    key_cols: List[str],
    bounds: Dict[str, tuple],
    numeric_cols: List[str],
) -> dict:
    """Perform complete data quality audit on a DataFrame."""
    missing = {col: int(df[col].isna().sum()) for col in df.columns}
    missing_pct = {
        col: round((cnt / len(df)) * 100.0, 4) if len(df) > 0 else 0.0
        for col, cnt in missing.items()
    }

    exact_dups = int(df.duplicated().sum())
    grain_dups = int(df.duplicated(subset=key_cols).sum()) if all(c in df.columns for c in key_cols) else 0

    invalid_checks = {}
    for col, (low, high) in bounds.items():
        if col in df.columns:
            invalid_cnt = int(((df[col] < low) | (df[col] > high)).sum())
            invalid_checks[col] = {"min_allowed": low, "max_allowed": high, "invalid_count": invalid_cnt}

    category_checks = {}
    if "District" in df.columns:
        unexpected = sorted(set(df["District"].dropna().unique()) - set(DISTRICTS))
        category_checks["District"] = {"unexpected_values": unexpected, "valid": len(unexpected) == 0}
    if "Season" in df.columns:
        unexpected_s = sorted(set(df["Season"].dropna().unique()) - set(SEASONS))
        category_checks["Season"] = {"unexpected_values": unexpected_s, "valid": len(unexpected_s) == 0}

    outliers = compute_iqr_zscore_outliers(df, numeric_cols)

    return {
        "dataset_name": name,
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_counts": missing,
        "missing_pct": missing_pct,
        "total_missing": int(sum(missing.values())),
        "exact_duplicate_rows": exact_dups,
        "grain_key_columns": key_cols,
        "grain_duplicate_rows": grain_dups,
        "invalid_range_checks": invalid_checks,
        "category_consistency": category_checks,
        "outlier_analysis": outliers,
    }


def generate_full_quality_report(climate_raw: pd.DataFrame, crop_raw: pd.DataFrame, climate_proc: pd.DataFrame, crop_proc: pd.DataFrame) -> dict:
    """Audit raw and processed datasets and save structured quality reports."""
    climate_num = [
        "Rainfall_mm", "Temperature_C", "Temp_Max_C", "Temp_Min_C",
        "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day",
    ]
    crop_num = ["Cultivated_Area_ha", "Production_tonnes", "Crop_Yield_ton_ha", "Synthetic_NDVI_Proxy"]

    report = {
        "climate_raw_audit": audit_dataset(
            climate_raw, "climate_monthly_raw", ["District", "Year", "Month"], CLIMATE_BOUNDS, climate_num
        ),
        "climate_processed_audit": audit_dataset(
            climate_proc, "climate_monthly_processed", ["District", "Year", "Month"], CLIMATE_BOUNDS, climate_num + ["Drought_Index"]
        ),
        "crop_raw_audit": audit_dataset(
            crop_raw, "crop_yield_seasonal_raw", ["District", "Year", "Season", "Crop_Name"], CROP_BOUNDS, crop_num
        ),
        "crop_processed_audit": audit_dataset(
            crop_proc, "crop_yield_seasonal_processed", ["District", "Year", "Season", "Crop_Name"], CROP_BOUNDS, crop_num
        ),
        "educational_demonstrations": demonstrate_imputation_and_scaling(climate_raw),
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORTS_DIR / "data_quality_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    lines = [
        "DroughtLens AI — Data Quality & Preprocessing Report",
        "=" * 60,
        f"Climate Raw Shape:       {climate_raw.shape}",
        f"Climate Processed Shape: {climate_proc.shape}",
        f"Crop Raw Shape:          {crop_raw.shape}",
        f"Crop Processed Shape:    {crop_proc.shape}",
        f"Climate Total Missing:   {report['climate_raw_audit']['total_missing']}",
        f"Crop Total Missing:      {report['crop_raw_audit']['total_missing']}",
        f"Climate Grain Dups:      {report['climate_raw_audit']['grain_duplicate_rows']}",
        f"Crop Grain Dups:         {report['crop_raw_audit']['grain_duplicate_rows']}",
        "",
        "Outlier Policy: Valid meteorological extremes (monsoon peaks, severe dry spells) are RETAINED.",
    ]
    with open(REPORTS_DIR / "data_quality_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return report
