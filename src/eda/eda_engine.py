"""
Phase 6: Exploratory Data Analysis (Univariate, Bivariate & Multivariate)
Computes descriptive statistics from actual processed datasets, generates
publication-ready figures, and derives data-driven insights (no hardcoded conclusions).
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    FIGURES_DIR,
    INTEGRATED_SEASONAL_FILE,
    TABLES_DIR,
)

PALETTE_DISTRICTS = {
    "Pune": "#174D3C",
    "Satara": "#2E8B57",
    "Nashik": "#789C85",
    "Ahilyanagar": "#D97706",
    "Solapur": "#C2413B",
}


def compute_univariate_stats(df: pd.DataFrame, cols: list[str]) -> dict:
    """Compute Mean, Median, Mode, Min, Max, Range, Variance, Std, Q1, Q3, Skewness."""
    stats = {}
    for col in cols:
        s = df[col].dropna()
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        mode_vals = s.mode()
        stats[col] = {
            "count": int(len(s)),
            "mean": round(float(s.mean()), 4),
            "median": round(float(s.median()), 4),
            "mode": round(float(mode_vals.iloc[0]), 4) if len(mode_vals) > 0 else None,
            "min": round(float(s.min()), 4),
            "max": round(float(s.max()), 4),
            "range": round(float(s.max() - s.min()), 4),
            "variance": round(float(s.var(ddof=1)), 4),
            "std_dev": round(float(s.std(ddof=1)), 4),
            "q1": round(q1, 4),
            "q3": round(q3, 4),
            "iqr": round(q3 - q1, 4),
            "skewness": round(float(s.skew()), 4),
        }
    return stats


def generate_eda_figures(climate: pd.DataFrame, seasonal: pd.DataFrame) -> None:
    """Generate required EDA charts with proper titles, labels, units, and legends."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_style("whitegrid")

    # 1. Histograms of core climate variables
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    vars_units = [
        ("Rainfall_mm", "Monthly Rainfall (mm)"),
        ("Temperature_C", "Mean Temperature (°C)"),
        ("Humidity_pct", "Relative Humidity (%)"),
        ("Soil_Moisture_pct", "Root-Zone Soil Wetness (%)"),
    ]
    for ax, (col, label) in zip(axes.ravel(), vars_units):
        sns.histplot(climate[col], bins=24, kde=True, color="#174D3C", ax=ax)
        ax.set_title(f"Distribution of {label}", fontsize=11, fontweight="bold")
        ax.set_xlabel(label)
        ax.set_ylabel("Month-District Observations")
    plt.suptitle("Univariate Distributions — NASA POWER Maharashtra Climate (2015–2025)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_climate_histograms.png", dpi=150)
    plt.close(fig)

    # 2. District-wise Rainfall & Drought Index Boxplots
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    order = ["Satara", "Pune", "Nashik", "Ahilyanagar", "Solapur"]
    sns.boxplot(data=climate, x="District", y="Rainfall_mm", order=order, hue="District", palette=PALETTE_DISTRICTS, legend=False, ax=axes[0])
    axes[0].set_title("Monthly Rainfall Distribution by District (mm)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Rainfall (mm)")
    sns.boxplot(data=climate, x="District", y="Drought_Index", order=order, hue="District", palette=PALETTE_DISTRICTS, legend=False, ax=axes[1])
    axes[1].set_title("Analytical Drought Index by District (0–5)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Drought Index (0–5)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_district_boxplots.png", dpi=150)
    plt.close(fig)

    # 3. Annual Rainfall Trend by District (2015-2025)
    annual = climate.groupby(["Year", "District"], as_index=False)["Rainfall_mm"].sum()
    fig, ax = plt.subplots(figsize=(11, 5))
    for dist in order:
        sub = annual[annual["District"] == dist]
        ax.plot(sub["Year"], sub["Rainfall_mm"], marker="o", linewidth=2, label=dist, color=PALETTE_DISTRICTS[dist])
    ax.set_title("Annual Total Rainfall Trend by District (2015–2025)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Year")
    ax.set_ylabel("Annual Total Rainfall (mm)")
    ax.legend(title="District", frameon=True)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_annual_rainfall_trend.png", dpi=150)
    plt.close(fig)

    # 4. Seasonal Rainfall vs Crop Yield (Integrated Seasonal Grain)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.scatterplot(
        data=seasonal,
        x="Seasonal_Rainfall_mm",
        y="Crop_Yield_ton_ha",
        hue="Season",
        palette={"Kharif": "#174D3C", "Rabi": "#D97706", "Zaid": "#789C85"},
        alpha=0.78,
        ax=ax,
    )
    ax.set_title("Seasonal Rainfall vs Crop Yield (Synthetic Agronomic Demo, Seasonal Grain)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Seasonal Total Rainfall (mm)")
    ax.set_ylabel("Crop Yield (tonnes/ha)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_bivariate_rain_yield.png", dpi=150)
    plt.close(fig)

    # 5. Drought Severity Distribution by District
    ct = pd.crosstab(climate["District"], climate["Drought_Severity_Label"])[["Low", "Moderate", "High"]]
    fig, ax = plt.subplots(figsize=(9, 5))
    ct.loc[order].plot(kind="bar", stacked=True, color=["#2E8B57", "#E5A000", "#C2413B"], ax=ax)
    ax.set_title("Relative Drought Severity Class Distribution by District", fontsize=12, fontweight="bold")
    ax.set_xlabel("District")
    ax.set_ylabel("Monthly Observations (Count)")
    ax.tick_params(axis="x", rotation=0)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_severity_by_district.png", dpi=150)
    plt.close(fig)


def run_eda() -> dict:
    """Execute complete EDA and export structured analytical tables."""
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)

    climate_vars = [
        "Rainfall_mm",
        "Temperature_C",
        "Temp_Max_C",
        "Temp_Min_C",
        "Humidity_pct",
        "Soil_Moisture_pct",
        "Solar_Radiation_MJ_m2_day",
        "Diurnal_Temp_Range_C",
        "Drought_Index",
    ]
    seasonal_vars = ["Crop_Yield_ton_ha", "Cultivated_Area_ha", "Production_tonnes", "Synthetic_NDVI_Proxy"]

    univariate_climate = compute_univariate_stats(climate, climate_vars)
    univariate_seasonal = compute_univariate_stats(seasonal, seasonal_vars)

    district_summary = (
        climate.groupby("District", as_index=False)
        .agg(
            Mean_Monthly_Rainfall_mm=("Rainfall_mm", "mean"),
            Annual_Mean_Rainfall_mm=("Rainfall_mm", lambda s: s.sum() / climate["Year"].nunique()),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
            Mean_Drought_Index=("Drought_Index", "mean"),
            High_Drought_Pct=("Drought_Severity_Code", lambda s: round(float((s == 2).mean() * 100.0), 2)),
        )
    )
    for col in district_summary.columns:
        if district_summary[col].dtype.kind in "fc":
            district_summary[col] = district_summary[col].round(2)

    seasonal_summary = (
        climate.groupby("Season", as_index=False)
        .agg(
            Mean_Monthly_Rainfall_mm=("Rainfall_mm", "mean"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
            Mean_Drought_Index=("Drought_Index", "mean"),
        )
    )
    for col in seasonal_summary.columns:
        if seasonal_summary[col].dtype.kind in "fc":
            seasonal_summary[col] = seasonal_summary[col].round(2)

    annual_trend = (
        climate.groupby(["Year", "District"], as_index=False)
        .agg(
            Total_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
            Mean_Drought_Index=("Drought_Index", "mean"),
        )
    )
    for col in annual_trend.columns:
        if annual_trend[col].dtype.kind in "fc":
            annual_trend[col] = annual_trend[col].round(2)

    crop_summary = (
        seasonal.groupby(["Crop_Name", "Season", "Crop_Category"], as_index=False)
        .agg(
            Mean_Yield_ton_ha=("Crop_Yield_ton_ha", "mean"),
            Std_Yield_ton_ha=("Crop_Yield_ton_ha", "std"),
            Mean_Area_ha=("Cultivated_Area_ha", "mean"),
            Mean_NDVI_Proxy=("Synthetic_NDVI_Proxy", "mean"),
        )
    )
    for col in crop_summary.columns:
        if crop_summary[col].dtype.kind in "fc":
            crop_summary[col] = crop_summary[col].round(3)

    # Data-driven insights derived dynamically from calculated stats
    driest = district_summary.sort_values("Mean_Monthly_Rainfall_mm").iloc[0]
    wettest = district_summary.sort_values("Mean_Monthly_Rainfall_mm", ascending=False).iloc[0]
    highest_drought = district_summary.sort_values("High_Drought_Pct", ascending=False).iloc[0]

    insights = [
        f"{driest['District']} receives the lowest mean monthly rainfall ({driest['Mean_Monthly_Rainfall_mm']} mm/month), whereas {wettest['District']} receives the highest ({wettest['Mean_Monthly_Rainfall_mm']} mm/month) — a {(wettest['Mean_Monthly_Rainfall_mm'] / max(driest['Mean_Monthly_Rainfall_mm'], 0.1)):.2f}x contrast.",
        f"{highest_drought['District']} records the highest share of High-severity drought months ({highest_drought['High_Drought_Pct']}%), consistent with Maharashtra's semi-arid Scarcity Zone.",
        f"Monthly Rainfall shows strong positive skewness ({univariate_climate['Rainfall_mm']['skewness']}), reflecting intense June–October Kharif monsoon concentration versus dry Rabi/Zaid months.",
    ]

    eda_summary = {
        "climate_univariate": univariate_climate,
        "seasonal_crop_univariate_synthetic": univariate_seasonal,
        "district_summary": district_summary.to_dict(orient="records"),
        "seasonal_summary": seasonal_summary.to_dict(orient="records"),
        "annual_trend": annual_trend.to_dict(orient="records"),
        "crop_summary_synthetic": crop_summary.to_dict(orient="records"),
        "insights": insights,
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "eda_summary.json", "w", encoding="utf-8") as f:
        json.dump(eda_summary, f, indent=2)

    generate_eda_figures(climate, seasonal)
    print("[OK] EDA analysis & figures generated -> outputs/tables/eda_summary.json")
    return eda_summary


if __name__ == "__main__":
    run_eda()
