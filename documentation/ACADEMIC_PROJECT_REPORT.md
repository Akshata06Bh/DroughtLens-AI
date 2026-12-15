# DroughtLens AI: Climate Risk Prediction and Agricultural Vulnerability Intelligence Using Data Science

**Academic Project Report**  
**Domain:** Agriculture, Climate Analytics, Data Science, and Machine Learning  
**Geographical Scope:** Maharashtra, India (Pune, Solapur, Ahilyanagar, Nashik, Satara)  
**Historical Study Period:** 2015–2025  
**Disclaimer:** *DroughtLens AI is an academic analytical and decision-support platform and is NOT an officially validated government or India Meteorological Department (IMD) drought forecasting system.*

---

## Abstract

Agricultural productivity across Maharashtra's semi-arid Scarcity Zone (Solapur, Ahilyanagar) and Western transition districts (Pune, Nashik, Satara) is highly sensitive to monsoon variability, thermal stress, and root-zone soil moisture deficits. Traditional agricultural reporting frequently suffers from fragmented spreadsheets, incompatible data grains, unverified statistical claims, and target leakage in predictive models. **DroughtLens AI** solves these gaps through an end-to-end, reproducible Data Science platform covering all six curriculum units: (1) Three-tier SQLite Data Warehousing and idempotent ETL, (2) Star, Snowflake, and Fact Constellation dimensional modelling with five interactive OLAP operations, (3) Inferential Hypothesis Testing with assumption checks and Holm-Bonferroni correction, (4) Pearson/Spearman Correlation, VIF diagnostics, and Linear/Polynomial/Logistic/Ensemble Regression, (5) Apriori, FP-Growth, and ECLAT Association Rule Mining, and (6) Leakage-free Drought Severity Classification (`Gradient Boosting`, `77.5%` unseen 2024–2025 accuracy, `82.14%` High-drought recall) alongside Explainable AI, a Regional Agricultural Vulnerability Index (**RAVI**), a What-If Scenario Simulator, a FastAPI backend, and a React TypeScript dashboard.

---

## 1. Introduction & Problem Statement

Maharashtra experiences stark spatial precipitation gradients between the Western Ghats windward margins (Satara, Pune, Nashik) and the leeward rain-shadow Scarcity Zone (Solapur, Ahilyanagar). Without integrated analytical infrastructure, seasonal planning relies on ad-hoc averages that overlook statistical variance, multi-factor co-occurrence patterns, and out-of-sample temporal generalization.

**Proposed Solution vs Existing Ad-Hoc Systems:**
- **Existing Fragmented Approach:** Flat CSVs, duplicated annual yields across monthly weather rows, unvalidated statistical claims, and leaked target indices (`Drought_Index` inside classifier features).
- **DroughtLens AI Proposed System:** Strict grain separation (`Fact_Climate` monthly vs `Fact_Crop_Yield` seasonal), idempotent SQLite ETL, chronological train/val/test evaluation (`2015–2022` / `2023` / `2024–2025`), zero target leakage, explainable local & global attributions, and an interactive full-stack decision-support UI.

## 2. Objectives & Scope

1. Collect real historical monthly meteorological and soil wetness observations (NASA POWER AG, 2015–2025, `n = 660`) and maintain a separately labelled synthetic agronomic seasonal yield demonstration dataset (`n = 385`).
2. Audit data quality (missingness, duplicates, bounds, IQR & Z-score outliers) while retaining valid meteorological extremes.
3. Build a 3-tier SQLite Data Warehouse implementing Star, Snowflake, Fact Constellation, Data Mart views, and all five OLAP operations.
4. Execute inferential tests, correlation/VIF checks, regression benchmarks, association rule mining, and leakage-free classification.
5. Deliver Explainable AI, RAVI vulnerability ranking, What-If scenario simulation, FastAPI `/api/v1/*` APIs, React dashboard, automated tests, and an executable Jupyter Notebook.

## 3. System Architecture & Technology Stack

- **Data Science & ML:** Python 3.12, Pandas 3.1, NumPy 2.5, SciPy 1.18, Statsmodels 0.15, Scikit-learn 1.10, MLxtend 0.25, Joblib 1.6.
- **Database & Warehouse:** SQLite (`database/warehouse.db`), parameterized SQL, Star/Snowflake/Constellation DDL (`database/schemas/warehouse_schema.sql`).
- **Backend:** FastAPI 0.168, Pydantic 2.14, Uvicorn 0.57.
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons.
- **Testing:** Pytest 9.2 + FastAPI TestClient.

## 4. Dataset Provenance & Preprocessing

- **Real Climate Data (`climate_monthly_raw.csv`):** 660 observations across 5 districts × 11 years × 12 months from NASA POWER MERRA-2/GEOS-5 (`PRECTOTCORR` converted by exact days-in-month to `Rainfall_mm`, `T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M`, `GWETROOT` scaled to `Soil_Moisture_pct`, `ALLSKY_SFC_SW_DWN`). Zero missing values and zero grain duplicates.
- **Synthetic Agronomic Demo (`crop_yield_seasonal_raw.csv`):** 385 records (`District × Year × Season × Crop_Name`) tagged `Is_Synthetic = True`.
- **Drought Index & Tertiles:** Analytical `Drought_Index` (0–5) and `Low / Moderate / High` tertile thresholds are computed strictly from `2015–2022` training-period regional monthly climatology.

## 5. Unit-Wise Implementation Summary

| Unit | Syllabus Concept | Implementation Type | Source Module | Formula / Principle | Key Verified Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Unit 1** | DW Architecture, 4 Characteristics, Metadata, Idempotent ETL, Data Marts | Core Practical + Educational Demo | `src/warehouse/etl_pipeline.py`, `database/schemas/warehouse_schema.sql` | Extract-Validate-Transform-Load-Verify | `660` Fact_Climate, `385` Fact_Crop_Yield, `0` dups on re-run |
| **Unit 2** | Star, Snowflake, Fact Constellation, Granularity, 5 OLAP Operations | Core Practical + Educational Demo | `src/warehouse/warehouse_manager.py`, `src/olap/olap_engine.py` | Conformed `Dim_Region` & `Dim_Season_Time`; SQL `GROUP BY` | Roll-up (`55`), Drill-down (`12`), Slice (`5`), Dice (`30`), Pivot (`5×3`) |
| **Unit 3** | Z-Test, T-Tests (1-sample, Welch, Paired), Chi-Square, F-Test, ANOVA | Core Practical + Educational Demo | `src/statistics/hypothesis_tests.py` | $Z, t, \chi^2, F$ + Holm-Bonferroni & Kruskal-Wallis | Chi-Square $\chi^2=132.12$ ($p=1.03\times 10^{-24}$); ANOVA $F=35.33$ ($p=9.70\times 10^{-27}$) |
| **Unit 4** | Pearson $r$, Spearman $\rho$, VIF, SLR, MLR, Polynomial, Logistic | Core Practical + Manual Demo | `src/correlation/correlation_engine.py`, `src/regression/regression_engine.py` | $r$, $\rho$, OLS, Poly Ridge, Sigmoid | Selected Yield Model: `Polynomial (Deg-2 Ridge)`, Test RMSE=`0.1661`, $R^2$=`0.9399` |
| **Unit 5** | Apriori ($C_k \to L_k$), FP-Growth, ECLAT, DIC, Sampling, Partitioning, Hash, Multilevel | Core Practical + Educational Demo | `src/association/mining_engine.py`, `src/association/educational_demos.py` | Support, Confidence, Lift | Identical itemsets across 3 algorithms; `60` non-trivial rules extracted |
| **Unit 6** | ID3, C4.5, CART, Entropy, IG, Gain Ratio, Gini, Confusion Matrix, F1 | Core Practical + Manual Demo | `src/classification/classification_engine.py` | $H(S)$, Gain Ratio, Weighted Gini | Selected: `Gradient Boosting`, Test Acc=`77.5%`, High Recall=`82.14%` |

## 6. Explainable AI, RAVI Vulnerability & Simulation

- **Explainable AI:** Global permutation importance on `2024–2025` unseen test data highlights `Soil_Moisture_pct`, `Rainfall_mm`, `Humidity_pct`, and `Month` as primary drought predictors; local sensitivity perturbations explain individual predictions.
- **RAVI Ranking:** `1. Solapur (0.8247, High)`, `2. Ahilyanagar (0.7852, High)`, followed by Satara, Nashik, and Pune. Sensitivity checks across 4 weighting schemes confirm Solapur and Ahilyanagar consistently remain the top two vulnerable districts.
- **Scenario Simulator:** Evaluates hypothetical climate shifts around historical District-Season baselines with automatic out-of-distribution range warnings.

## 7. Limitations, Future Scope & References

- **Limitations:** Crop yield and NDVI proxy are synthetic academic demonstration layers; drought labels are dataset-relative tertiles rather than official IMD declarations; monthly NASA POWER points represent district-headquarters grid cells.
- **Future Scope:** Integrate official DES Maharashtra harvest records, MODIS MOD13Q1 NDVI time series, and multi-month lag forecasting.
- **References:** NASA POWER Project (2025); Han, Kamber & Pei (2011) *Data Mining: Concepts and Techniques*; Pedregosa et al. (2011) *Scikit-learn*.
