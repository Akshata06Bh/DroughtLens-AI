
"""
Phase 1: Data Collection & Provenance Module for DroughtLens AI.

1. Collects real historical monthly climate data from NASA POWER.
2. Collects real daily climate data from NASA POWER (2015-2025).
3. Generates a separately labelled synthetic crop-yield dataset.
4. Produces data dictionary, provenance and coverage reports.
"""

import calendar
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_RAW_FILE,
    CLIMATE_DAILY_RAW_FILE,
    CROP_CATALOG,
    CROP_YIELD_RAW_FILE,
    DISTRICT_COORDS,
    METADATA_DIR,
    MONTH_QUARTER_MAP,
    MONTH_SEASON_MAP,
    NASA_POWER_RAW_JSON,
    RANDOM_SEED,
    REPORTS_DIR,
    STATE,
    STUDY_YEAR_END,
    STUDY_YEAR_START,
)

# ============================================================
# NASA POWER API CONFIGURATION
# ============================================================

NASA_POWER_URL = (
    "https://power.larc.nasa.gov/api/temporal/monthly/point"
)

NASA_POWER_DAILY_URL = (
    "https://power.larc.nasa.gov/api/temporal/daily/point"
)

NASA_POWER_DAILY_RAW_JSON = (
    CLIMATE_DAILY_RAW_FILE.with_name("nasa_power_daily_raw.json")
)

NASA_PARAMETERS = [
    "PRECTOTCORR",
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "RH2M",
    "GWETROOT",
    "ALLSKY_SFC_SW_DWN",
]


# ============================================================
# EXISTING: MONTHLY NASA POWER DATA COLLECTION
# ============================================================

def fetch_nasa_power_monthly() -> Dict[str, dict]:
    """Fetch monthly NASA POWER AG data for each district."""

    raw_responses = {}

    for district, info in DISTRICT_COORDS.items():

        params = {
            "parameters": ",".join(NASA_PARAMETERS),
            "community": "AG",
            "longitude": info["lon"],
            "latitude": info["lat"],
            "start": STUDY_YEAR_START,
            "end": STUDY_YEAR_END,
            "format": "JSON",
        }

        print(
            f"Fetching NASA POWER monthly data for {district}..."
        )

        response = requests.get(
            NASA_POWER_URL,
            params=params,
            timeout=45
        )

        response.raise_for_status()
        raw_responses[district] = response.json()

    NASA_POWER_RAW_JSON.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        NASA_POWER_RAW_JSON,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(raw_responses, file, indent=2)

    print(
        f"Saved monthly raw JSON -> {NASA_POWER_RAW_JSON}"
    )

    return raw_responses


def parse_nasa_power_to_monthly_df(
    raw_responses: Dict[str, dict]
) -> pd.DataFrame:
    """Parse NASA POWER monthly JSON into a clean DataFrame."""

    rows = []

    for district, payload in raw_responses.items():

        param_meta = payload.get("parameters", {})
        prop_params = payload["properties"]["parameter"]

        precip_units = param_meta.get(
            "PRECTOTCORR", {}
        ).get("units", "mm/day")

        solar_units = param_meta.get(
            "ALLSKY_SFC_SW_DWN", {}
        ).get("units", "MJ/m^2/day")

        all_keys = sorted(prop_params["T2M"].keys())

        for ym in all_keys:

            year = int(ym[:4])
            month = int(ym[4:])

            if month < 1 or month > 12:
                continue

            if year < STUDY_YEAR_START or year > STUDY_YEAR_END:
                continue

            days_in_month = calendar.monthrange(
                year, month
            )[1]

            def safe_val(parameter_name):

                value = prop_params.get(
                    parameter_name, {}
                ).get(ym, -999.0)

                if value is None or float(value) <= -900:
                    return np.nan

                return float(value)

            precip_raw = safe_val("PRECTOTCORR")

            if not np.isnan(precip_raw):
                if "day" in precip_units.lower():
                    rainfall_mm = precip_raw * days_in_month
                else:
                    rainfall_mm = precip_raw
            else:
                rainfall_mm = np.nan

            temperature = safe_val("T2M")
            temperature_max = safe_val("T2M_MAX")
            temperature_min = safe_val("T2M_MIN")
            humidity = safe_val("RH2M")

            soil_moisture = safe_val("GWETROOT")

            if not np.isnan(soil_moisture):
                soil_moisture *= 100.0

            solar_radiation = safe_val(
                "ALLSKY_SFC_SW_DWN"
            )

            if (
                not np.isnan(solar_radiation)
                and "kw" in solar_units.lower()
            ):
                solar_radiation *= 3.6

            rows.append({
                "District": district,
                "State": STATE,
                "Latitude": DISTRICT_COORDS[district]["lat"],
                "Longitude": DISTRICT_COORDS[district]["lon"],
                "Agro_Zone": DISTRICT_COORDS[district]["agro_zone"],
                "Year": year,
                "Month": month,
                "Quarter": MONTH_QUARTER_MAP[month],
                "Season": MONTH_SEASON_MAP[month],
                "Rainfall_mm": round(rainfall_mm, 2) if not np.isnan(rainfall_mm) else np.nan,
                "Temperature_C": round(temperature, 2) if not np.isnan(temperature) else np.nan,
                "Temp_Max_C": round(temperature_max, 2) if not np.isnan(temperature_max) else np.nan,
                "Temp_Min_C": round(temperature_min, 2) if not np.isnan(temperature_min) else np.nan,
                "Humidity_pct": round(humidity, 2) if not np.isnan(humidity) else np.nan,
                "Soil_Moisture_pct": round(soil_moisture, 2) if not np.isnan(soil_moisture) else np.nan,
                "Solar_Radiation_MJ_m2_day": round(solar_radiation, 2) if not np.isnan(solar_radiation) else np.nan,
                "Data_Source": "NASA_POWER_AG_MERRA2",
                "Is_Synthetic": False,
            })

    df = pd.DataFrame(rows)

    if df.empty:
        raise ValueError("Monthly NASA POWER dataset is empty.")

    return df.sort_values(
        ["District", "Year", "Month"]
    ).reset_index(drop=True)


# ============================================================
# NEW: DAILY NASA POWER DATA COLLECTION
# ============================================================

def fetch_nasa_power_daily() -> Dict[str, dict]:
    """Fetch daily NASA POWER climate data for all districts."""

    raw_responses = {}

    for district, info in DISTRICT_COORDS.items():

        params = {
            "parameters": ",".join(NASA_PARAMETERS),
            "community": "AG",
            "longitude": info["lon"],
            "latitude": info["lat"],
            "start": f"{STUDY_YEAR_START}0101",
            "end": f"{STUDY_YEAR_END}1231",
            "format": "JSON",
            "time-standard": "UTC",
        }

        print(
            f"\nFetching DAILY NASA POWER data for {district}..."
        )

        response = requests.get(
            NASA_POWER_DAILY_URL,
            params=params,
            timeout=180
        )

        response.raise_for_status()

        raw_responses[district] = response.json()

        print(
            f"Successfully downloaded daily data for {district}."
        )

    NASA_POWER_DAILY_RAW_JSON.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        NASA_POWER_DAILY_RAW_JSON,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(raw_responses, file, indent=2)

    print(
        f"\nSaved daily raw JSON -> {NASA_POWER_DAILY_RAW_JSON}"
    )

    return raw_responses


def parse_nasa_power_to_daily_df(
    raw_responses: Dict[str, dict]
) -> pd.DataFrame:
    """Convert daily NASA POWER JSON into a clean DataFrame."""

    rows = []

    for district, payload in raw_responses.items():

        parameters = payload["properties"]["parameter"]

        parameter_metadata = payload.get(
            "parameters", {}
        )

        solar_units = parameter_metadata.get(
            "ALLSKY_SFC_SW_DWN", {}
        ).get("units", "MJ/m^2/day")

        date_keys = sorted(parameters["T2M"].keys())

        for date_key in date_keys:

            year = int(date_key[:4])

            if year < STUDY_YEAR_START or year > STUDY_YEAR_END:
                continue

            date_value = pd.to_datetime(
                date_key,
                format="%Y%m%d"
            )

            month = date_value.month

            def safe_value(parameter_name):

                value = parameters.get(
                    parameter_name, {}
                ).get(date_key, -999.0)

                if value is None:
                    return np.nan

                value = float(value)

                if value <= -900:
                    return np.nan

                return value

            rainfall = safe_value("PRECTOTCORR")
            temperature = safe_value("T2M")
            temperature_max = safe_value("T2M_MAX")
            temperature_min = safe_value("T2M_MIN")
            humidity = safe_value("RH2M")
            soil_moisture = safe_value("GWETROOT")

            solar_radiation = safe_value(
                "ALLSKY_SFC_SW_DWN"
            )

            if not np.isnan(soil_moisture):
                soil_moisture *= 100.0

            if (
                not np.isnan(solar_radiation)
                and "kw" in solar_units.lower()
            ):
                solar_radiation *= 3.6

            rows.append({
                "District": district,
                "State": STATE,
                "Latitude": DISTRICT_COORDS[district]["lat"],
                "Longitude": DISTRICT_COORDS[district]["lon"],
                "Agro_Zone": DISTRICT_COORDS[district]["agro_zone"],
                "Date": date_value.strftime("%Y-%m-%d"),
                "Year": year,
                "Month": month,
                "Day": int(date_value.day),
                "DayOfYear": int(date_value.dayofyear),
                "Season": MONTH_SEASON_MAP[month],
                "Rainfall_mm": round(rainfall, 2) if not np.isnan(rainfall) else np.nan,
                "Temperature_C": round(temperature, 2) if not np.isnan(temperature) else np.nan,
                "Temp_Max_C": round(temperature_max, 2) if not np.isnan(temperature_max) else np.nan,
                "Temp_Min_C": round(temperature_min, 2) if not np.isnan(temperature_min) else np.nan,
                "Humidity_pct": round(humidity, 2) if not np.isnan(humidity) else np.nan,
                "Soil_Moisture_pct": round(soil_moisture, 2) if not np.isnan(soil_moisture) else np.nan,
                "Solar_Radiation_MJ_m2_day": round(solar_radiation, 2) if not np.isnan(solar_radiation) else np.nan,
                "Data_Source": "NASA_POWER_AG_DAILY",
                "Is_Synthetic": False,
            })

    daily_df = pd.DataFrame(rows)

    if daily_df.empty:
        raise ValueError(
            "NASA POWER returned no daily climate records."
        )

    daily_df = daily_df.sort_values(
        ["District", "Date"]
    ).reset_index(drop=True)

    duplicate_count = daily_df.duplicated(
        subset=["District", "Date"]
    ).sum()

    if duplicate_count > 0:
        raise ValueError(
            f"Found {duplicate_count} duplicate district-date records."
        )

    return daily_df


def run_daily_data_collection(
    use_cached_json: bool = False
) -> pd.DataFrame:
    """Download and save the separate daily climate dataset."""

    if (
        use_cached_json
        and NASA_POWER_DAILY_RAW_JSON.exists()
    ):

        print(
            f"Loading cached daily data from "
            f"{NASA_POWER_DAILY_RAW_JSON}"
        )

        with open(
            NASA_POWER_DAILY_RAW_JSON,
            "r",
            encoding="utf-8"
        ) as file:
            raw_responses = json.load(file)

    else:
        raw_responses = fetch_nasa_power_daily()

    daily_df = parse_nasa_power_to_daily_df(
        raw_responses
    )

    CLIMATE_DAILY_RAW_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    daily_df.to_csv(
        CLIMATE_DAILY_RAW_FILE,
        index=False
    )

    print("\n========== DAILY DATASET SUMMARY ==========")

    print(f"Total daily records: {len(daily_df)}")

    print(
        f"Number of districts: "
        f"{daily_df['District'].nunique()}"
    )

    print(
        f"Date range: {daily_df['Date'].min()} "
        f"to {daily_df['Date'].max()}"
    )

    print("\nRecords per district:")
    print(daily_df.groupby("District").size())

    print("\nMissing values:")
    print(daily_df.isna().sum())

    print(
        f"\nDaily dataset saved -> {CLIMATE_DAILY_RAW_FILE}"
    )

    return daily_df


# ============================================================
# EXISTING: SYNTHETIC SEASONAL CROP-YIELD DATASET
# ============================================================

def generate_seasonal_crop_yield_demo(
    climate_df: pd.DataFrame
) -> pd.DataFrame:
    """Generate a separately labelled synthetic crop-yield dataset."""

    rng = np.random.default_rng(RANDOM_SEED)

    crop_specs = {
        "Soybean": {
            "season": "Kharif", "category": "Oilseed",
            "base_yield": 1.65, "opt_rain": 620.0,
            "opt_temp": 26.5, "opt_sm": 58.0,
            "area_base": 95000
        },
        "Bajra": {
            "season": "Kharif", "category": "Cereal",
            "base_yield": 1.25, "opt_rain": 440.0,
            "opt_temp": 28.0, "opt_sm": 48.0,
            "area_base": 115000
        },
        "Cotton": {
            "season": "Kharif", "category": "Cash Crop",
            "base_yield": 1.50, "opt_rain": 580.0,
            "opt_temp": 27.5, "opt_sm": 55.0,
            "area_base": 105000
        },
        "Jowar": {
            "season": "Rabi", "category": "Cereal",
            "base_yield": 1.18, "opt_rain": 130.0,
            "opt_temp": 23.5, "opt_sm": 46.0,
            "area_base": 140000
        },
        "Wheat": {
            "season": "Rabi", "category": "Cereal",
            "base_yield": 2.15, "opt_rain": 160.0,
            "opt_temp": 22.0, "opt_sm": 54.0,
            "area_base": 68000
        },
        "Gram": {
            "season": "Rabi", "category": "Pulse",
            "base_yield": 1.05, "opt_rain": 115.0,
            "opt_temp": 23.0, "opt_sm": 45.0,
            "area_base": 82000
        },
        "Groundnut": {
            "season": "Zaid", "category": "Oilseed",
            "base_yield": 1.55, "opt_rain": 85.0,
            "opt_temp": 29.5, "opt_sm": 44.0,
            "area_base": 24000
        },
    }

    district_soil_factor = {
        "Pune": 1.06,
        "Satara": 1.10,
        "Nashik": 1.04,
        "Ahilyanagar": 0.93,
        "Solapur": 0.87,
    }

    seasonal_clim = (
        climate_df.groupby(
            ["District", "Year", "Season"],
            as_index=False
        )
        .agg(
            Seasonal_Rainfall_mm=("Rainfall_mm", "sum"),
            Mean_Temperature_C=("Temperature_C", "mean"),
            Mean_Humidity_pct=("Humidity_pct", "mean"),
            Mean_Soil_Moisture_pct=("Soil_Moisture_pct", "mean"),
            Mean_Solar_MJ=("Solar_Radiation_MJ_m2_day", "mean"),
        )
    )

    records = []

    for _, srow in seasonal_clim.iterrows():

        district = srow["District"]
        year = int(srow["Year"])
        season = srow["Season"]

        rain = float(srow["Seasonal_Rainfall_mm"])
        temp = float(srow["Mean_Temperature_C"])
        hum = float(srow["Mean_Humidity_pct"])
        sm = float(srow["Mean_Soil_Moisture_pct"])

        for crop_entry in CROP_CATALOG[season]:

            crop_name = crop_entry["crop"]
            spec = crop_specs[crop_name]

            rain_ratio = min(
                rain / max(spec["opt_rain"], 1.0),
                1.35
            )

            rain_response = (
                1.0
                - 0.55 * max(0.0, 1.0 - rain_ratio) ** 1.4
                - 0.15 * max(0.0, rain_ratio - 1.15)
            )

            temp_penalty = (
                0.032 * max(0.0, temp - spec["opt_temp"]) ** 1.3
            )

            sm_bonus = 0.012 * (sm - spec["opt_sm"])
            hum_adj = 0.004 * (hum - 58.0)

            ndvi_mean = np.clip(
                0.32
                + 0.0042 * (sm - 40.0)
                + 0.0025 * (hum - 50.0)
                + 0.08 * min(rain_ratio, 1.2)
                - 0.012 * max(0.0, temp - 30.0)
                + rng.normal(0.0, 0.025),
                0.18,
                0.85
            )

            district_factor = district_soil_factor[district]

            yield_ton_ha = (
                spec["base_yield"]
                * district_factor
                * (
                    rain_response
                    + sm_bonus
                    + hum_adj
                    - temp_penalty
                )
            )

            yield_ton_ha = float(
                np.clip(
                    yield_ton_ha + rng.normal(0.0, 0.09),
                    0.32,
                    3.60
                )
            )

            area_ha = float(
                round(
                    spec["area_base"]
                    * district_factor
                    * np.clip(
                        0.88
                        + 0.14 * rain_ratio
                        + rng.normal(0.0, 0.04),
                        0.65,
                        1.25
                    ),
                    0
                )
            )

            production_ton = round(
                area_ha * yield_ton_ha,
                2
            )

            records.append({
                "District": district,
                "State": STATE,
                "Year": year,
                "Season": season,
                "Crop_Name": crop_name,
                "Crop_Category": spec["category"],
                "Cultivated_Area_ha": area_ha,
                "Production_tonnes": production_ton,
                "Crop_Yield_ton_ha": round(yield_ton_ha, 3),
                "Synthetic_NDVI_Proxy": round(float(ndvi_mean), 3),
                "Data_Source": "Synthetic_Agronomic_Model_Linked_To_NASA_POWER",
                "Is_Synthetic": True,
            })

    return pd.DataFrame(records).sort_values(
        ["District", "Year", "Season", "Crop_Name"]
    ).reset_index(drop=True)


# ============================================================
# EXISTING: METADATA AND PROVENANCE REPORTS
# ============================================================

def write_metadata_reports(
    climate_df: pd.DataFrame,
    crop_df: pd.DataFrame
) -> None:
    """Create data dictionary, coverage and provenance reports."""

    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    data_dictionary = {
        "project": "DroughtLens AI",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "datasets": {
            "climate_monthly_raw.csv": {
                "grain": "District x Year x Month",
                "rows": int(len(climate_df)),
                "source": "NASA POWER Agroclimatology Monthly API",
                "url": NASA_POWER_URL,
                "is_synthetic": False,
            },
            "climate_daily_raw.csv": {
                "grain": "District x Date",
                "source": "NASA POWER Agroclimatology Daily API",
                "url": NASA_POWER_DAILY_URL,
                "is_synthetic": False,
                "description": (
                    "Daily gridded climate estimates at representative "
                    "district coordinates. Not ground-station observations."
                ),
            },
            "crop_yield_seasonal_raw.csv": {
                "grain": "District x Year x Season x Crop_Name",
                "rows": int(len(crop_df)),
                "source": "Synthetic Agronomic Demonstration Dataset",
                "is_synthetic": True,
                "disclaimer": (
                    "Synthetic demonstration data conditioned on "
                    "real NASA POWER climate summaries."
                ),
            },
        },
    }

    with open(
        METADATA_DIR / "data_dictionary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(data_dictionary, file, indent=2)

    coverage = {
        "climate_monthly": {
            "total_rows": int(len(climate_df)),
            "districts": sorted(
                climate_df["District"].unique().tolist()
            ),
            "year_min": int(climate_df["Year"].min()),
            "year_max": int(climate_df["Year"].max()),
            "rows_per_district": {
                k: int(v)
                for k, v in climate_df["District"].value_counts().items()
            },
            "missing_values": {
                k: int(v)
                for k, v in climate_df.isna().sum().items()
            },
        },
        "crop_yield_seasonal": {
            "total_rows": int(len(crop_df)),
            "districts": sorted(
                crop_df["District"].unique().tolist()
            ),
            "seasons": sorted(
                crop_df["Season"].unique().tolist()
            ),
            "crops": sorted(
                crop_df["Crop_Name"].unique().tolist()
            ),
            "year_min": int(crop_df["Year"].min()),
            "year_max": int(crop_df["Year"].max()),
            "is_synthetic": True,
        },
    }

    with open(
        METADATA_DIR / "data_coverage.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(coverage, file, indent=2)

    provenance_md = f"""# DroughtLens AI — Dataset Provenance & Coverage Report

Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}

## 1. Real Monthly Climate Dataset

- File: `climate_monthly_raw.csv`
- Source: NASA POWER Agroclimatology Monthly API.
- Endpoint: `{NASA_POWER_URL}`
- Geography: Five Maharashtra districts.
- Period: {STUDY_YEAR_START}-{STUDY_YEAR_END}
- Records: {len(climate_df)}
- Grain: District × Year × Month.
- Is Synthetic: False.

## 2. Real Daily Climate Dataset

- File: `climate_daily_raw.csv`
- Source: NASA POWER Agroclimatology Daily API.
- Endpoint: `{NASA_POWER_DAILY_URL}`
- Geography: Five Maharashtra district representative coordinates.
- Period: {STUDY_YEAR_START}-{STUDY_YEAR_END}
- Grain: District × Date.
- Is Synthetic: False.
- Daily records will be reported after the daily collection function runs.
- These are gridded NASA POWER estimates, not ground-station observations.

## 3. Synthetic Crop-Yield Dataset

- File: `crop_yield_seasonal_raw.csv`
- Records: {len(crop_df)}
- Grain: District × Year × Season × Crop.
- Is Synthetic: True.
- Purpose: Academic demonstration of crop-yield modelling and analytics.
"""

    with open(
        REPORTS_DIR / "dataset_provenance_report.md",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(provenance_md)


# ============================================================
# EXISTING: MONTHLY DATA COLLECTION PIPELINE
# ============================================================

def run_data_collection(
    use_cached_json: bool = False
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run monthly data collection and generate crop dataset."""

    if (
        use_cached_json
        and NASA_POWER_RAW_JSON.exists()
    ):

        print(
            f"Loading cached monthly JSON from {NASA_POWER_RAW_JSON}"
        )

        with open(
            NASA_POWER_RAW_JSON,
            "r",
            encoding="utf-8"
        ) as file:
            raw_responses = json.load(file)

    else:
        raw_responses = fetch_nasa_power_monthly()

    climate_df = parse_nasa_power_to_monthly_df(
        raw_responses
    )

    CLIMATE_RAW_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    climate_df.to_csv(
        CLIMATE_RAW_FILE,
        index=False
    )

    print(
        f"Saved monthly climate dataset "
        f"({climate_df.shape}) -> {CLIMATE_RAW_FILE}"
    )

    crop_df = generate_seasonal_crop_yield_demo(
        climate_df
    )

    crop_df.to_csv(
        CROP_YIELD_RAW_FILE,
        index=False
    )

    print(
        f"Saved seasonal crop dataset "
        f"({crop_df.shape}) -> {CROP_YIELD_RAW_FILE}"
    )

    write_metadata_reports(climate_df, crop_df)

    print("Saved monthly metadata and provenance reports.")

    return climate_df, crop_df


# ============================================================
# MAIN EXECUTION
# ============================================================

if __name__ == "__main__":

    print("\n========================================")
    print(" DROUGHTLENS AI - DATA COLLECTION")
    print("========================================")

    # Step 1: Existing monthly collection
    monthly_df, crop_df = run_data_collection(
        use_cached_json=NASA_POWER_RAW_JSON.exists()
    )

    # Step 2: New daily climate collection
    daily_df = run_daily_data_collection(
        use_cached_json=NASA_POWER_DAILY_RAW_JSON.exists()
    )

    print("\n========================================")
    print(" DATA COLLECTION COMPLETED")
    print("========================================")

    print(f"Monthly climate records: {len(monthly_df)}")
    print(f"Daily climate records: {len(daily_df)}")
    print(f"Synthetic crop records: {len(crop_df)}")
