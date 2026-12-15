"""ML, Prediction, Explainability, Vulnerability (RAVI), and Simulation routes."""

import json
from fastapi import APIRouter, HTTPException

from backend.app.config.api_config import TABLES_DIR
from backend.app.schemas.requests import (
    DroughtPredictRequest,
    ExplainPredictionRequest,
    SimulationRequest,
    YieldPredictRequest,
)
from backend.app.services.model_service import predict_drought, predict_yield
from src.explainability.xai_engine import explain_drought_prediction, explain_yield_prediction
from src.simulation.scenario_simulator import get_training_bounds, run_scenario_simulation

router = APIRouter(tags=["Predictive Intelligence & XAI"])


@router.get("/models/comparison")
def models_comparison():
    path = TABLES_DIR / "model_evaluation_report.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Model evaluation report unavailable.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.post("/predict/drought")
def predict_drought_endpoint(req: DroughtPredictRequest):
    try:
        return predict_drought(req.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/predict/yield")
def predict_yield_endpoint(req: YieldPredictRequest):
    try:
        return predict_yield(req.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/vulnerability")
def vulnerability():
    path = TABLES_DIR / "vulnerability_ravi.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="RAVI vulnerability output unavailable.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/explainability/global")
def explainability_global():
    path = TABLES_DIR / "xai_global.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Global XAI summary unavailable.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.post("/explainability/prediction")
def explainability_local(req: ExplainPredictionRequest):
    if req.model_type == "drought":
        if not req.drought_input:
            raise HTTPException(status_code=400, detail="drought_input is required when model_type='drought'.")
        return predict_drought(req.drought_input.model_dump())
    if not req.yield_input:
        raise HTTPException(status_code=400, detail="yield_input is required when model_type='yield'.")
    return predict_yield(req.yield_input.model_dump())


@router.get("/simulation/bounds")
def simulation_bounds():
    return get_training_bounds()


@router.post("/simulation")
def simulation(req: SimulationRequest):
    return run_scenario_simulation(
        district=req.district,
        month=req.month,
        crop_name=req.crop_name,
        rainfall_mm=req.rainfall_mm,
        temperature_c=req.temperature_c,
        humidity_pct=req.humidity_pct,
        soil_moisture_pct=req.soil_moisture_pct,
        solar_radiation=req.solar_radiation,
        ndvi_proxy=req.ndvi_proxy,
    )
