"""
Phase 5 (Unit 2): OLAP Operations Engine for DroughtLens AI.
Executes Roll-up, Drill-down, Slice, Dice, and Pivot directly against the
SQLite Data Warehouse (database/warehouse.db) with scientific aggregation rules.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import TABLES_DIR
from src.warehouse.warehouse_manager import WarehouseManager

# Allowed dimensions mapped safely to SQL expressions (prevents SQL injection)
CLIMATE_DIMENSIONS = {
    "District": "r.District_Name",
    "Year": "t.Year",
    "Quarter": "t.Quarter",
    "Season": "t.Season",
    "Month": "t.Month",
    "Severity": "d.Severity_Label",
}

CLIMATE_MEASURES = {
    "Rainfall_mm": {"col": "f.Rainfall_mm", "allow_sum": True, "unit": "mm"},
    "Temperature_C": {"col": "f.Temperature_C", "allow_sum": False, "unit": "°C"},
    "Humidity_pct": {"col": "f.Humidity_pct", "allow_sum": False, "unit": "%"},
    "Soil_Moisture_pct": {"col": "f.Soil_Moisture_pct", "allow_sum": False, "unit": "%"},
    "Drought_Index": {"col": "f.Drought_Index", "allow_sum": False, "unit": "index (0-5)"},
}

CROP_MEASURES = {
    "Crop_Yield_ton_ha": {"col": "fy.Crop_Yield_ton_ha", "allow_sum": False, "unit": "tonnes/ha"},
    "Production_tonnes": {"col": "fy.Production_tonnes", "allow_sum": True, "unit": "tonnes"},
    "Cultivated_Area_ha": {"col": "fy.Cultivated_Area_ha", "allow_sum": True, "unit": "ha"},
    "Synthetic_NDVI_Proxy": {"col": "fy.Synthetic_NDVI_Proxy", "allow_sum": False, "unit": "index (0-1)"},
}

ALLOWED_AGGS = {"AVG", "SUM", "MIN", "MAX", "COUNT"}


def _safe_agg(measure: str, agg: str, meta: dict) -> tuple[str, Optional[str]]:
    """Enforce scientific rule: never SUM rates, temperatures, percentages, or indices."""
    agg_u = agg.upper()
    if agg_u not in ALLOWED_AGGS:
        raise ValueError(f"Unsupported aggregation '{agg}'. Allowed: {sorted(ALLOWED_AGGS)}")
    if agg_u == "SUM" and not meta["allow_sum"]:
        return "AVG", f"Aggregation adjusted from SUM to AVG because summing {measure} ({meta['unit']}) is scientifically invalid."
    return agg_u, None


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
    """Execute a validated, parameterized OLAP query on the SQLite warehouse."""
    wm = WarehouseManager()
    op = operation.lower().strip()

    use_crop_fact = measure in CROP_MEASURES or bool(crop) or ("Crop" in dimensions)
    if use_crop_fact and measure not in CROP_MEASURES:
        measure = "Crop_Yield_ton_ha"

    if not use_crop_fact:
        if measure not in CLIMATE_MEASURES:
            raise ValueError(f"Unknown measure: {measure}")
        m_meta = CLIMATE_MEASURES[measure]
        dim_map = CLIMATE_DIMENSIONS
        base_from = (
            "FROM Fact_Climate f "
            "JOIN Dim_Region r ON f.Region_ID = r.Region_ID "
            "JOIN Dim_Time t ON f.Time_ID = t.Time_ID "
            "JOIN Dim_Drought d ON f.Drought_ID = d.Drought_ID"
        )
        year_col, season_col, dist_col = "t.Year", "t.Season", "r.District_Name"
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
            "JOIN Dim_Season_Time st ON fy.Season_Time_ID = st.Season_Time_ID "
            "JOIN Dim_Crop c ON fy.Crop_ID = c.Crop_ID"
        )
        year_col, season_col, dist_col = "st.Year", "st.Season", "r.District_Name"

    valid_dims = [d for d in dimensions if d in dim_map]
    if not valid_dims:
        valid_dims = ["District"]

    safe_agg, agg_note = _safe_agg(measure, agg, m_meta)

    where_clauses: List[str] = []
    params: List[Any] = []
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

    where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    select_dims = ", ".join(f"{dim_map[d]} AS {d}" for d in valid_dims)
    group_dims = ", ".join(dim_map[d] for d in valid_dims)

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

    # Optional cross-tabulation for Pivot operation
    pivot_table = None
    if op == "pivot" and len(valid_dims) >= 2:
        row_dim = valid_dims[0]
        col_dim = pivot_col if (pivot_col and pivot_col in valid_dims and pivot_col != row_dim) else valid_dims[1]
        col_keys = sorted({str(r[col_dim]) for r in rows})
        grouped: Dict[str, Dict[str, Any]] = {}
        for r in rows:
            rk = str(r[row_dim])
            ck = str(r[col_dim])
            if rk not in grouped:
                grouped[rk] = {row_dim: rk}
            grouped[rk][ck] = r["Value"]
        pivot_table = {
            "row_dimension": row_dim,
            "col_dimension": col_dim,
            "columns": [row_dim] + col_keys,
            "rows": list(grouped.values()),
        }

    # Build dynamic interpretation
    if rows:
        sorted_vals = sorted(rows, key=lambda r: r["Value"])
        low_row, high_row = sorted_vals[0], sorted_vals[-1]
        interp = (
            f"Across {len(rows)} grouped warehouse cells for {safe_agg}({measure}), "
            f"values range from {low_row['Value']} {m_meta['unit']} to {high_row['Value']} {m_meta['unit']}."
        )
    else:
        interp = "No warehouse records matched the selected filter criteria."

    return {
        "operation": op,
        "fact_table": "Fact_Crop_Yield (Synthetic Demo)" if use_crop_fact else "Fact_Climate (NASA POWER)",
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
        "interpretation": interp,
    }


def generate_olap_showcase() -> dict:
    """Execute and export all 5 canonical OLAP operations for documentation, notebook, and UI."""
    showcase = {
        "roll_up": {
            "definition": "Aggregates finer monthly observations up to higher-level District x Year summaries.",
            "result": execute_olap_query("roll_up", ["District", "Year"], measure="Rainfall_mm", agg="SUM"),
        },
        "drill_down": {
            "definition": "Navigates from annual/seasonal level down to Quarter x Month granularity for Pune (2023).",
            "result": execute_olap_query("drill_down", ["Year", "Quarter", "Month"], measure="Rainfall_mm", agg="AVG", district="Pune", year_start=2023, year_end=2023),
        },
        "slice": {
            "definition": "Fixes a single dimension value (Season = 'Kharif') across all districts and years.",
            "result": execute_olap_query("slice", ["District"], measure="Drought_Index", agg="AVG", season="Kharif"),
        },
        "dice": {
            "definition": "Selects a sub-cube across multiple dimension conditions (Solapur & Ahilyanagar via Kharif 2018-2023).",
            "result": execute_olap_query("dice", ["District", "Year"], measure="Soil_Moisture_pct", agg="AVG", year_start=2018, year_end=2023, season="Kharif"),
        },
        "pivot": {
            "definition": "Cross-tabulates District (rows) against Season (columns) for average monthly Rainfall_mm.",
            "result": execute_olap_query("pivot", ["District", "Season"], measure="Rainfall_mm", agg="AVG", pivot_col="Season"),
        },
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "olap_showcase.json", "w", encoding="utf-8") as f:
        json.dump(showcase, f, indent=2)
    print("[OK] OLAP 5-operation showcase generated -> outputs/tables/olap_showcase.json")
    return showcase


if __name__ == "__main__":
    generate_olap_showcase()
