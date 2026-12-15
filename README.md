# DroughtLens AI

### End-to-End Climate Risk Prediction, Agricultural Vulnerability & Data Science Intelligence Platform

**Geographical Scope:** Maharashtra, India (Pune, Solapur, Ahilyanagar, Nashik, Satara)  
**Study Period:** 2015–2025  
**Disclaimer:** *DroughtLens AI is an academic analytical and decision-support platform demonstrating all six units of the Data Science curriculum. It is NOT an officially validated government or IMD drought forecasting system.*

---

## Key Capabilities

1. **Multi-Granularity Data Engineering:**
   - **Real Monthly Climate Data (`660` records):** Collected from the **NASA POWER Agroclimatology (`AG`) Monthly API** (`PRECTOTCORR`, `T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M`, `GWETROOT`, `ALLSKY_SFC_SW_DWN`) for 5 districts × 11 years × 12 months.
   - **Separately Labelled Synthetic Agronomic Yield Layer (`385` seasonal records):** `District × Year × Season × Crop_Name` (`Is_Synthetic = True`), linked to seasonal climate summaries without duplicating seasonal yield onto monthly rows.
2. **Unit 1 & 2 — SQLite Data Warehouse & OLAP:**
   - Three-tier architecture (`database/warehouse.db`), Star Schema, Snowflake Schema demonstration, Fact Constellation (`Fact_Climate` + `Fact_Crop_Yield` sharing `Dim_Region` & `Dim_Season_Time`), Educational Data Mart views, and idempotent ETL (`ETL_Log`).
   - All 5 OLAP operations (**Roll-up, Drill-down, Slice, Dice, Pivot**) with aggregation guards blocking invalid `SUM()` on rates/temperatures.
3. **Unit 3 — Inferential Hypothesis Testing:**
   - Z-test, One-sample/Welch/Paired T-tests, Chi-square Independence & Goodness-of-Fit, Variance F-test, One-Way ANOVA with Shapiro-Wilk/Levene assumption checks, Kruskal-Wallis fallback, and Holm-Bonferroni correction.
4. **Unit 4 — Correlation & Regression:**
   - Pearson $r$, Spearman $\rho$ (tie-corrected), VIF multicollinearity diagnostics, Simple Linear, Multiple Linear, Polynomial (Degree 1/2/3), Logistic Regression (binary drought demo), and Tree/Ensemble benchmarks.
5. **Unit 5 — Association Rule Mining:**
   - Apriori, FP-Growth, and vertical TID-set ECLAT benchmarked identically on 660 discretized climate transactions, plus isolated educational demonstrations of DIC, Sampling, Partitioning, Hash-based bucketing, and Multilevel rules.
6. **Unit 6 — Classification & Scientific ML Validation:**
   - Manual educational ID3 (Entropy/IG), C4.5 (Gain Ratio), and CART (Weighted Gini) verified in Python alongside a 6-model chronological benchmark (`2015–2022` Train, `2023` Val, `2024–2025` Unseen Test) + District `GroupKFold`, strictly excluding `Drought_Index` to guarantee zero target leakage.
7. **Explainable AI, RAVI & Scenario Simulator:**
   - Global permutation importance, CART rules, local perturbation attributions, 6-indicator Regional Agricultural Vulnerability Index (**RAVI**) with weight sensitivity analysis, and What-If Climate Scenario Simulator with out-of-distribution warnings.
8. **Full-Stack Delivery:** FastAPI REST backend (`/api/v1/*`) + React/TypeScript/Tailwind/Recharts interactive dashboard + executable Jupyter Notebook (`notebooks/DroughtLens_AI_Complete.ipynb`).

---

## Windows Installation & Execution Commands

### 1. Python Environment & Pipeline
```powershell
cd DroughtLens_AI
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\verify_env.py
python run_pipeline.py
```

### 2. Run Complete Test Suite
```powershell
pytest tests -v
```

### 3. Start Backend API (FastAPI)
```powershell
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger Docs: `http://localhost:8000/docs`

### 4. Start Frontend Dashboard (React + Vite)
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Dashboard URL: `http://localhost:5173` (or run `start.bat` to launch both).
