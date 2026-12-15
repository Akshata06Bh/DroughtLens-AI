# DroughtLens AI — Automated Test Report

**Test Framework:** Pytest 9.2.0 + FastAPI TestClient (`httpx`) + Vite TypeScript Production Build  
**Execution Date:** 2026-12-16

| Test ID | Module | Description | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **T-01** | Data | `test_climate_grain_and_completeness` (660 NASA POWER rows, zero dups, bounds) | All assertions pass | Passed (`660` rows, `0` dups, `Is_Synthetic=False`) | PASS |
| **T-02** | Data | `test_crop_yield_separate_grain_and_synthetic_tag` (385 seasonal rows, `Is_Synthetic=True`) | All assertions pass | Passed (`385` rows, `0` dups, `Is_Synthetic=True`) | PASS |
| **T-03** | Data | `test_integrated_seasonal_preserves_seasonal_grain` (no monthly duplication) | `385` seasonal rows | Passed (`385` rows) | PASS |
| **T-04** | Warehouse | `test_warehouse_counts_and_referential_integrity` (all dims & facts populated) | Exact table counts match | Passed (`5, 132, 33, 7, 3, 660, 385`) | PASS |
| **T-05** | Warehouse | `test_etl_idempotency` (re-running ETL adds 0 duplicate rows) | `660` & `385` unchanged | Passed | PASS |
| **T-06** | OLAP | `test_all_five_olap_operations_and_safe_aggregation` (Roll-up, Drill-down, Slice, Dice, Pivot + SUM guard) | All 5 ops pass; `SUM(Temp)` -> `AVG` | Passed | PASS |
| **T-07** | Analytics | `test_manual_correlation_matches_scipy` (Pearson $r$ & Spearman $\rho$ manual vs SciPy) | Error `< 1e-5` | Passed | PASS |
| **T-08** | Analytics | `test_hypothesis_tests_assumptions_and_decisions` (Chi-square expected $\ge 5$, df=8, p<0.05) | Valid assumptions & decision | Passed (`p=1.03e-24`) | PASS |
| **T-09** | Analytics | `test_association_algorithms_agree_on_itemset_counts` (Apriori == FP-Growth == ECLAT) | Identical frequent itemset counts | Passed | PASS |
| **T-10** | ML | `test_no_target_leakage_in_classifier_or_regressor` (excludes `Drought_Index`, `Production_tonnes`, etc.) | Zero leaked columns | Passed | PASS |
| **T-11** | ML | `test_cart_manual_matches_sklearn` (manual Weighted Gini split matches `DecisionTreeClassifier`) | Both pick `Soil == Dry` | Passed | PASS |
| **T-12** | ML | `test_persisted_models_predict_valid_outputs` (`drought_classifier.joblib`, `yield_regressor.joblib`) | Valid label & positive yield | Passed | PASS |
| **T-13** | Backend | `test_health_and_overview` (`/api/v1/health`, `/api/v1/overview?district=Solapur&season=Kharif`) | HTTP 200 & filtered KPIs | Passed | PASS |
| **T-14** | Backend | `test_dataset_and_warehouse_endpoints` (`/dataset/*`, `/warehouse/*`) | HTTP 200 & paginated rows | Passed | PASS |
| **T-15** | Backend | `test_olap_and_analytics_endpoints` (`/olap/*`, `/eda`, `/statistics/*`, `/correlation/*`, `/regression/*`, `/association/*`, `/classification/*`, `/learning/units`, `/reports`) | HTTP 200 on all endpoints | Passed | PASS |
| **T-16** | Backend | `test_ml_prediction_simulation_and_validation_errors` (`/predict/*`, `/simulation`, `/vulnerability`, `/explainability/*`, 422 invalid input) | HTTP 200 valid, 422 invalid | Passed | PASS |
| **T-17** | Integration | `test_warehouse_matches_api_overview_kpis` (SQLite `Fact_Climate` == API `/overview`) | Exact count & mean match | Passed | PASS |
| **T-18** | Frontend | `tsc -b && vite build` (TypeScript strict check + Vite production bundle) | Zero TS/Vite errors | `dist/index.html` + JS/CSS built in 55.80s | PASS |
