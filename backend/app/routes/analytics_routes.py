"""Analytics routes: EDA, Hypothesis Testing, Correlation, Regression, Association, Classification."""

import json
from fastapi import APIRouter, HTTPException

from backend.app.config.api_config import TABLES_DIR
from backend.app.schemas.requests import AssociationRuleRequest, StatisticalTestRequest
from backend.app.services.analytics_service import (
    get_consolidated_reports,
    get_unit_wise_learning_content,
    run_interactive_stat_test,
)
from src.association.mining_engine import mine_with_thresholds

router = APIRouter(tags=["Data Science Analytics"])


def _read_table_json(filename: str) -> dict:
    path = TABLES_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=503, detail=f"Analytical table {filename} missing. Run pipeline first.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/analytics/eda")
def get_eda():
    return _read_table_json("eda_summary.json")


@router.get("/statistics/suite")
def get_statistics_suite():
    return _read_table_json("hypothesis_tests.json")


@router.post("/statistics/test")
def run_stat_test(req: StatisticalTestRequest):
    return run_interactive_stat_test(req.model_dump())


@router.get("/correlation/pearson")
def get_pearson():
    data = _read_table_json("correlation_results.json")
    return {
        "features": data["features"],
        "matrix": data["pearson_matrix"],
        "pvalues": data["pearson_pvalues"],
        "vif_full": data["vif_full_features"],
        "vif_reduced": data["vif_reduced_noncollinear"],
        "educational_example": data["educational_examples"]["pearson_manual_demo"],
        "disclaimer": data["disclaimer"],
    }


@router.get("/correlation/spearman")
def get_spearman():
    data = _read_table_json("correlation_results.json")
    return {
        "features": data["features"],
        "matrix": data["spearman_matrix"],
        "pvalues": data["spearman_pvalues"],
        "comparison_table": data["comparison_table"],
        "educational_example": data["educational_examples"]["spearman_manual_demo"],
        "tied_ranks_demo": data["educational_examples"]["spearman_tied_ranks_demo"],
        "disclaimer": data["disclaimer"],
    }


@router.get("/correlation/full")
def get_full_correlation():
    return _read_table_json("correlation_results.json")


@router.get("/regression/results")
def get_regression():
    return _read_table_json("regression_results.json")


@router.get("/association/itemsets")
def get_association_itemsets():
    return _read_table_json("association_results.json")


@router.post("/association/rules")
def mine_association_rules(req: AssociationRuleRequest):
    return mine_with_thresholds(req.min_support, req.min_confidence, req.min_lift)


@router.get("/classification/results")
def get_classification():
    return _read_table_json("classification_results.json")


@router.get("/learning/units")
def get_learning_units():
    return get_unit_wise_learning_content()


@router.get("/reports")
def get_reports():
    return get_consolidated_reports()
