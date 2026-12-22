
"""Data, Warehouse, and OLAP routes."""

import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.app.config.api_config import METADATA_DIR, REPORTS_DIR
from backend.app.schemas.requests import OLAPQueryRequest
from backend.app.services.analytics_service import (
    get_dataset_records,
    get_overview_data,
)
from backend.app.services.daily_service import (
    get_daily_dataset_records,
    get_daily_dataset_summary,
    get_daily_quality_report,
    get_daily_eda_report,
)
from src.olap.olap_engine import execute_olap_query, generate_olap_showcase
from src.warehouse.warehouse_manager import WarehouseManager

router = APIRouter(tags=["Data, Warehouse & OLAP"])


# --------------------------------------------------
# EXISTING OVERVIEW AND DATASET ROUTES
# --------------------------------------------------

@router.get("/overview")
def overview(
    district: Optional[str] = Query(default=None),
    year_start: Optional[int] = Query(default=None, ge=2015, le=2025),
    year_end: Optional[int] = Query(default=None, ge=2015, le=2025),
    season: Optional[str] = Query(default=None),
    crop: Optional[str] = Query(default=None),
):
    return get_overview_data(
        district=district,
        year_start=year_start,
        year_end=year_end,
        season=season,
        crop=crop,
    )


@router.get("/dataset/summary")
def dataset_summary():
    dict_path = METADATA_DIR / "data_dictionary.json"
    cov_path = METADATA_DIR / "data_coverage.json"
    thresh_path = METADATA_DIR / "thresholds.json"

    if not dict_path.exists():
        raise HTTPException(
            status_code=503,
            detail="Dataset metadata not generated yet.",
        )

    return {
        "data_dictionary": json.loads(
            dict_path.read_text(encoding="utf-8")
        ),
        "coverage": json.loads(
            cov_path.read_text(encoding="utf-8")
        ) if cov_path.exists() else {},
        "drought_thresholds": json.loads(
            thresh_path.read_text(encoding="utf-8")
        ) if thresh_path.exists() else {},
    }


@router.get("/dataset/quality")
def dataset_quality():
    q_path = REPORTS_DIR / "data_quality_report.json"

    if not q_path.exists():
        raise HTTPException(
            status_code=503,
            detail="Data quality report unavailable.",
        )

    return json.loads(q_path.read_text(encoding="utf-8"))


@router.get("/dataset/records")
def dataset_records(
    dataset: str = Query(
        default="climate",
        pattern="^(climate|crop_yield)$",
    ),
    district: Optional[str] = Query(default=None),
    season: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort_by: Optional[str] = Query(default=None),
    sort_dir: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return get_dataset_records(
        dataset,
        district,
        season,
        year,
        search,
        sort_by,
        sort_dir,
        page,
        page_size,
    )


# --------------------------------------------------
# NEW DAILY CLIMATE DATA ROUTES
# --------------------------------------------------

@router.get("/daily/summary")
def daily_dataset_summary():
    try:
        return get_daily_dataset_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/daily/records")
def daily_dataset_records(
    district: Optional[str] = Query(default=None),
    season: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None, ge=2015, le=2025),
    search: Optional[str] = Query(default=None),
    sort_by: Optional[str] = Query(default=None),
    sort_dir: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    try:
        return get_daily_dataset_records(
            district=district,
            season=season,
            year=year,
            search=search,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            page_size=page_size,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/daily/quality")
def daily_dataset_quality():
    try:
        return get_daily_quality_report()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/daily/eda")
def daily_eda():
    try:
        return get_daily_eda_report()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


# --------------------------------------------------
# EXISTING WAREHOUSE ROUTES
# --------------------------------------------------

@router.get("/warehouse/schema")
def warehouse_schema():
    wm = WarehouseManager()
    return wm.get_schema_summary()


@router.get("/warehouse/metadata")
def warehouse_metadata():
    wm = WarehouseManager()
    return {
        "metadata": wm.query(
            "SELECT * FROM Warehouse_Metadata ORDER BY Meta_ID"
        )
    }


@router.get("/warehouse/etl-status")
def warehouse_etl_status():
    etl_path = METADATA_DIR / "etl_log.json"
    wm = WarehouseManager()

    logs = wm.query(
        "SELECT * FROM ETL_Log ORDER BY Log_ID DESC LIMIT 20"
    )
    rejected = wm.query(
        "SELECT * FROM ETL_Rejected_Rows ORDER BY Reject_ID DESC LIMIT 20"
    )

    summary = (
        json.loads(etl_path.read_text(encoding="utf-8"))
        if etl_path.exists()
        else {}
    )

    return {
        "summary": summary,
        "etl_logs": logs,
        "rejected_rows": rejected,
    }


# --------------------------------------------------
# EXISTING OLAP ROUTES
# --------------------------------------------------

@router.post("/olap/query")
def olap_query(req: OLAPQueryRequest):
    try:
        return execute_olap_query(
            operation=req.operation,
            dimensions=req.dimensions,
            measure=req.measure,
            agg=req.agg,
            district=req.district,
            year_start=req.year_start,
            year_end=req.year_end,
            season=req.season,
            crop=req.crop,
            pivot_col=req.pivot_col,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/olap/showcase")
def olap_showcase():
    return generate_olap_showcase()