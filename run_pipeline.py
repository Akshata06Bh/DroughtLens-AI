"""
DroughtLens AI - Master Reproducible End-to-End Pipeline Runner.
Executes Stages 1 through 15 sequentially:
  1. Environment Verification
  2. Data Collection (NASA POWER cached/live + Synthetic Agronomic Demo)
  3. Data Cleaning & Preprocessing
  4. Data Warehouse Initialization & Idempotent ETL
  5. OLAP 5-Operation Verification
  6. Exploratory Data Analysis (EDA)
  7. Statistical Hypothesis Testing
  8. Correlation & VIF Analysis
  9. Regression Analysis & Yield Model Training
 10. Association Rule Mining (Apriori, FP-Growth, ECLAT)
 11. Classification & Validation (CART + Benchmarks)
 12. Model Evaluation & Leakage Audit
 13. Explainable AI (Global Permutation & Rules)
 14. Regional Agricultural Vulnerability Index (RAVI)
"""

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import NASA_POWER_RAW_JSON
from scripts.verify_env import verify_environment
from src.association.mining_engine import run_association_pipeline
from src.classification.classification_engine import run_classification_pipeline
from src.correlation.correlation_engine import run_correlation_analysis
from src.data_collection.collect_data import run_data_collection
from src.eda.eda_engine import run_eda
from src.evaluation.model_evaluation import generate_model_evaluation_report
from src.explainability.xai_engine import compute_global_xai
from src.olap.olap_engine import generate_olap_showcase
from src.preprocessing.preprocess import run_preprocessing
from src.regression.regression_engine import run_regression_suite
from src.statistics.hypothesis_tests import run_all_hypothesis_tests
from src.vulnerability.ravi_engine import compute_ravi
from src.warehouse.etl_pipeline import run_etl


def run_full_pipeline(fetch_live_nasa: bool = False) -> None:
    print("=" * 72)
    print("DROUGHTLENS AI — REPRODUCIBLE DATA SCIENCE PIPELINE")
    print("=" * 72)

    env = verify_environment()
    if env["missing_packages"]:
        raise RuntimeError(f"Missing required packages: {env['missing_packages']}")
    print(f"[1/14] Environment OK (Python {env['python_version']})")

    print("[2/14] Data Collection...")
    run_data_collection(use_cached_json=(not fetch_live_nasa and NASA_POWER_RAW_JSON.exists()))

    print("[3/14] Preprocessing & Quality Audit...")
    run_preprocessing()

    print("[4/14] Warehouse Schema & Idempotent ETL...")
    run_etl()

    print("[5/14] OLAP 5-Operation Verification...")
    generate_olap_showcase()

    print("[6/14] Exploratory Data Analysis...")
    run_eda()

    print("[7/14] Statistical Hypothesis Testing...")
    run_all_hypothesis_tests()

    print("[8/14] Correlation & VIF Analysis...")
    run_correlation_analysis()

    print("[9/14] Regression Modelling...")
    run_regression_suite()

    print("[10/14] Association Rule Mining...")
    run_association_pipeline()

    print("[11/14] Drought Classification & Validation...")
    run_classification_pipeline()

    print("[12/14] Model Evaluation & Governance...")
    generate_model_evaluation_report()

    print("[13/14] Global Explainable AI...")
    compute_global_xai()

    print("[14/14] Regional Agricultural Vulnerability Index (RAVI)...")
    compute_ravi()

    print("\n" + "=" * 72)
    print("[SUCCESS] All 14 DroughtLens AI pipeline stages completed cleanly.")
    print("=" * 72)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run DroughtLens AI Data Science pipeline.")
    parser.add_argument("--live-fetch", action="store_true", help="Re-fetch live data from NASA POWER API instead of using cached raw JSON.")
    args = parser.parse_args()
    run_full_pipeline(fetch_live_nasa=args.live_fetch)
