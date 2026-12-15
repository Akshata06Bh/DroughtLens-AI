"""FastAPI TestClient tests covering all v1 endpoints and input validation."""

import sys
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from backend.app.main import app

client = TestClient(app)


def test_health_and_overview():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"

    ov = client.get("/api/v1/overview?district=Solapur&season=Kharif")
    assert ov.status_code == 200
    data = ov.json()
    assert data["kpis"]["districts_covered"] == 1
    assert data["kpis"]["most_vulnerable_district"] == "Solapur"


def test_dataset_and_warehouse_endpoints():
    assert client.get("/api/v1/dataset/summary").status_code == 200
    assert client.get("/api/v1/dataset/quality").status_code == 200
    rec = client.get("/api/v1/dataset/records?dataset=climate&page=1&page_size=10")
    assert rec.status_code == 200
    assert len(rec.json()["records"]) == 10

    assert client.get("/api/v1/warehouse/schema").status_code == 200
    assert client.get("/api/v1/warehouse/metadata").status_code == 200
    assert client.get("/api/v1/warehouse/etl-status").status_code == 200


def test_olap_and_analytics_endpoints():
    olap = client.post("/api/v1/olap/query", json={
        "operation": "pivot",
        "dimensions": ["District", "Season"],
        "measure": "Rainfall_mm",
        "agg": "AVG",
        "pivot_col": "Season",
    })
    assert olap.status_code == 200
    assert olap.json()["pivot_table"] is not None

    assert client.get("/api/v1/analytics/eda").status_code == 200
    assert client.get("/api/v1/statistics/suite").status_code == 200
    st = client.post("/api/v1/statistics/test", json={"test_type": "two_sample_t", "metric": "Rainfall_mm", "district_a": "Pune", "district_b": "Solapur"})
    assert st.status_code == 200

    assert client.get("/api/v1/correlation/pearson").status_code == 200
    assert client.get("/api/v1/correlation/spearman").status_code == 200
    assert client.get("/api/v1/regression/results").status_code == 200
    assert client.get("/api/v1/association/itemsets").status_code == 200
    assoc = client.post("/api/v1/association/rules", json={"min_support": 0.15, "min_confidence": 0.6, "min_lift": 1.1})
    assert assoc.status_code == 200
    assert client.get("/api/v1/classification/results").status_code == 200
    assert client.get("/api/v1/learning/units").status_code == 200
    assert client.get("/api/v1/reports").status_code == 200


def test_ml_prediction_simulation_and_validation_errors():
    assert client.get("/api/v1/models/comparison").status_code == 200
    assert client.get("/api/v1/vulnerability").status_code == 200
    assert client.get("/api/v1/explainability/global").status_code == 200

    dp = client.post("/api/v1/predict/drought", json={
        "district": "Solapur", "month": 4, "rainfall_mm": 8.0,
        "temperature_c": 33.0, "humidity_pct": 35.0, "soil_moisture_pct": 48.0, "solar_radiation_mj_m2_day": 23.0,
    })
    assert dp.status_code == 200
    assert dp.json()["predicted_severity"] in {"Low", "Moderate", "High"}

    yp = client.post("/api/v1/predict/yield", json={
        "district": "Pune", "season": "Kharif", "crop_name": "Soybean",
        "seasonal_rainfall_mm": 640.0, "mean_temperature_c": 25.5,
        "mean_humidity_pct": 75.0, "mean_soil_moisture_pct": 72.0,
        "mean_solar_rad_mj": 16.0, "synthetic_ndvi_proxy": 0.60,
    })
    assert yp.status_code == 200
    assert yp.json()["predicted_yield_ton_ha"] > 0

    sim = client.post("/api/v1/simulation", json={
        "district": "Solapur", "month": 7, "crop_name": "Bajra",
        "rainfall_mm": 40.0, "temperature_c": 31.0, "humidity_pct": 50.0, "soil_moisture_pct": 48.0,
    })
    assert sim.status_code == 200
    assert "deltas" in sim.json()

    # Invalid district -> 422 validation error
    bad = client.post("/api/v1/predict/drought", json={"district": "InvalidCity", "month": 7})
    assert bad.status_code == 422
