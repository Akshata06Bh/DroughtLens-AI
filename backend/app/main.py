
"""
DroughtLens AI - FastAPI Application Entry Point.
Exposes versioned /api/v1 endpoints, CORS middleware,
static figures, health check and Swagger documentation.
"""

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


# Project root directory
ROOT_DIR = Path(__file__).resolve().parent.parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


# Project imports
from backend.app.config.api_config import (
    ALLOWED_ORIGINS,
    API_PREFIX,
    FIGURES_DIR,
    MODELS_DIR,
    WAREHOUSE_DB,
)

from backend.app.routes import (
    analytics_routes,
    data_routes,
    ml_routes,
)

from backend.app.utils.exceptions import generic_exception_handler
from src.warehouse.warehouse_manager import WarehouseManager


# Initialize FastAPI application
app = FastAPI(
    title="DroughtLens AI API",
    description=(
        "Climate Risk Prediction and Agricultural "
        "Vulnerability Intelligence Platform "
        "(Academic Decision-Support System)"
    ),
    version="1.0.0",
)


# Allowed frontend domains
origins = list(dict.fromkeys([
    *ALLOWED_ORIGINS,
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "https://drought-lens-ai-one.vercel.app",
    "https://drought-lens-ai-psi.vercel.app",
]))


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
app.add_exception_handler(
    Exception,
    generic_exception_handler,
)


# Serve static figures
if FIGURES_DIR.exists():
    app.mount(
        "/static/figures",
        StaticFiles(directory=str(FIGURES_DIR)),
        name="figures",
    )


# Root endpoint
@app.get("/", tags=["System"])
def root():
    return {
        "project": "DroughtLens AI",
        "status": "running",
        "version": "1.0.0",
        "message": "DroughtLens AI backend is running successfully",
        "documentation": "/docs",
        "health_check": f"{API_PREFIX}/health",
    }


# Health check endpoint
@app.get(f"{API_PREFIX}/health", tags=["System"])
def health_check():

    db_ok = WAREHOUSE_DB.exists()

    clf_ok = (
        MODELS_DIR / "drought_classifier.joblib"
    ).exists()

    reg_ok = (
        MODELS_DIR / "yield_regressor.joblib"
    ).exists()

    counts = (
        WarehouseManager().get_table_counts()
        if db_ok
        else {}
    )

    return {
        "status": (
            "healthy"
            if (db_ok and clf_ok and reg_ok)
            else "degraded"
        ),
        "warehouse_connected": db_ok,
        "models_loaded": {
            "drought_classifier": clf_ok,
            "yield_regressor": reg_ok,
        },
        "fact_climate_rows": counts.get(
            "Fact_Climate", 0
        ),
        "fact_crop_yield_rows": counts.get(
            "Fact_Crop_Yield", 0
        ),
    }


# Register Data APIs
app.include_router(
    data_routes.router,
    prefix=API_PREFIX,
)


# Register Analytics APIs
app.include_router(
    analytics_routes.router,
    prefix=API_PREFIX,
)


# Register Machine Learning APIs
app.include_router(
    ml_routes.router,
    prefix=API_PREFIX,
)
