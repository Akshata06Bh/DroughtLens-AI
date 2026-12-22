
"""
Daily Climate Data Service for DroughtLens AI.

Provides:
1. Daily dataset records with filtering and pagination.
2. Daily dataset summary.
3. Daily data quality report.
4. Daily EDA report.
"""

import json
from typing import Optional

import pandas as pd

from config.settings import (
    CLIMATE_DAILY_PROCESSED_FILE,
    REPORTS_DIR,
    TABLES_DIR,
)


def _load_daily_dataset() -> pd.DataFrame:
    """Load the processed daily climate dataset."""

    if not CLIMATE_DAILY_PROCESSED_FILE.exists():
        raise FileNotFoundError(
            "Daily climate dataset not found. "
            "Run the preprocessing pipeline first."
        )

    return pd.read_csv(CLIMATE_DAILY_PROCESSED_FILE)


def get_daily_dataset_records(
    district: Optional[str] = None,
    season: Optional[str] = None,
    year: Optional[int] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "asc",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """Return filtered and paginated daily climate records."""

    df = _load_daily_dataset()

    if district and district != "All":
        df = df[df["District"] == district]

    if season and season != "All":
        df = df[df["Season"] == season]

    if year is not None:
        df = df[df["Year"] == int(year)]

    if search:
        query = search.strip().lower()

        mask = df.astype(str).apply(
            lambda column: column.str.lower().str.contains(
                query,
                na=False,
                regex=False,
            )
        ).any(axis=1)

        df = df[mask]

    if sort_by and sort_by in df.columns:
        df = df.sort_values(
            sort_by,
            ascending=(sort_dir.lower() != "desc"),
        )

    total_records = len(df)

    start = (page - 1) * page_size
    end = start + page_size

    page_df = df.iloc[start:end].copy()

    # Convert date values into JSON-compatible strings.
    if "Date" in page_df.columns:
        page_df["Date"] = page_df["Date"].astype(str)

    records = page_df.to_dict(orient="records")

    return {
        "dataset": "daily_climate",
        "data_source": "NASA POWER Agroclimatology Daily",
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": max(
            1,
            (total_records + page_size - 1) // page_size,
        ),
        "columns": list(df.columns),
        "records": records,
    }


def get_daily_dataset_summary() -> dict:
    """Generate descriptive statistics for daily climate data."""

    df = _load_daily_dataset()

    df["Date"] = pd.to_datetime(df["Date"])

    district_counts = (
        df.groupby("District")
        .size()
        .to_dict()
    )

    annual_counts = (
        df.groupby("Year")
        .size()
        .to_dict()
    )

    rainfall_summary = {
        "total_rainfall_mm": round(
            float(df["Rainfall_mm"].sum()), 2
        ),
        "average_daily_rainfall_mm": round(
            float(df["Rainfall_mm"].mean()), 3
        ),
        "maximum_daily_rainfall_mm": round(
            float(df["Rainfall_mm"].max()), 3
        ),
    }

    temperature_summary = {
        "average_temperature_c": round(
            float(df["Temperature_C"].mean()), 2
        ),
        "maximum_temperature_c": round(
            float(df["Temp_Max_C"].max()), 2
        ),
        "minimum_temperature_c": round(
            float(df["Temp_Min_C"].min()), 2
        ),
    }

    return {
        "dataset": "Daily Climate Dataset",
        "data_source": "NASA POWER Agroclimatology",
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "date_range": {
            "start": df["Date"].min().strftime("%Y-%m-%d"),
            "end": df["Date"].max().strftime("%Y-%m-%d"),
        },
        "districts_covered": sorted(
            df["District"].dropna().unique().tolist()
        ),
        "district_wise_records": district_counts,
        "year_wise_records": annual_counts,
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_district_date_records": int(
            df.duplicated(["District", "Date"]).sum()
        ),
        "synthetic_records": int(
            df["Is_Synthetic"].astype(str)
            .str.lower()
            .isin(["true", "1", "yes"])
            .sum()
        ),
        "rainfall": rainfall_summary,
        "temperature": temperature_summary,
        "data_limitation": (
            "NASA POWER values represent gridded estimates at selected "
            "district reference coordinates, not district-wide ground "
            "station measurements."
        ),
    }


def get_daily_quality_report() -> dict:
    """Read the generated daily climate quality report."""

    path = REPORTS_DIR / "daily_climate_quality_report.json"

    if not path.exists():
        raise FileNotFoundError(
            "Daily climate quality report is unavailable. "
            "Run daily preprocessing first."
        )

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def get_daily_eda_report() -> dict:
    """Read the generated daily EDA summary."""

    path = TABLES_DIR / "daily_eda_summary.json"

    if not path.exists():
        raise FileNotFoundError(
            "Daily EDA report is unavailable. "
            "Run the EDA pipeline first."
        )

    return json.loads(
        path.read_text(encoding="utf-8")
    )
