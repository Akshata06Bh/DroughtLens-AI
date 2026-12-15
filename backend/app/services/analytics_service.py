"""
Analytics & Warehouse Query Service for DroughtLens AI FastAPI Backend.
Serves filtered KPIs, warehouse inspection, dataset explorer pagination,
precomputed analytical JSONs, interactive statistical tests, and Unit-wise learning content.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    CROP_YIELD_PROCESSED_FILE,
    METADATA_DIR,
    REPORTS_DIR,
    TABLES_DIR,
)
from src.warehouse.warehouse_manager import WarehouseManager


def _load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Analytical artifact missing: {path.name}. Run run_pipeline.py first.")
    return json.loads(path.read_text(encoding="utf-8"))


def get_overview_data(
    district: Optional[str] = None,
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
    season: Optional[str] = None,
    crop: Optional[str] = None,
) -> dict:
    """Compute filtered descriptive KPIs and charts directly from SQLite warehouse + fixed model metrics."""
    wm = WarehouseManager()

    c_where: List[str] = []
    c_params: List[Any] = []
    if district and district != "All":
        c_where.append("r.District_Name = ?")
        c_params.append(district)
    if year_start is not None:
        c_where.append("t.Year >= ?")
        c_params.append(int(year_start))
    if year_end is not None:
        c_where.append("t.Year <= ?")
        c_params.append(int(year_end))
    if season and season != "All":
        c_where.append("t.Season = ?")
        c_params.append(season)
    c_wsql = f" WHERE {' AND '.join(c_where)}" if c_where else ""

    y_where: List[str] = []
    y_params: List[Any] = []
    if district and district != "All":
        y_where.append("r.District_Name = ?")
        y_params.append(district)
    if year_start is not None:
        y_where.append("st.Year >= ?")
        y_params.append(int(year_start))
    if year_end is not None:
        y_where.append("st.Year <= ?")
        y_params.append(int(year_end))
    if season and season != "All":
        y_where.append("st.Season = ?")
        y_params.append(season)
    if crop and crop != "All":
        y_where.append("c.Crop_Name = ?")
        y_params.append(crop)
    y_wsql = f" WHERE {' AND '.join(y_where)}" if y_where else ""

    kpi_climate = wm.query(
        f"""
        SELECT COUNT(*) AS total_climate_records,
               COUNT(DISTINCT r.District_Name) AS districts_covered,
               ROUND(AVG(f.Rainfall_mm), 2) AS avg_monthly_rainfall_mm,
               ROUND(AVG(f.Temperature_C), 2) AS avg_temperature_c,
               ROUND(AVG(f.Soil_Moisture_pct), 2) AS avg_soil_moisture_pct,
               ROUND(AVG(f.Drought_Index), 3) AS avg_drought_index,
               ROUND(AVG(CASE WHEN d.Severity_Label = 'High' THEN 100.0 ELSE 0.0 END), 2) AS high_drought_pct
        FROM Fact_Climate f
        JOIN Dim_Region r ON f.Region_ID = r.Region_ID
        JOIN Dim_Time t ON f.Time_ID = t.Time_ID
        JOIN Dim_Drought d ON f.Drought_ID = d.Drought_ID
        {c_wsql}
        """,
        tuple(c_params),
    )[0]

    kpi_yield = wm.query(
        f"""
        SELECT COUNT(*) AS total_yield_records,
               ROUND(AVG(fy.Crop_Yield_ton_ha), 3) AS avg_crop_yield_ton_ha
        FROM Fact_Crop_Yield fy
        JOIN Dim_Region r ON fy.Region_ID = r.Region_ID
        JOIN Dim_Season_Time st ON fy.Season_Time_ID = st.Season_Time_ID
        JOIN Dim_Crop c ON fy.Crop_ID = c.Crop_ID
        {y_wsql}
        """,
        tuple(y_params),
    )[0]

    rainfall_trend = wm.query(
        f"""
        SELECT t.Year, r.District_Name AS District,
               ROUND(SUM(f.Rainfall_mm), 2) AS Total_Rainfall_mm,
               ROUND(AVG(f.Rainfall_mm), 2) AS Avg_Monthly_Rainfall_mm,
               ROUND(AVG(f.Temperature_C), 2) AS Avg_Temperature_C,
               ROUND(AVG(f.Drought_Index), 3) AS Avg_Drought_Index
        FROM Fact_Climate f
        JOIN Dim_Region r ON f.Region_ID = r.Region_ID
        JOIN Dim_Time t ON f.Time_ID = t.Time_ID
        {c_wsql}
        GROUP BY t.Year, r.District_Name
        ORDER BY t.Year, r.District_Name
        """,
        tuple(c_params),
    )

    severity_dist = wm.query(
        f"""
        SELECT d.Severity_Label AS Severity, COUNT(*) AS Count
        FROM Fact_Climate f
        JOIN Dim_Region r ON f.Region_ID = r.Region_ID
        JOIN Dim_Time t ON f.Time_ID = t.Time_ID
        JOIN Dim_Drought d ON f.Drought_ID = d.Drought_ID
        {c_wsql}
        GROUP BY d.Severity_Label
        """,
        tuple(c_params),
    )

    district_yield_comp = wm.query(
        f"""
        SELECT r.District_Name AS District,
               ROUND(AVG(fy.Crop_Yield_ton_ha), 3) AS Avg_Yield_ton_ha,
               ROUND(AVG(fy.Synthetic_NDVI_Proxy), 3) AS Avg_NDVI_Proxy
        FROM Fact_Crop_Yield fy
        JOIN Dim_Region r ON fy.Region_ID = r.Region_ID
        JOIN Dim_Season_Time st ON fy.Season_Time_ID = st.Season_Time_ID
        JOIN Dim_Crop c ON fy.Crop_ID = c.Crop_ID
        {y_wsql}
        GROUP BY r.District_Name
        ORDER BY Avg_Yield_ton_ha DESC
        """,
        tuple(y_params),
    )

    seasonal_patterns = wm.query(
        f"""
        SELECT t.Season,
               ROUND(AVG(f.Rainfall_mm), 2) AS Avg_Rainfall_mm,
               ROUND(AVG(f.Temperature_C), 2) AS Avg_Temperature_C,
               ROUND(AVG(f.Humidity_pct), 2) AS Avg_Humidity_pct,
               ROUND(AVG(f.Soil_Moisture_pct), 2) AS Avg_Soil_Moisture_pct
        FROM Fact_Climate f
        JOIN Dim_Region r ON f.Region_ID = r.Region_ID
        JOIN Dim_Time t ON f.Time_ID = t.Time_ID
        {c_wsql}
        GROUP BY t.Season
        """,
        tuple(c_params),
    )

    ravi = _load_json(TABLES_DIR / "vulnerability_ravi.json")
    clf = _load_json(TABLES_DIR / "classification_results.json")
    reg = _load_json(TABLES_DIR / "regression_results.json")
    xai = _load_json(TABLES_DIR / "xai_global.json")
    assoc = _load_json(TABLES_DIR / "association_results.json")
    eda = _load_json(TABLES_DIR / "eda_summary.json")
    stats_res = _load_json(TABLES_DIR / "hypothesis_tests.json")

    most_vulnerable = ravi["district_rankings"][0]
    best_clf_entry = next(r for r in clf["model_comparison"] if r["model"] == clf["selected_model"])
    best_reg_entry = next(r for r in reg["model_comparison"] if r["model"] == reg["selected_model"])

    top_rule = assoc["rules"][0] if assoc.get("rules") else None

    return {
        "filters_applied": {
            "district": district or "All",
            "year_start": year_start or 2015,
            "year_end": year_end or 2025,
            "season": season or "All",
            "crop": crop or "All",
        },
        "kpis": {
            "total_climate_records": kpi_climate["total_climate_records"],
            "total_yield_records_synthetic": kpi_yield["total_yield_records"],
            "districts_covered": kpi_climate["districts_covered"],
            "avg_monthly_rainfall_mm": kpi_climate["avg_monthly_rainfall_mm"] or 0.0,
            "avg_temperature_c": kpi_climate["avg_temperature_c"] or 0.0,
            "avg_soil_moisture_pct": kpi_climate["avg_soil_moisture_pct"] or 0.0,
            "avg_drought_index": kpi_climate["avg_drought_index"] or 0.0,
            "avg_crop_yield_ton_ha": kpi_yield["avg_crop_yield_ton_ha"] or 0.0,
            "high_drought_pct": kpi_climate["high_drought_pct"] or 0.0,
            "most_vulnerable_district": most_vulnerable["district"],
            "most_vulnerable_ravi": most_vulnerable["ravi_score"],
        },
        "visualizations": {
            "rainfall_trend": rainfall_trend,
            "severity_distribution": severity_dist,
            "district_yield_comparison_synthetic": district_yield_comp,
            "seasonal_patterns": seasonal_patterns,
            "ravi_rankings": ravi["district_rankings"],
            "important_climate_factors": xai["drought_classifier_permutation_importance"][:6],
        },
        "fixed_model_evaluation_summary": {
            "note": "Fixed chronological evaluation metrics on Unseen Test (2024-2025); unaffected by dashboard descriptive filters.",
            "drought_classifier": {
                "selected_model": clf["selected_model"],
                "test_accuracy": best_clf_entry["test_metrics"]["accuracy"],
                "test_macro_f1": best_clf_entry["test_metrics"]["macro_f1"],
                "test_high_drought_recall": best_clf_entry["test_metrics"]["high_drought_recall"],
                "is_synthetic_target": False,
            },
            "yield_regressor": {
                "selected_model": reg["selected_model"],
                "test_rmse": best_reg_entry["test_metrics"]["rmse"],
                "test_r2": best_reg_entry["test_metrics"]["r2"],
                "is_synthetic_target": True,
            },
        },
        "research_insights": {
            "climate_eda": eda["insights"],
            "statistical_finding": (
                f"Chi-square independence test (District vs Drought Severity): chi2={stats_res['chi_square_tests']['independence_district_vs_severity']['test_statistic']}, "
                f"p={stats_res['chi_square_tests']['independence_district_vs_severity']['p_value']:.4g} — "
                f"{stats_res['chi_square_tests']['independence_district_vs_severity']['decision']}."
            ),
            "top_association_rule": top_rule["interpretation"] if top_rule else "No rule available.",
            "vulnerability_observation": f"{most_vulnerable['district']} ranks #1 in RAVI ({most_vulnerable['ravi_score']}, {most_vulnerable['risk_category']} risk) across all sensitivity weighting checks.",
            "limitations": [
                "Monthly climate observations are real NASA POWER MERRA-2 reanalysis points; crop yield & NDVI proxy are a separately labelled synthetic agronomic demonstration layer.",
                "Drought severity classes use training-set tertile percentiles and are NOT official IMD drought declarations.",
                "Correlations and association rules show statistical co-occurrence, not causal mechanisms.",
            ],
        },
    }


def get_dataset_records(
    dataset: str = "climate",
    district: Optional[str] = None,
    season: Optional[str] = None,
    year: Optional[int] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "asc",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """Searchable, filterable, sortable, paginated dataset explorer."""
    path = CLIMATE_PROCESSED_FILE if dataset == "climate" else CROP_YIELD_PROCESSED_FILE
    df = pd.read_csv(path)

    if district and district != "All":
        df = df[df["District"] == district]
    if season and season != "All":
        df = df[df["Season"] == season]
    if year is not None:
        df = df[df["Year"] == int(year)]
    if search:
        q = search.strip().lower()
        mask = df.astype(str).apply(lambda s: s.str.lower().str.contains(q, na=False)).any(axis=1)
        df = df[mask]

    if sort_by and sort_by in df.columns:
        df = df.sort_values(sort_by, ascending=(sort_dir.lower() != "desc"))

    total = int(len(df))
    start = (page - 1) * page_size
    end = start + page_size
    page_df = df.iloc[start:end]

    return {
        "dataset": dataset,
        "total_records": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "columns": list(df.columns),
        "records": page_df.to_dict(orient="records"),
    }


def run_interactive_stat_test(payload: dict) -> dict:
    """Run live hypothesis test against filtered SQLite warehouse climate observations."""
    wm = WarehouseManager()
    metric = payload["metric"]
    col_map = {
        "Rainfall_mm": "f.Rainfall_mm",
        "Temperature_C": "f.Temperature_C",
        "Humidity_pct": "f.Humidity_pct",
        "Soil_Moisture_pct": "f.Soil_Moisture_pct",
        "Drought_Index": "f.Drought_Index",
    }
    sql_col = col_map[metric]
    season = payload.get("season")
    season_filter = " AND t.Season = ?" if (season and season != "All") else ""
    base_params = [season] if (season and season != "All") else []

    if payload["test_type"] == "two_sample_t":
        da, db = payload["district_a"], payload["district_b"]
        a_rows = wm.query(
            f"SELECT {sql_col} AS v FROM Fact_Climate f JOIN Dim_Region r ON f.Region_ID=r.Region_ID JOIN Dim_Time t ON f.Time_ID=t.Time_ID WHERE r.District_Name = ? {season_filter}",
            tuple([da] + base_params),
        )
        b_rows = wm.query(
            f"SELECT {sql_col} AS v FROM Fact_Climate f JOIN Dim_Region r ON f.Region_ID=r.Region_ID JOIN Dim_Time t ON f.Time_ID=t.Time_ID WHERE r.District_Name = ? {season_filter}",
            tuple([db] + base_params),
        )
        a = np.array([r["v"] for r in a_rows], dtype=float)
        b = np.array([r["v"] for r in b_rows], dtype=float)
        t_stat, p_val = stats.ttest_ind(a, b, equal_var=False)
        return {
            "test_type": "Welch's Independent Two-Sample T-Test",
            "metric": metric,
            "groups": [da, db],
            "sample_sizes": {da: len(a), db: len(b)},
            "means": {da: round(float(a.mean()), 3), db: round(float(b.mean()), 3)},
            "test_statistic": round(float(t_stat), 4),
            "p_value": float(p_val),
            "decision": "Reject H0 (alpha=0.05)" if p_val <= 0.05 else "Fail to reject H0",
        }

    if payload["test_type"] == "one_way_anova":
        rows = wm.query(
            f"SELECT r.District_Name AS d, {sql_col} AS v FROM Fact_Climate f JOIN Dim_Region r ON f.Region_ID=r.Region_ID JOIN Dim_Time t ON f.Time_ID=t.Time_ID WHERE 1=1 {season_filter}",
            tuple(base_params),
        )
        df = pd.DataFrame(rows)
        groups = [g["v"].to_numpy() for _, g in df.groupby("d")]
        names = [d for d, _ in df.groupby("d")]
        f_stat, p_val = stats.f_oneway(*groups)
        kw_stat, kw_p = stats.kruskal(*groups)
        return {
            "test_type": "One-Way ANOVA Across All 5 Districts",
            "metric": metric,
            "district_means": {d: round(float(g.mean()), 3) for d, g in zip(names, groups)},
            "test_statistic": round(float(f_stat), 4),
            "p_value": float(p_val),
            "kruskal_H": round(float(kw_stat), 4),
            "kruskal_p": float(kw_p),
            "decision": "Reject H0 (alpha=0.05)" if p_val <= 0.05 else "Fail to reject H0",
        }

    # Chi-Square Independence (District vs Drought Severity)
    rows = wm.query(
        f"SELECT r.District_Name AS d, d2.Severity_Label AS s FROM Fact_Climate f JOIN Dim_Region r ON f.Region_ID=r.Region_ID JOIN Dim_Time t ON f.Time_ID=t.Time_ID JOIN Dim_Drought d2 ON f.Drought_ID=d2.Drought_ID WHERE 1=1 {season_filter}",
        tuple(base_params),
    )
    df = pd.DataFrame(rows)
    ct = pd.crosstab(df["d"], df["s"])
    chi2, p_val, dof, exp = stats.chi2_contingency(ct.values)
    return {
        "test_type": "Chi-Square Test of Independence (District vs Drought Severity)",
        "degrees_of_freedom": int(dof),
        "test_statistic": round(float(chi2), 4),
        "p_value": float(p_val),
        "columns": ct.columns.tolist(),
        "districts": ct.index.tolist(),
        "observed_table": ct.values.tolist(),
        "expected_table": np.round(exp, 2).tolist(),
        "decision": "Reject H0 (alpha=0.05)" if p_val <= 0.05 else "Fail to reject H0",
    }


def get_unit_wise_learning_content() -> dict:
    """Build complete 6-unit interactive learning data backed by actual project computations."""
    etl = _load_json(METADATA_DIR / "etl_log.json")
    olap = _load_json(TABLES_DIR / "olap_showcase.json")
    stat = _load_json(TABLES_DIR / "hypothesis_tests.json")
    corr = _load_json(TABLES_DIR / "correlation_results.json")
    reg = _load_json(TABLES_DIR / "regression_results.json")
    assoc = _load_json(TABLES_DIR / "association_results.json")
    clf = _load_json(TABLES_DIR / "classification_results.json")

    return {
        "units": [
            {
                "unit_number": 1,
                "title": "Unit 1 — Data Warehousing & ETL",
                "concepts": [
                    {
                        "name": "Data Warehouse Architecture & ETL Pipeline",
                        "definition": "A subject-oriented, integrated, time-variant, and non-volatile analytical repository fed by an Extract-Validate-Transform-Load-Verify pipeline.",
                        "need": "Operational CSV files cannot enforce referential integrity, historical time-series consistency, or fast multi-dimensional slicing.",
                        "formula": "Warehouse_Rows = Validated_Extracted_Rows - Rejected_Rows (Idempotent Upsert)",
                        "working_principle": "Bottom Tier (NASA POWER raw + SQLite staging/warehouse) -> Middle Tier (SQL OLAP engine) -> Top Tier (FastAPI + React Dashboard).",
                        "numerical_example": {
                            "input": f"Climate CSV: {etl['fact_climate_total']} monthly rows; Crop Yield CSV: {etl['fact_crop_yield_total']} seasonal rows",
                            "intermediate": "Validation checks domain bounds (Rainfall >= 0, Humidity/Soil Moisture in [0, 100]) and UNIQUE grain keys.",
                            "output": etl["table_counts"],
                        },
                        "python_snippet": "conn.executemany('INSERT OR IGNORE INTO Fact_Climate (...) VALUES (...)', rows)",
                        "interpretation": "Re-running the ETL pipeline loads 0 duplicate records, proving non-volatility and idempotency.",
                        "advantages": ["Single source of truth", "Auditable ETL_Log", "Clean separation of OLTP ingestion vs OLAP analytics"],
                        "limitations": ["SQLite is single-node; distributed partitioning is simulated locally via Data Mart views."],
                    }
                ],
            },
            {
                "unit_number": 2,
                "title": "Unit 2 — Dimensional Modelling & OLAP",
                "concepts": [
                    {
                        "name": "Star, Snowflake & Fact Constellation Schemas + 5 OLAP Operations",
                        "definition": "Dimensional modelling structures facts (numerical measures) around descriptive dimensions; OLAP enables Roll-up, Drill-down, Slice, Dice, and Pivot.",
                        "need": "Climate observations occur monthly (660 rows) while crop yields occur seasonally (385 rows); Fact Constellation aligns both without duplicating yield across months.",
                        "formula": "Roll-up: GROUP BY higher hierarchy (Month -> Year); Pivot: Cross-tab(Dim_Row x Dim_Col)",
                        "working_principle": "Fact_Climate links Dim_Region, Dim_Time, Dim_Drought; Fact_Crop_Yield shares conformed Dim_Region & Dim_Season_Time.",
                        "numerical_example": {
                            "input": "Pivot District x Season on AVG(Rainfall_mm)",
                            "intermediate": olap["pivot"]["result"]["sql_query"],
                            "output": olap["pivot"]["result"]["pivot_table"],
                        },
                        "python_snippet": "execute_olap_query('pivot', ['District', 'Season'], measure='Rainfall_mm', agg='AVG')",
                        "interpretation": olap["pivot"]["result"]["interpretation"],
                        "advantages": ["Fast intuitive queries", "Prevents invalid SUM() on temperature/yield rates"],
                        "limitations": ["Snowflake normalization increases join depth compared to Star Schema."],
                    }
                ],
            },
            {
                "unit_number": 3,
                "title": "Unit 3 — Statistical Hypothesis Testing",
                "concepts": [
                    {
                        "name": "Z-Test, T-Test, Chi-Square Test & F-Test",
                        "definition": "Inferential frameworks evaluating sample evidence against a null hypothesis H0 at significance level alpha = 0.05.",
                        "need": "Distinguishes genuine regional climate/drought differences from random sampling fluctuation.",
                        "formula": "Z=(x̄-μ)/(σ/√n), t=(x̄-μ)/(s/√n), χ²=Σ((O-E)²/E), F=s₁²/s₂²",
                        "working_principle": "Check assumptions (expected cell counts >= 5, sample sizes), compute test statistic & p-value, and compare p-value against alpha = 0.05.",
                        "numerical_example": {
                            "input": "Chi-Square Independence: District (5) x Drought Severity (3)",
                            "intermediate": {
                                "observed": stat["chi_square_tests"]["independence_district_vs_severity"]["observed_table"],
                                "expected": stat["chi_square_tests"]["independence_district_vs_severity"]["expected_table"],
                            },
                            "output": {
                                "chi2": stat["chi_square_tests"]["independence_district_vs_severity"]["test_statistic"],
                                "df": stat["chi_square_tests"]["independence_district_vs_severity"]["df"],
                                "p_value": stat["chi_square_tests"]["independence_district_vs_severity"]["p_value"],
                                "decision": stat["chi_square_tests"]["independence_district_vs_severity"]["decision"],
                            },
                        },
                        "python_snippet": "chi2, p, dof, expected = stats.chi2_contingency(observed_table)",
                        "interpretation": stat["chi_square_tests"]["independence_district_vs_severity"]["practical_interpretation"],
                        "advantages": ["Rigorous decision thresholds", "Quantifies effect size (Cramér's V, Cohen's d)"],
                        "limitations": ["Failing to reject H0 does not prove H0 true; monthly climate data has seasonal autocorrelation."],
                    }
                ],
            },
            {
                "unit_number": 4,
                "title": "Unit 4 — Correlation & Regression Analysis",
                "concepts": [
                    {
                        "name": "Pearson r, Spearman ρ, Linear, Polynomial & Logistic Regression",
                        "definition": "Correlation measures linear/monotonic association strength; regression models continuous yield (OLS/Polynomial) or binary event probability (Logistic).",
                        "need": "Quantifies climate-drought relationships and detects collinearity (VIF) before fitting predictive models.",
                        "formula": "r = Σ(dx·dy)/√(Σdx²·Σdy²), ρ = 1 - 6Σd²/[n(n²-1)], Y = β₀ + β₁X + β₂X²",
                        "working_principle": "Fit scaling & polynomial terms strictly on 2015-2022 training data; evaluate MAE, RMSE, R² on 2023 validation & 2024-2025 unseen test.",
                        "numerical_example": {
                            "input": corr["educational_examples"]["spearman_manual_demo"],
                            "intermediate": reg["manual_slr_demo"],
                            "output": {
                                "selected_yield_model": reg["selected_model"],
                                "polynomial_comparison": reg["polynomial_degree_comparison"],
                            },
                        },
                        "python_snippet": "r, p = stats.pearsonr(x, y); rho, sp = stats.spearmanr(x, y)",
                        "interpretation": "Correlation never implies causation; Polynomial Ridge captures non-linear moisture/rainfall yield curves better than simple linear regression.",
                        "advantages": ["Transparent coefficients & residual diagnostics", "Clear underfitting vs overfitting comparison"],
                        "limitations": ["VIF reveals strong collinearity among T2M, T2M_MAX, and T2M_MIN."],
                    }
                ],
            },
            {
                "unit_number": 5,
                "title": "Unit 5 — Association Rule Mining",
                "concepts": [
                    {
                        "name": "Apriori, FP-Growth, ECLAT & Scalable Mining Variants",
                        "definition": "Discovers frequent co-occurring climate conditions and high-lift rules from discretized transaction records.",
                        "need": "Uncovers multi-factor combinations (e.g., low humidity + low soil moisture + high temp) associated with high drought stress.",
                        "formula": "Support(X→Y)=P(X∪Y), Confidence=P(Y|X), Lift=Confidence/Support(Y)",
                        "working_principle": "Apriori uses join+prune (C_k->L_k); FP-Growth compresses into an FP-tree without candidates; ECLAT intersects vertical TID-sets.",
                        "numerical_example": {
                            "input": assoc["educational_demos"]["apriori_step_by_step"]["transactions"],
                            "intermediate": {
                                "L1": assoc["educational_demos"]["apriori_step_by_step"]["L1"],
                                "L2": assoc["educational_demos"]["apriori_step_by_step"]["L2"],
                                "L3": assoc["educational_demos"]["apriori_step_by_step"]["L3"],
                            },
                            "output": assoc["algorithm_comparison"],
                        },
                        "python_snippet": "freq = fpgrowth(one_hot_df, min_support=0.12, use_colnames=True)",
                        "interpretation": "All three algorithms produce identical frequent itemset counts, while FP-Growth avoids exponential candidate generation.",
                        "advantages": ["Human-readable IF-THEN rules", "Handles non-linear multi-attribute co-occurrence"],
                        "limitations": ["Requires discretization thresholds; rules indicate co-occurrence, not causality."],
                    }
                ],
            },
            {
                "unit_number": 6,
                "title": "Unit 6 — Classification & Decision Trees",
                "concepts": [
                    {
                        "name": "Entropy, Information Gain, Gain Ratio, Gini Impurity & CART",
                        "definition": "Supervised categorical prediction splitting feature space to maximize class purity via Entropy/Gain Ratio (ID3/C4.5) or Gini impurity (CART).",
                        "need": "Estimates drought severity (Low, Moderate, High) directly from observable weather & soil indicators without leaking Drought_Index.",
                        "formula": "H(S)=-Σpᵢlog₂(pᵢ), Gini(S)=1-Σpᵢ², Weighted Gini=Σ(nⱼ/n)·Gini(childⱼ)",
                        "working_principle": "Evaluates candidate splits on training folds, tunes max_depth on 2023 validation, and prioritizes High-drought recall on 2024-2025 unseen test.",
                        "numerical_example": {
                            "input": clf["educational_tree_demos"]["toy_dataset"],
                            "intermediate": {
                                "parent_entropy": clf["educational_tree_demos"]["parent_entropy"],
                                "parent_gini": clf["educational_tree_demos"]["parent_gini"],
                                "cart_splits": clf["educational_tree_demos"]["cart_binary_splits"],
                            },
                            "output": {
                                "id3_root": clf["educational_tree_demos"]["id3_best_root"],
                                "c45_root": clf["educational_tree_demos"]["c45_best_root"],
                                "cart_root": clf["educational_tree_demos"]["cart_best_split"],
                                "sklearn_verified": clf["educational_tree_demos"]["sklearn_cart_verification"],
                            },
                        },
                        "python_snippet": "DecisionTreeClassifier(criterion='gini', max_depth=4).fit(X_train, y_train)",
                        "interpretation": f"Selected {clf['selected_model']} based on validation Macro-F1 and High-severity recall while keeping full CART interpretability.",
                        "advantages": ["Handles non-linear thresholds", "Interpretable rule paths", "Zero target leakage"],
                        "limitations": ["Single shallow trees can underfit subtle interactions compared to Gradient Boosting."],
                    }
                ],
            },
        ]
    }


def get_consolidated_reports() -> dict:
    """Return available generated reports and analytical summaries."""
    quality = _load_json(REPORTS_DIR / "data_quality_report.json")
    eval_rep = _load_json(TABLES_DIR / "model_evaluation_report.json")
    prov_path = REPORTS_DIR / "dataset_provenance_report.md"
    provenance_md = prov_path.read_text(encoding="utf-8") if prov_path.exists() else ""
    return {
        "provenance_markdown": provenance_md,
        "data_quality_summary": {
            "climate_raw_shape": quality["climate_raw_audit"]["shape"],
            "climate_missing": quality["climate_raw_audit"]["total_missing"],
            "crop_raw_shape": quality["crop_raw_audit"]["shape"],
            "crop_missing": quality["crop_raw_audit"]["total_missing"],
        },
        "model_evaluation": eval_rep,
    }
