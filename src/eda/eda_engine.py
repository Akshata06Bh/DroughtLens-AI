
"""
Phase 6: Exploratory Data Analysis
Analyzes monthly climate, daily climate, and seasonal crop datasets.
Daily climate analysis uses actual NASA POWER daily records.
Synthetic crop-yield analysis is kept separate.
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
    CLIMATE_DAILY_PROCESSED_FILE,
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
    """Calculate descriptive statistics for numerical columns."""
    stats = {}

    for col in cols:
        s = pd.to_numeric(df[col], errors="coerce").dropna()

        if len(s) == 0:
            continue

        mode_vals = s.mode()

        stats[col] = {
            "count": int(len(s)),
            "mean": round(float(s.mean()), 4),
            "median": round(float(s.median()), 4),
            "mode": round(float(mode_vals.iloc[0]), 4) if len(mode_vals) > 0 else None,
            "min": round(float(s.min()), 4),
            "max": round(float(s.max()), 4),
            "range": round(float(s.max() - s.min()), 4),
            "variance": round(float(s.var()), 4),
            "std_dev": round(float(s.std()), 4),
            "q1": round(float(s.quantile(0.25)), 4),
            "q3": round(float(s.quantile(0.75)), 4),
            "iqr": round(float(s.quantile(0.75) - s.quantile(0.25)), 4),
            "skewness": round(float(s.skew()), 4),
        }

    return stats


def generate_eda_figures(climate: pd.DataFrame, seasonal: pd.DataFrame) -> None:
    """Generate existing monthly and seasonal EDA figures."""

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_style("whitegrid")

    # 1. Monthly climate histograms
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    vars_units = [
        ("Rainfall_mm", "Monthly Rainfall (mm)"),
        ("Temperature_C", "Mean Temperature (°C)"),
        ("Humidity_pct", "Relative Humidity (%)"),
        ("Soil_Moisture_pct", "Root-Zone Soil Wetness (%)"),
    ]

    for ax, (col, label) in zip(axes.ravel(), vars_units):
        sns.histplot(climate[col], bins=24, kde=True, color="#174D3C", ax=ax)
        ax.set_title(f"Distribution of {label}")
        ax.set_xlabel(label)
        ax.set_ylabel("Month-District Observations")

    plt.suptitle("Monthly Climate Distributions (2015-2025)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_climate_histograms.png", dpi=150)
    plt.close(fig)

    # 2. District-wise monthly boxplots
    order = ["Satara", "Pune", "Nashik", "Ahilyanagar", "Solapur"]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    sns.boxplot(
        data=climate, x="District", y="Rainfall_mm",
        order=order, hue="District", palette=PALETTE_DISTRICTS,
        legend=False, ax=axes[0]
    )
    axes[0].set_title("Monthly Rainfall by District")
    axes[0].set_ylabel("Rainfall (mm)")

    sns.boxplot(
        data=climate, x="District", y="Drought_Index",
        order=order, hue="District", palette=PALETTE_DISTRICTS,
        legend=False, ax=axes[1]
    )
    axes[1].set_title("Analytical Drought Index by District")
    axes[1].set_ylabel("Drought Index (0-5)")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_district_boxplots.png", dpi=150)
    plt.close(fig)

    # 3. Annual monthly-data rainfall trend
    annual = climate.groupby(["Year", "District"], as_index=False)["Rainfall_mm"].sum()

    fig, ax = plt.subplots(figsize=(11, 5))

    for dist in order:
        sub = annual[annual["District"] == dist]
        ax.plot(
            sub["Year"], sub["Rainfall_mm"],
            marker="o", linewidth=2,
            label=dist, color=PALETTE_DISTRICTS[dist]
        )

    ax.set_title("Annual Rainfall Trend by District (Monthly Dataset)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Annual Total Rainfall (mm)")
    ax.legend(title="District")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_annual_rainfall_trend.png", dpi=150)
    plt.close(fig)

    # 4. Seasonal rainfall vs synthetic crop yield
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

    ax.set_title("Seasonal Rainfall vs Synthetic Crop Yield")
    ax.set_xlabel("Seasonal Total Rainfall (mm)")
    ax.set_ylabel("Crop Yield (tonnes/ha)")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_bivariate_rain_yield.png", dpi=150)
    plt.close(fig)

    # 5. Monthly drought severity distribution
    ct = pd.crosstab(
        climate["District"], climate["Drought_Severity_Label"]
    )[["Low", "Moderate", "High"]]

    fig, ax = plt.subplots(figsize=(9, 5))

    ct.loc[order].plot(
        kind="bar", stacked=True,
        color=["#2E8B57", "#E5A000", "#C2413B"], ax=ax
    )

    ax.set_title("Monthly Drought Severity by District")
    ax.set_xlabel("District")
    ax.set_ylabel("Monthly Observations")
    ax.tick_params(axis="x", rotation=0)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "eda_severity_by_district.png", dpi=150)
    plt.close(fig)


def generate_daily_eda_figures(daily: pd.DataFrame) -> None:
    """Generate visualizations from all daily climate records."""

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    order = ["Satara", "Pune", "Nashik", "Ahilyanagar", "Solapur"]

    # 1. Daily rainfall distribution
    fig, ax = plt.subplots(figsize=(10, 5))

    sns.histplot(
        data=daily, x="Rainfall_mm",
        bins=50, kde=True, color="#174D3C", ax=ax
    )

    ax.set_title("Daily Rainfall Distribution (2015-2025)")
    ax.set_xlabel("Daily Rainfall (mm)")
    ax.set_ylabel("Daily Observations")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "daily_eda_rainfall_distribution.png", dpi=150)
    plt.close(fig)

    # 2. Daily rainfall by district
    fig, ax = plt.subplots(figsize=(11, 5))

    sns.boxplot(
        data=daily,
        x="District",
        y="Rainfall_mm",
        order=order,
        hue="District",
        palette=PALETTE_DISTRICTS,
        legend=False,
        showfliers=False,
        ax=ax,
    )

    ax.set_title("Daily Rainfall Distribution by District")
    ax.set_xlabel("District")
    ax.set_ylabel("Daily Rainfall (mm)")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "daily_eda_district_rainfall.png", dpi=150)
    plt.close(fig)

    # 3. Annual rainfall from daily observations
    annual = (
        daily.groupby(["Year", "District"], as_index=False)
        .agg(Total_Rainfall_mm=("Rainfall_mm", "sum"))
    )

    fig, ax = plt.subplots(figsize=(11, 5))

    for district in order:
        subset = annual[annual["District"] == district]

        ax.plot(
            subset["Year"],
            subset["Total_Rainfall_mm"],
            marker="o",
            linewidth=2,
            label=district,
            color=PALETTE_DISTRICTS[district],
        )

    ax.set_title("Annual Rainfall Trend from Daily Records")
    ax.set_xlabel("Year")
    ax.set_ylabel("Annual Total Rainfall (mm)")
    ax.legend(title="District")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "daily_eda_annual_rainfall.png", dpi=150)
    plt.close(fig)

    # 4. Daily mean temperature trend
    daily_temperature = (
        daily.groupby(["Date", "District"], as_index=False)
        .agg(Mean_Temperature_C=("Temperature_C", "mean"))
    )

    daily_temperature["Date"] = pd.to_datetime(daily_temperature["Date"])

    fig, ax = plt.subplots(figsize=(12, 5))

    for district in order:
        subset = daily_temperature[
            daily_temperature["District"] == district
        ].sort_values("Date")

        ax.plot(
            subset["Date"],
            subset["Mean_Temperature_C"],
            linewidth=0.7,
            alpha=0.65,
            label=district,
            color=PALETTE_DISTRICTS[district],
        )

    ax.set_title("Daily Mean Temperature Trend by District")
    ax.set_xlabel("Date")
    ax.set_ylabel("Mean Temperature (°C)")
    ax.legend(title="District")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "daily_eda_temperature_trend.png", dpi=150)
    plt.close(fig)


def run_eda() -> dict:
    """Run monthly, daily, and seasonal EDA."""

    print("[START] Loading EDA datasets...")

    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    daily = pd.read_csv(CLIMATE_DAILY_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)

    print("[OK] Monthly climate records:", len(climate))
    print("[OK] Daily climate records:", len(daily))
    print("[OK] Seasonal crop records:", len(seasonal))

    # Parse dates
    daily["Date"] = pd.to_datetime(daily["Date"], errors="coerce")
    daily = daily.dropna(subset=["Date"])

    # Daily climate variables
    daily_vars = [
        "Rainfall_mm",
        "Temperature_C",
        "Temp_Max_C",
        "Temp_Min_C",
        "Humidity_pct",
        "Soil_Moisture_pct",
        "Solar_Radiation_MJ_m2_day",
        "Diurnal_Temp_Range_C",
        "Rainfall_7Day_Sum_mm",
        "Rainfall_30Day_Sum_mm",
    ]

    # Existing monthly analysis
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

    seasonal_vars = [
        "Crop_Yield_ton_ha",
        "Cultivated_Area_ha",
        "Production_tonnes",
        "Synthetic_NDVI_Proxy",
    ]

    print("[START] Computing daily statistics...")
    daily_univariate = compute_univariate_stats(daily, daily_vars)

    print("[START] Computing monthly and seasonal statistics...")
    univariate_climate = compute_univariate_stats(climate, climate_vars)
    univariate_seasonal = compute_univariate_stats(seasonal, seasonal_vars)

    # Daily district summary
    daily_district_summary = (
        daily.groupby("District", as_index=False)
        .agg(
            Record_Count=("Date", "count"),
            Mean_Daily_Rainfall_mm=("Rainfall_mm", "mean"),
            Total_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
        )
    )

    for col in daily_district_summary.columns:
        if daily_district_summary[col].dtype.kind in "fc":
            daily_district_summary[col] = daily_district_summary[col].round(2)

    # Daily annual summary
    daily_annual_summary = (
        daily.groupby(["Year", "District"], as_index=False)
        .agg(
            Total_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
        )
    )

    for col in daily_annual_summary.columns:
        if daily_annual_summary[col].dtype.kind in "fc":
            daily_annual_summary[col] = daily_annual_summary[col].round(2)

    # Daily seasonal summary
    daily_seasonal_summary = (
        daily.groupby("Season", as_index=False)
        .agg(
            Record_Count=("Date", "count"),
            Mean_Daily_Rainfall_mm=("Rainfall_mm", "mean"),
            Total_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
        )
    )

    for col in daily_seasonal_summary.columns:
        if daily_seasonal_summary[col].dtype.kind in "fc":
            daily_seasonal_summary[col] = daily_seasonal_summary[col].round(2)

    # Daily insights calculated from actual daily records
    wettest_day = daily.loc[daily["Rainfall_mm"].idxmax()]
    hottest_day = daily.loc[daily["Temperature_C"].idxmax()]

    daily_insights = [
        f"Daily dataset contains {len(daily)} valid observations across {daily['District'].nunique()} districts.",
        f"Highest daily rainfall was {wettest_day['Rainfall_mm']:.2f} mm in {wettest_day['District']} on {wettest_day['Date'].date()}.",
        f"Highest recorded mean daily temperature was {hottest_day['Temperature_C']:.2f} °C in {hottest_day['District']} on {hottest_day['Date'].date()}.",
    ]

    daily_summary = {
        "dataset_information": {
            "total_records": int(len(daily)),
            "total_columns": int(daily.shape[1]),
            "district_count": int(daily["District"].nunique()),
            "date_start": str(daily["Date"].min().date()),
            "date_end": str(daily["Date"].max().date()),
            "data_source": "NASA POWER Agroclimatology daily data",
            "synthetic_records": int(
                daily["Is_Synthetic"].astype(str).str.lower()
                .isin(["true", "1", "yes"]).sum()
            ),
        },
        "daily_univariate_statistics": daily_univariate,
        "district_summary": daily_district_summary.to_dict(orient="records"),
        "annual_summary": daily_annual_summary.to_dict(orient="records"),
        "seasonal_summary": daily_seasonal_summary.to_dict(orient="records"),
        "insights": daily_insights,
    }

    # Preserve existing monthly district analysis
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

    driest = district_summary.sort_values("Mean_Monthly_Rainfall_mm").iloc[0]
    wettest = district_summary.sort_values("Mean_Monthly_Rainfall_mm", ascending=False).iloc[0]
    highest_drought = district_summary.sort_values("High_Drought_Pct", ascending=False).iloc[0]

    insights = [
        f"{driest['District']} receives the lowest mean monthly rainfall ({driest['Mean_Monthly_Rainfall_mm']} mm/month), whereas {wettest['District']} receives the highest ({wettest['Mean_Monthly_Rainfall_mm']} mm/month).",
        f"{highest_drought['District']} records the highest share of High-severity drought months ({highest_drought['High_Drought_Pct']}%).",
        f"Monthly rainfall skewness is {univariate_climate['Rainfall_mm']['skewness']}, showing the distribution's asymmetry.",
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

    with open(TABLES_DIR / "daily_eda_summary.json", "w", encoding="utf-8") as f:
        json.dump(daily_summary, f, indent=2)

    print("[START] Generating monthly and seasonal EDA figures...")
    generate_eda_figures(climate, seasonal)

    print("[START] Generating daily EDA figures...")
    generate_daily_eda_figures(daily)

    print("[OK] Monthly EDA report saved -> outputs/tables/eda_summary.json")
    print("[OK] Daily EDA report saved -> outputs/tables/daily_eda_summary.json")
    print("[OK] Daily EDA figures generated.")
    return {
        "monthly_eda": eda_summary,
        "daily_eda": daily_summary,
    }


if __name__ == "__main__":
    run_eda()
