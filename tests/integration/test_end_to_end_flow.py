"""End-to-end integration test verifying Data -> Warehouse -> Models -> API consistency."""

import sys
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from backend.app.main import app
from src.warehouse.warehouse_manager import WarehouseManager

client = TestClient(app)


def test_warehouse_matches_api_overview_kpis():
    wm = WarehouseManager()
    db_rows = wm.query("SELECT COUNT(*) AS cnt, ROUND(AVG(Rainfall_mm), 2) AS avg_rain FROM Fact_Climate")[0]
    api_ov = client.get("/api/v1/overview").json()
    assert api_ov["kpis"]["total_climate_records"] == db_rows["cnt"]
    assert api_ov["kpis"]["avg_monthly_rainfall_mm"] == db_rows["avg_rain"]
