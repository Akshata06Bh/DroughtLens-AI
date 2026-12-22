
"""
Phase 5 (Unit 2): OLAP Operations Engine for DroughtLens AI.

Supports:
1. Monthly climate OLAP operations.
2. Seasonal crop-yield OLAP operations (synthetic demonstration data).
3. Daily climate OLAP operations using 20,090 NASA POWER records.

Operations:
Roll-up, Drill-down, Slice, Dice, and Pivot.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import TABLES_DIR
from src.warehouse.warehouse_manager import WarehouseManager


# ===========================================================================
# 1. MONTHLY CLIMATE DIMENSIONS AND MEASURES
# ===========================================================================

CLIMATE_DIMENSIONS = {
    "District": "r.District_Name",
    "Year": "t.Year",
    "Quarter": "t.Quarter",
    "Season": "t.Season",
    "Month": "t.Month",
    "Severity": "d.Severity_Label",
}

CLIMATE_MEASURES = {
    "Rainfall_mm": {
        "col": "f.Rainfall_mm",
        "allow_sum": True,
        "unit": "mm",
    },
    "Temperature_C": {
        "col": "f.Temperature_C",
        "allow_sum": False,
        "unit": "°C",
    },
    "Humidity_pct": {
        "col": "f.Humidity_pct",
        "allow_sum": False,
        "unit": "%",
    },
    "Soil_Moisture_pct": {
        "col": "f.Soil_Moisture_pct",
        "allow_sum": False,
        "unit": "%",
    },
    "Drought_Index": {
        "col": "f.Drought_Index",
        "allow_sum": False,
        "unit": "index (0-5)",
    },
}


# ===========================================================================
# 2. SEASONAL CROP DIMENSIONS AND MEASURES
# ===========================================================================

CROP_MEASURES = {
    "Crop_Yield_ton_ha": {
        "col": "fy.Crop_Yield_ton_ha",
        "allow_sum": False,
        "unit": "tonnes/ha",
    },
    "Production_tonnes": {
        "col": "fy.Production_tonnes",
        "allow_sum": True,
        "unit": "tonnes",
    },
    "Cultivated_Area_ha": {
        "col": "fy.Cultivated_Area_ha",
        "allow_sum": True,
        "unit": "ha",
    },
    "Synthetic_NDVI_Proxy": {
        "col": "fy.Synthetic_NDVI_Proxy",
        "allow_sum": False,
        "unit": "index (0-1)",
    },
}


# ===========================================================================
# 3. DAILY CLIMATE DIMENSIONS AND MEASURES
# ===========================================================================

DAILY_DIMENSIONS = {
    "District": "r.District_Name",
    "Year": "f.Year",
    "Month": "f.Month",
    "Day": "f.Day",
    "Date": "f.Observation_Date",
    "Season": "f.Season",
    "DayOfYear": "f.DayOfYear",
}

DAILY_MEASURES = {
    "Rainfall_mm": {
        "col": "f.Rainfall_mm",
        "allow_sum": True,
        "unit": "mm",
    },
    "Temperature_C": {
        "col": "f.Temperature_C",
        "allow_sum": False,
        "unit": "°C",
    },
    "Temp_Max_C": {
        "col": "f.Temp_Max_C",
        "allow_sum": False,
        "unit": "°C",
    },
    "Temp_Min_C": {
        "col": "f.Temp_Min_C",
        "allow_sum": False,
        "unit": "°C",
    },
    "Humidity_pct": {
        "col": "f.Humidity_pct",
        "allow_sum": False,
        "unit": "%",
    },
    "Soil_Moisture_pct": {
        "col": "f.Soil_Moisture_pct",
        "allow_sum": False,
        "unit": "%",
    },
    "Solar_Radiation_MJ_m2_day": {
        "col": "f.Solar_Radiation_MJ_m2_day",
        "allow_sum": False,
        "unit": "MJ/m²/day",
    },
}


# ===========================================================================
# 4. ALLOWED AGGREGATION FUNCTIONS
# ===========================================================================

ALLOWED_AGGS = {"AVG", "SUM", "MIN", "MAX", "COUNT"}


def _safe_agg(
    measure: str,
    agg: str,
    meta: dict,
) -> tuple[str, Optional[str]]:
    """
    Prevent scientifically invalid aggregation.

    SUM is not allowed for temperature, humidity,
    soil moisture, crop yield, or index values.
    """

    agg_u = agg.upper()

    if agg_u not in ALLOWED_AGGS:
        raise ValueError(
            f"Unsupported aggregation '{agg}'. "
            f"Allowed: {sorted(ALLOWED_AGGS)}"
        )

    if agg_u == "SUM" and not meta["allow_sum"]:
        return (
            "AVG",
            f"Aggregation adjusted from SUM to AVG because "
            f"summing {measure} ({meta['unit']}) is scientifically invalid.",
        )

    return agg_u, None


# ===========================================================================
# 5. ORIGINAL MONTHLY AND CROP OLAP QUERY ENGINE
# ===========================================================================

def execute_olap_query(
    operation: str,
    dimensions: List[str],
    measure: str = "Rainfall_mm",
    agg: str = "AVG",
    district: Optional[str] = None,
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
    season: Optional[str] = None,
    crop: Optional[str] = None,
    pivot_col: Optional[str] = None,
) -> dict:
    """Execute OLAP queries on monthly climate or crop-yield facts."""

    wm = WarehouseManager()
    op = operation.lower().strip()

    use_crop_fact = (
        measure in CROP_MEASURES
        or bool(crop)
        or ("Crop" in dimensions)
    )

    if use_crop_fact and measure not in CROP_MEASURES:
        measure = "Crop_Yield_ton_ha"

    if not use_crop_fact:

        if measure not in CLIMATE_MEASURES:
            raise ValueError(f"Unknown monthly climate measure: {measure}")

        m_meta = CLIMATE_MEASURES[measure]
        dim_map = CLIMATE_DIMENSIONS

        base_from = (
            "FROM Fact_Climate f "
            "JOIN Dim_Region r ON f.Region_ID = r.Region_ID "
            "JOIN Dim_Time t ON f.Time_ID = t.Time_ID "
            "JOIN Dim_Drought d ON f.Drought_ID = d.Drought_ID"
        )

        year_col = "t.Year"
        season_col = "t.Season"
        dist_col = "r.District_Name"

    else:

        m_meta = CROP_MEASURES[measure]

        dim_map = {
            "District": "r.District_Name",
            "Year": "st.Year",
            "Season": "st.Season",
            "Crop": "c.Crop_Name",
        }

        base_from = (
            "FROM Fact_Crop_Yield fy "
            "JOIN Dim_Region r ON fy.Region_ID = r.Region_ID "
            "JOIN Dim_Season_Time st "
            "ON fy.Season_Time_ID = st.Season_Time_ID "
            "JOIN Dim_Crop c ON fy.Crop_ID = c.Crop_ID"
        )

        year_col = "st.Year"
        season_col = "st.Season"
        dist_col = "r.District_Name"

    valid_dims = [
        dimension
        for dimension in dimensions
        if dimension in dim_map
    ]

    if not valid_dims:
        valid_dims = ["District"]

    safe_agg, agg_note = _safe_agg(measure, agg, m_meta)

    where_clauses = []
    params = []

    if district and district != "All":
        where_clauses.append(f"{dist_col} = ?")
        params.append(district)

    if year_start is not None:
        where_clauses.append(f"{year_col} >= ?")
        params.append(int(year_start))

    if year_end is not None:
        where_clauses.append(f"{year_col} <= ?")
        params.append(int(year_end))

    if season and season != "All":
        where_clauses.append(f"{season_col} = ?")
        params.append(season)

    if crop and crop != "All" and use_crop_fact:
        where_clauses.append("c.Crop_Name = ?")
        params.append(crop)

    where_sql = (
        f" WHERE {' AND '.join(where_clauses)}"
        if where_clauses else ""
    )

    select_dims = ", ".join(
        f"{dim_map[d]} AS {d}"
        for d in valid_dims
    )

    group_dims = ", ".join(
        dim_map[d]
        for d in valid_dims
    )

    sql = (
        f"SELECT {select_dims}, "
        f"ROUND({safe_agg}({m_meta['col']}), 3) AS Value, "
        f"COUNT(*) AS Record_Count "
        f"{base_from}"
        f"{where_sql} "
        f"GROUP BY {group_dims} "
        f"ORDER BY {group_dims}"
    )

    rows = wm.query(sql, tuple(params))

    # Pivot operation
    pivot_table = None

    if op == "pivot" and len(valid_dims) >= 2:

        row_dim = valid_dims[0]

        col_dim = (
            pivot_col
            if pivot_col in valid_dims and pivot_col != row_dim
            else valid_dims[1]
        )

        col_keys = sorted({
            str(record[col_dim])
            for record in rows
        })

        grouped = {}

        for record in rows:

            row_key = str(record[row_dim])
            col_key = str(record[col_dim])

            if row_key not in grouped:
                grouped[row_key] = {row_dim: row_key}

            grouped[row_key][col_key] = record["Value"]

        pivot_table = {
            "row_dimension": row_dim,
            "col_dimension": col_dim,
            "columns": [row_dim] + col_keys,
            "rows": list(grouped.values()),
        }

    if rows:

        sorted_vals = sorted(
            rows,
            key=lambda record: record["Value"],
        )

        low_row = sorted_vals[0]
        high_row = sorted_vals[-1]

        interpretation = (
            f"Across {len(rows)} grouped warehouse cells for "
            f"{safe_agg}({measure}), values range from "
            f"{low_row['Value']} {m_meta['unit']} to "
            f"{high_row['Value']} {m_meta['unit']}."
        )

    else:

        interpretation = (
            "No warehouse records matched the selected filter criteria."
        )

    return {
        "operation": op,
        "fact_table": (
            "Fact_Crop_Yield (Synthetic Demo)"
            if use_crop_fact
            else "Fact_Climate (NASA POWER Monthly)"
        ),
        "dimensions": valid_dims,
        "measure": measure,
        "unit": m_meta["unit"],
        "aggregation": safe_agg,
        "aggregation_note": agg_note,
        "filters": {
            "district": district,
            "year_start": year_start,
            "year_end": year_end,
            "season": season,
            "crop": crop,
        },
        "sql_query": sql,
        "sql_params": params,
        "row_count": len(rows),
        "records": rows,
        "pivot_table": pivot_table,
        "interpretation": interpretation,
    }


# ===========================================================================
# 6. ORIGINAL MONTHLY AND CROP OLAP SHOWCASE
# ===========================================================================

def generate_olap_showcase() -> dict:
    """Generate the five original monthly/crop OLAP operations."""

    print("[START] Generating monthly and crop OLAP operations...")

    showcase = {

        "roll_up": {
            "definition": (
                "Aggregates monthly observations into "
                "District x Year rainfall summaries."
            ),
            "result": execute_olap_query(
                "roll_up",
                ["District", "Year"],
                measure="Rainfall_mm",
                agg="SUM",
            ),
        },

        "drill_down": {
            "definition": (
                "Navigates to Quarter x Month granularity "
                "for Pune during 2023."
            ),
            "result": execute_olap_query(
                "drill_down",
                ["Year", "Quarter", "Month"],
                measure="Rainfall_mm",
                agg="AVG",
                district="Pune",
                year_start=2023,
                year_end=2023,
            ),
        },

        "slice": {
            "definition": (
                "Fixes Season = Kharif across districts and years."
            ),
            "result": execute_olap_query(
                "slice",
                ["District"],
                measure="Drought_Index",
                agg="AVG",
                season="Kharif",
            ),
        },

        "dice": {
            "definition": (
                "Analyzes Kharif season soil moisture "
                "between 2018 and 2023."
            ),
            "result": execute_olap_query(
                "dice",
                ["District", "Year"],
                measure="Soil_Moisture_pct",
                agg="AVG",
                year_start=2018,
                year_end=2023,
                season="Kharif",
            ),
        },

        "pivot": {
            "definition": (
                "Compares average monthly rainfall "
                "across districts and seasons."
            ),
            "result": execute_olap_query(
                "pivot",
                ["District", "Season"],
                measure="Rainfall_mm",
                agg="AVG",
                pivot_col="Season",
            ),
        },
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    output_file = TABLES_DIR / "olap_showcase.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(showcase, file, indent=2)

    print(f"[OK] Monthly OLAP showcase saved -> {output_file}")

    return showcase


# ===========================================================================
# 7. DAILY CLIMATE OLAP QUERY ENGINE
# ===========================================================================

def execute_daily_olap_query(
    operation: str,
    dimensions: List[str],
    measure: str = "Rainfall_mm",
    agg: str = "AVG",
    district: Optional[str] = None,
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
    season: Optional[str] = None,
    pivot_col: Optional[str] = None,
) -> dict:
    """Execute validated OLAP queries against Fact_Daily_Climate."""

    wm = WarehouseManager()
    op = operation.lower().strip()

    if measure not in DAILY_MEASURES:
        raise ValueError(
            f"Unknown daily climate measure: {measure}"
        )

    m_meta = DAILY_MEASURES[measure]

    valid_dims = [
        dimension
        for dimension in dimensions
        if dimension in DAILY_DIMENSIONS
    ]

    if not valid_dims:
        valid_dims = ["District"]

    safe_agg, agg_note = _safe_agg(
        measure,
        agg,
        m_meta,
    )

    base_from = (
        "FROM Fact_Daily_Climate f "
        "JOIN Dim_Region r ON f.Region_ID = r.Region_ID"
    )

    where_clauses = []
    params = []

    if district and district != "All":
        where_clauses.append("r.District_Name = ?")
        params.append(district)

    if year_start is not None:
        where_clauses.append("f.Year >= ?")
        params.append(int(year_start))

    if year_end is not None:
        where_clauses.append("f.Year <= ?")
        params.append(int(year_end))

    if season and season != "All":
        where_clauses.append("f.Season = ?")
        params.append(season)

    where_sql = (
        f" WHERE {' AND '.join(where_clauses)}"
        if where_clauses else ""
    )

    select_dims = ", ".join(
        f"{DAILY_DIMENSIONS[d]} AS {d}"
        for d in valid_dims
    )

    group_dims = ", ".join(
        DAILY_DIMENSIONS[d]
        for d in valid_dims
    )

    sql = (
        f"SELECT {select_dims}, "
        f"ROUND({safe_agg}({m_meta['col']}), 3) AS Value, "
        f"COUNT(*) AS Record_Count "
        f"{base_from}"
        f"{where_sql} "
        f"GROUP BY {group_dims} "
        f"ORDER BY {group_dims}"
    )

    rows = wm.query(sql, tuple(params))

    # Daily pivot operation
    pivot_table = None

    if op == "pivot" and len(valid_dims) >= 2:

        row_dim = valid_dims[0]

        col_dim = (
            pivot_col
            if pivot_col in valid_dims and pivot_col != row_dim
            else valid_dims[1]
        )

        col_keys = sorted({
            str(record[col_dim])
            for record in rows
        })

        grouped = {}

        for record in rows:

            row_key = str(record[row_dim])
            col_key = str(record[col_dim])

            if row_key not in grouped:
                grouped[row_key] = {row_dim: row_key}

            grouped[row_key][col_key] = record["Value"]

        pivot_table = {
            "row_dimension": row_dim,
            "col_dimension": col_dim,
            "columns": [row_dim] + col_keys,
            "rows": list(grouped.values()),
        }

    if rows:

        values = [
            record["Value"]
            for record in rows
        ]

        interpretation = (
            f"Daily warehouse analysis contains {len(rows)} grouped cells. "
            f"{safe_agg}({measure}) ranges from "
            f"{min(values)} to {max(values)} {m_meta['unit']}."
        )

    else:

        interpretation = (
            "No daily warehouse records matched the selected filters."
        )

    return {
        "operation": op,
        "fact_table": "Fact_Daily_Climate (NASA POWER Daily)",
        "dimensions": valid_dims,
        "measure": measure,
        "unit": m_meta["unit"],
        "aggregation": safe_agg,
        "aggregation_note": agg_note,
        "filters": {
            "district": district,
            "year_start": year_start,
            "year_end": year_end,
            "season": season,
        },
        "sql_query": sql,
        "sql_params": params,
        "row_count": len(rows),
        "records": rows,
        "pivot_table": pivot_table,
        "interpretation": interpretation,
    }


# ===========================================================================
# 8. DAILY CLIMATE OLAP SHOWCASE
# ===========================================================================

def generate_daily_olap_showcase() -> dict:
    """Generate all five OLAP operations using daily climate records."""

    print("[START] Generating daily OLAP operations...")

    showcase = {

        "roll_up": {
            "definition": (
                "Aggregates daily rainfall into District x Year summaries."
            ),
            "result": execute_daily_olap_query(
                "roll_up",
                ["District", "Year"],
                measure="Rainfall_mm",
                agg="SUM",
            ),
        },

        "drill_down": {
            "definition": (
                "Drills down from year to month and day "
                "for Pune during 2023."
            ),
            "result": execute_daily_olap_query(
                "drill_down",
                ["Year", "Month", "Day"],
                measure="Rainfall_mm",
                agg="SUM",
                district="Pune",
                year_start=2023,
                year_end=2023,
            ),
        },

        "slice": {
            "definition": (
                "Analyzes average soil moisture during Kharif season."
            ),
            "result": execute_daily_olap_query(
                "slice",
                ["District"],
                measure="Soil_Moisture_pct",
                agg="AVG",
                season="Kharif",
            ),
        },

        "dice": {
            "definition": (
                "Selects daily Kharif rainfall between 2018 and 2023 "
                "across all five districts."
            ),
            "result": execute_daily_olap_query(
                "dice",
                ["District", "Year"],
                measure="Rainfall_mm",
                agg="SUM",
                year_start=2018,
                year_end=2023,
                season="Kharif",
            ),
        },

        "pivot": {
            "definition": (
                "Compares average daily rainfall across "
                "districts and seasons."
            ),
            "result": execute_daily_olap_query(
                "pivot",
                ["District", "Season"],
                measure="Rainfall_mm",
                agg="AVG",
                pivot_col="Season",
            ),
        },
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    output_file = TABLES_DIR / "daily_olap_showcase.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(showcase, file, indent=2)

    print("[OK] Daily OLAP showcase generated.")

    for operation, details in showcase.items():
        print(
            f"[OK] {operation}: "
            f"{details['result']['row_count']} grouped records"
        )

    print(f"[OK] Daily OLAP report saved -> {output_file}")

    return showcase


# ===========================================================================
# 9. MAIN EXECUTION
# ===========================================================================

if __name__ == "__main__":

    print("=" * 65)
    print("DROUGHTLENS AI - OLAP OPERATIONS")
    print("=" * 65)

    # Original monthly and crop operations
    monthly_results = generate_olap_showcase()

    print()

    # New daily climate operations
    daily_results = generate_daily_olap_showcase()

    print()
    print("=" * 65)
    print("ALL OLAP OPERATIONS COMPLETED SUCCESSFULLY")
    print("=" * 65)
