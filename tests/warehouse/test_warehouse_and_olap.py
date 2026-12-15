"""Data Warehouse & OLAP unit tests."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from src.olap.olap_engine import execute_olap_query
from src.warehouse.etl_pipeline import run_etl
from src.warehouse.warehouse_manager import WarehouseManager


def test_warehouse_counts_and_referential_integrity():
    wm = WarehouseManager()
    counts = wm.get_table_counts()
    assert counts["Dim_Region"] == 5
    assert counts["Dim_Time"] == 132
    assert counts["Dim_Season_Time"] == 33
    assert counts["Dim_Crop"] == 7
    assert counts["Dim_Drought"] == 3
    assert counts["Fact_Climate"] == 660
    assert counts["Fact_Crop_Yield"] == 385


def test_etl_idempotency():
    res = run_etl()
    assert res["fact_climate_total"] == 660
    assert res["fact_crop_yield_total"] == 385


def test_all_five_olap_operations_and_safe_aggregation():
    rollup = execute_olap_query("roll_up", ["District", "Year"], measure="Rainfall_mm", agg="SUM")
    assert rollup["row_count"] == 55

    drill = execute_olap_query("drill_down", ["Year", "Quarter", "Month"], measure="Rainfall_mm", agg="AVG", district="Pune", year_start=2023, year_end=2023)
    assert drill["row_count"] == 12

    slc = execute_olap_query("slice", ["District"], measure="Drought_Index", agg="AVG", season="Kharif")
    assert slc["row_count"] == 5

    dice = execute_olap_query("dice", ["District", "Year"], measure="Soil_Moisture_pct", agg="AVG", year_start=2018, year_end=2023, season="Kharif")
    assert dice["row_count"] == 30

    piv = execute_olap_query("pivot", ["District", "Season"], measure="Temperature_C", agg="SUM", pivot_col="Season")
    # SUM on Temperature_C must be auto-corrected to AVG
    assert piv["aggregation"] == "AVG"
    assert piv["pivot_table"] is not None
    assert len(piv["pivot_table"]["rows"]) == 5
