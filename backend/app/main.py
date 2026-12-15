"""
DroughtLens AI - FastAPI Application Entry Point.
Exposes versioned /api/v1 endpoints, CORS middleware, static figures serving,
health check, and interactive Swagger docs (/docs).
"""

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.config.api_config import ALLOWED_ORIGINS, API_PREFIX, FIGURES_DIR, MODELS_DIR, WAREHOUSE_DB
from backend.app.routes import analytics_routes, data_routes, ml_routes
from backend.app.utils.exceptions import generic_exception_handler
from src.warehouse.warehouse_manager import WarehouseManager

app = FastAPI(
    title="DroughtLens AI API",
    description="Climate Risk Prediction and Agricultural Vulnerability Intelligence Platform (Academic Decision-Support System)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(Exception, generic_exception_handler)

if FIGURES_DIR.exists():
    app.mount("/static/figures", StaticFiles(directory=str(FIGURES_DIR)), name="figures")


@app.get(f"{API_PREFIX}/health", tags=["System"])
def health_check():
    db_ok = WAREHOUSE_DB.exists()
    clf_ok = (MODELS_DIR / "drought_classifier.joblib").exists()
    reg_ok = (MODELS_DIR / "yield_regressor.joblib").exists()
    counts = WarehouseManager().get_table_counts() if db_ok else {}
    return {
        "status": "healthy" if (db_ok and clf_ok and reg_ok) else "degraded",
        "warehouse_connected": db_ok,
        "models_loaded": {"drought_classifier": clf_ok, "yield_regressor": reg_ok},
        "fact_climate_rows": counts.get("Fact_Climate", 0),
        "fact_crop_yield_rows": counts.get("Fact_Crop_Yield", 0),
    }


app.include_router(data_routes.router, prefix=API_PREFIX)
app.include_router(analytics_routes.router, prefix=API_PREFIX)
app.include_router(ml_routes.router, prefix=API_PREFIX)
