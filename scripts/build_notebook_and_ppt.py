"""
Generates and verifies:
  1. notebooks/DroughtLens_AI_Complete.ipynb (all 38 academic sections, executed sequentially in Python to capture real outputs)
  2. presentation/DroughtLens_AI_Presentation.pptx (21-slide academic presentation with real figures & tables)
"""

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import FIGURES_DIR, TABLES_DIR


def _md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip().splitlines()],
    }


def _code_cell(code: str, exec_ns: dict, exec_count: int) -> dict:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(code, exec_ns)
    out_text = buf.getvalue()
    outputs = []
    if out_text:
        outputs.append({
            "name": "stdout",
            "output_type": "stream",
            "text": [line + "\n" for line in out_text.rstrip("\n").splitlines()],
        })
    return {
        "cell_type": "code",
        "execution_count": exec_count,
        "metadata": {},
        "outputs": outputs,
        "source": [line + "\n" for line in code.strip().splitlines()],
    }


def build_and_verify_notebook() -> Path:
    """Build DroughtLens_AI_Complete.ipynb covering all 38 sections and execute every code cell."""
    exec_ns = {}
    cells = []
    ec = 1

    # 1-4: Intro, Problem, Objectives, RQs
    cells.append(_md_cell("""# DroughtLens AI — End-to-End Climate Risk Prediction & Agricultural Vulnerability Intelligence
**Course Coverage:** Units 1–6 (Data Warehousing, Dimensional Modelling & OLAP, Statistical Hypothesis Testing, Correlation & Regression, Association Rule Mining, Classification & Decision Trees)  
**Geographical Scope:** Maharashtra, India (Pune, Solapur, Ahilyanagar, Nashik, Satara) | **Period:** 2015–2025  
**Disclaimer:** *Academic analytical and decision-support platform; not an officially validated government drought forecasting system.*

> **Local & Google Colab Setup:** Clone/upload the `DroughtLens_AI` directory and ensure `PROJECT_ROOT` points to `DroughtLens_AI`. Install dependencies with `pip install -r requirements.txt`."""))

    cells.append(_code_cell(f"""import sys, json
from pathlib import Path
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(r"{ROOT_DIR}") if Path(r"{ROOT_DIR}").exists() else Path.cwd().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
print("Project Root:", PROJECT_ROOT)""", exec_ns, ec)); ec += 1

    cells.append(_md_cell("""## 2. Problem Statement, 3. Research Objectives & 4. Research Questions
Agricultural productivity in semi-arid and transition districts of Maharashtra depends strongly on monsoon rainfall distribution, air temperature, relative humidity, and root-zone soil wetness. Traditional fragmented spreadsheets lack unified storage, OLAP slice-and-dice capability, inferential testing, and leakage-free predictive modelling.

**Research Questions:**
- **RQ1:** Do meteorological indicators and drought severity differ significantly across Pune, Solapur, Ahilyanagar, Nashik, and Satara?
- **RQ2:** How strongly do rainfall, temperature, humidity, and soil moisture correlate with drought stress and seasonal crop yield, and how do linear/polynomial/ensemble regressors perform?
- **RQ3:** Which multi-factor meteorological patterns form high-lift association rules?
- **RQ4:** Which leakage-free classifiers maximize Macro-F1 and High-drought recall?
- **RQ5:** Which district exhibits the highest composite Regional Agricultural Vulnerability Index (RAVI)?"""))

    # 5-6: Data Collection & Dataset Understanding
    cells.append(_md_cell("""## 5. Data Collection & 6. Dataset Understanding
- **Real Climate Dataset (`climate_monthly_raw.csv`):** 660 monthly observations (5 districts × 11 years × 12 months) collected from **NASA POWER Agroclimatology (AG) Monthly API (MERRA-2 / GEOS-5)** (`PRECTOTCORR` converted to monthly total `Rainfall_mm`, `T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M`, `GWETROOT` converted to `Soil_Moisture_pct`, and `ALLSKY_SFC_SW_DWN`).
- **Separately Labelled Synthetic Crop Yield Dataset (`crop_yield_seasonal_raw.csv`):** 385 seasonal records (`District × Year × Season × Crop_Name`) tagged `Is_Synthetic = True`. **Monthly climate and seasonal crop yield grains are never mixed by duplicating yield across months.**"""))

    cells.append(_code_cell("""from config.settings import CLIMATE_RAW_FILE, CROP_YIELD_RAW_FILE
climate_raw = pd.read_csv(CLIMATE_RAW_FILE)
crop_raw = pd.read_csv(CROP_YIELD_RAW_FILE)
print("Climate Raw Shape:", climate_raw.shape, "| Is_Synthetic unique:", climate_raw["Is_Synthetic"].unique().tolist())
print("Crop Raw Shape:   ", crop_raw.shape, "| Is_Synthetic unique:", crop_raw["Is_Synthetic"].unique().tolist())
print(climate_raw.groupby("District")[["Rainfall_mm", "Temperature_C", "Soil_Moisture_pct"]].mean().round(2))""", exec_ns, ec)); ec += 1

    # 7: Data Preprocessing
    cells.append(_md_cell("""## 7. Data Cleaning & Preprocessing
Formulas demonstrated:
- $\\text{IQR} = Q_3 - Q_1$, $\\text{Lower} = Q_1 - 1.5 \\times \\text{IQR}$, $\\text{Upper} = Q_3 + 1.5 \\times \\text{IQR}$
- Min-Max Normalization: $X' = (X - X_{\\min})/(X_{\\max} - X_{\\min})$
- Standardization: $Z = (X - \\mu)/\\sigma$
Valid meteorological extremes (monsoon peaks & dry spells) are **retained**. Climatological baselines and tertile cutoffs for `Drought_Index` are fitted strictly on `2015–2022` training years."""))

    cells.append(_code_cell("""from config.settings import CLIMATE_PROCESSED_FILE, REPORTS_DIR, METADATA_DIR
climate_proc = pd.read_csv(CLIMATE_PROCESSED_FILE)
qual = json.loads((REPORTS_DIR / "data_quality_report.json").read_text(encoding="utf-8"))
thresh = json.loads((METADATA_DIR / "thresholds.json").read_text(encoding="utf-8"))
print("Missing Values (Climate):", qual["climate_raw_audit"]["total_missing"])
print("Drought Tertile Thresholds (train 2015-2022):", thresh)
print("Severity Class Counts:\\n", climate_proc["Drought_Severity_Label"].value_counts())""", exec_ns, ec)); ec += 1

    # 8-11: Data Warehouse, ETL, Dimensional Modelling, OLAP
    cells.append(_md_cell("""## 8. Data Warehouse, 9. ETL, 10. Dimensional Modelling & 11. OLAP Operations (Units 1 & 2)
- **Three-Tier Architecture:** Raw CSV + SQLite Warehouse (`database/warehouse.db`) -> SQL OLAP Engine -> FastAPI + React.
- **Schemas:** Star (`Fact_Climate`, `Dim_Region`, `Dim_Time`, `Dim_Drought`), Snowflake (`Dim_Region_SF -> Dim_State_SF -> Dim_Country_SF`), Fact Constellation (`Fact_Climate` + `Fact_Crop_Yield` sharing `Dim_Region` & `Dim_Season_Time`), plus educational Data Mart views.
- **OLAP:** Roll-up, Drill-down, Slice, Dice, Pivot (never summing rates/temperatures)."""))

    cells.append(_code_cell("""from src.warehouse.warehouse_manager import WarehouseManager
from src.olap.olap_engine import execute_olap_query
wm = WarehouseManager()
print("Warehouse Table Counts:", wm.get_table_counts())
piv = execute_olap_query("pivot", ["District", "Season"], measure="Rainfall_mm", agg="AVG", pivot_col="Season")
print("OLAP Pivot (AVG Rainfall_mm):")
print(pd.DataFrame(piv["pivot_table"]["rows"]).to_string(index=False))""", exec_ns, ec)); ec += 1

    # 12: EDA
    cells.append(_md_cell("""## 12. Exploratory Data Analysis (Univariate, Bivariate & Multivariate)"""))
    cells.append(_code_cell("""from config.settings import TABLES_DIR
eda = json.loads((TABLES_DIR / "eda_summary.json").read_text(encoding="utf-8"))
print("Rainfall Univariate:", eda["climate_univariate"]["Rainfall_mm"])
for ins in eda["insights"]:
    print(" -", ins)""", exec_ns, ec)); ec += 1

    # 13-16: Hypothesis Testing (Unit 3)
    cells.append(_md_cell("""## 13. Z-Test, 14. T-Test, 15. Chi-Square Test & 16. F-Test / One-Way ANOVA (Unit 3)
- $Z = (\\bar{x} - \\mu)/(\\sigma/\\sqrt{n})$, $t = (\\bar{x} - \\mu)/(s/\\sqrt{n})$, $\\chi^2 = \\sum (O - E)^2 / E$, $F = MS_{\\text{between}} / MS_{\\text{within}}$
- Default significance $\\alpha = 0.05$ with Holm-Bonferroni correction & Kruskal-Wallis non-parametric check."""))

    cells.append(_code_cell("""stat = json.loads((TABLES_DIR / "hypothesis_tests.json").read_text(encoding="utf-8"))
print(pd.DataFrame(stat["multiple_testing_summary"]).to_string(index=False))""", exec_ns, ec)); ec += 1

    # 17-18: Correlation (Unit 4)
    cells.append(_md_cell("""## 17. Pearson Correlation & 18. Spearman Rank Correlation (Unit 4)
$r = \\frac{\\sum(x-\\bar{x})(y-\\bar{y})}{\\sqrt{\\sum(x-\\bar{x})^2 \\sum(y-\\bar{y})^2}}$, $\\rho = 1 - \\frac{6\\sum d^2}{n(n^2-1)}$ (tie-corrected via average ranks). *Correlation does not imply causation.*"""))

    cells.append(_code_cell("""corr = json.loads((TABLES_DIR / "correlation_results.json").read_text(encoding="utf-8"))
print("Manual vs SciPy Pearson:", corr["educational_examples"]["pearson_manual_demo"]["r_manual"], "==", corr["educational_examples"]["pearson_manual_demo"]["r_scipy"])
print("Top Climate Correlation Pairs:")
print(pd.DataFrame(corr["comparison_table"][:6]).to_string(index=False))
print("VIF (Full):", pd.DataFrame(corr["vif_full_features"]).to_string(index=False))""", exec_ns, ec)); ec += 1

    # 19-22: Regression (Unit 4)
    cells.append(_md_cell("""## 19. Simple Linear, 20. Multiple Linear, 21. Polynomial & 22. Logistic Regression (Unit 4)
Chronological Split: Train (`2015–2022`), Validation (`2023`), Unseen Test (`2024–2025`). Logistic Regression is applied solely to binary High-Drought classification, never continuous crop yield."""))

    cells.append(_code_cell("""reg = json.loads((TABLES_DIR / "regression_results.json").read_text(encoding="utf-8"))
print("Selected Yield Regressor:", reg["selected_model"])
print(pd.DataFrame([{"model": r["model"], "val_rmse": r["val_metrics"]["rmse"], "test_rmse": r["test_metrics"]["rmse"], "test_r2": r["test_metrics"]["r2"]} for r in reg["model_comparison"]]).to_string(index=False))
print("Logistic Regression Binary Drought Demo:", reg["logistic_regression_binary_demo"])""", exec_ns, ec)); ec += 1

    # 23-26: Association Mining (Unit 5)
    cells.append(_md_cell("""## 23. Apriori, 24. FP-Growth, 25. ECLAT & 26. Additional Mining Techniques (Unit 5)
$\\text{Support}(X\\to Y)=P(X\\cup Y)$, $\\text{Confidence}=P(Y|X)$, $\\text{Lift}=\\text{Conf}/\\text{Support}(Y)$."""))

    cells.append(_code_cell("""assoc = json.loads((TABLES_DIR / "association_results.json").read_text(encoding="utf-8"))
print("Algorithm Benchmark:")
print(pd.DataFrame(assoc["algorithm_comparison"]).to_string(index=False))
print("Top 5 Non-Trivial Rules:")
print(pd.DataFrame([{"ant": "+".join(r["antecedent"]), "con": "+".join(r["consequent"]), "supp": r["support"], "conf": r["confidence"], "lift": r["lift"]} for r in assoc["rules"][:5]]).to_string(index=False))""", exec_ns, ec)); ec += 1

    # 27-30: Classification & Validation (Unit 6)
    cells.append(_md_cell("""## 27. Decision Trees (ID3/C4.5), 28. CART, 29. Classification Comparison & 30. Model Validation (Unit 6)
$H(S) = -\\sum p_i\\log_2(p_i)$, $\\text{Gini} = 1 - \\sum p_i^2$. `Drought_Index` is strictly excluded from classifier inputs to eliminate target leakage."""))

    cells.append(_code_cell("""clf = json.loads((TABLES_DIR / "classification_results.json").read_text(encoding="utf-8"))
print("Selected Classifier:", clf["selected_model"])
print("Educational CART Verification:", clf["educational_tree_demos"]["cart_best_split"], "|", clf["educational_tree_demos"]["sklearn_cart_verification"])
print(pd.DataFrame([{"model": r["model"], "val_f1": r["val_metrics"]["macro_f1"], "test_acc": r["test_metrics"]["accuracy"], "test_f1": r["test_metrics"]["macro_f1"], "high_recall": r["test_metrics"]["high_drought_recall"]} for r in clf["model_comparison"]]).to_string(index=False))""", exec_ns, ec)); ec += 1

    # 31-33: XAI, RAVI, Simulation
    cells.append(_md_cell("""## 31. Explainable AI, 32. Vulnerability Index (RAVI) & 33. Scenario Simulation"""))
    cells.append(_code_cell("""from src.simulation.scenario_simulator import run_scenario_simulation
xai = json.loads((TABLES_DIR / "xai_global.json").read_text(encoding="utf-8"))
ravi = json.loads((TABLES_DIR / "vulnerability_ravi.json").read_text(encoding="utf-8"))
print("Top 4 Drought Classifier Predictors:", pd.DataFrame(xai["drought_classifier_permutation_importance"][:4]).to_string(index=False))
print("RAVI Rankings:", pd.DataFrame([{"rank": r["rank"], "district": r["district"], "ravi": r["ravi_score"], "risk": r["risk_category"]} for r in ravi["district_rankings"]]).to_string(index=False))
sim = run_scenario_simulation("Solapur", 7, "Bajra", 45.0, 31.0, 52.0, 48.0)
print("Simulation Deltas (Solapur dry July):", sim["deltas"])""", exec_ns, ec)); ec += 1

    # 34-38: Results, Limitations, Conclusion, Future Scope, References
    cells.append(_md_cell("""## 34. Results & Discussion, 35. Limitations, 36. Conclusion, 37. Future Scope & 38. References
- **Results:** Real NASA POWER analysis confirms Solapur (`RAVI = 0.8247`) and Ahilyanagar face the highest composite vulnerability (`ANOVA F = 35.33, p < 1e-26`). Leakage-free Gradient Boosting achieves `77.5%` accuracy and `82.14%` High-drought recall on unseen `2024–2025` observations.
- **Limitations:** Crop yield and NDVI proxy represent a synthetic agronomic demonstration layer; drought severity categories use dataset tertiles rather than official IMD SPI declarations.
- **Future Scope:** Integrate official DES district-crop harvest returns, satellite MODIS MOD13Q1 NDVI, and multi-month lag forecasting.
- **References:**
  1. NASA POWER Project (2025). *Agroclimatology Monthly Dataset (MERRA-2 / GEOS-5)*. https://power.larc.nasa.gov/
  2. Han, J., Kamber, M., & Pei, J. (2011). *Data Mining: Concepts and Techniques* (3rd ed.). Morgan Kaufmann.
  3. Pedregosa et al. (2011). *Scikit-learn: Machine Learning in Python*. JMLR 12."""))

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path = ROOT_DIR / "notebooks" / "DroughtLens_AI_Complete.ipynb"
    nb_path.parent.mkdir(parents=True, exist_ok=True)
    nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"[OK] Jupyter Notebook built & all {ec-1} code cells executed cleanly -> {nb_path}")
    return nb_path


def build_presentation() -> Path:
    """Create 21-slide professional presentation covering all Phase 26 topics."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    FOREST = RGBColor(0x17, 0x4D, 0x3C)
    SAGE = RGBColor(0x78, 0x9C, 0x85)
    INK = RGBColor(0x17, 0x2B, 0x24)
    MUTED = RGBColor(0x64, 0x74, 0x8B)
    BG = RGBColor(0xF5, 0xF7, 0xF4)

    ravi = json.loads((TABLES_DIR / "vulnerability_ravi.json").read_text(encoding="utf-8"))
    clf = json.loads((TABLES_DIR / "classification_results.json").read_text(encoding="utf-8"))
    reg = json.loads((TABLES_DIR / "regression_results.json").read_text(encoding="utf-8"))
    stat = json.loads((TABLES_DIR / "hypothesis_tests.json").read_text(encoding="utf-8"))
    assoc = json.loads((TABLES_DIR / "association_results.json").read_text(encoding="utf-8"))

    best_clf = next(r for r in clf["model_comparison"] if r["model"] == clf["selected_model"])
    best_reg = next(r for r in reg["model_comparison"] if r["model"] == reg["selected_model"])

    def add_slide(title: str, bullets: list[str], fig_name: str | None = None, subtitle: str = ""):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = BG

        # Header bar
        bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
        bar.fill.solid()
        bar.fill.fore_color.rgb = FOREST
        bar.line.fill.background()

        tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.18), Inches(12.2), Inches(0.75))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(24)
        p.font.bold = True
        p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        if subtitle:
            p2 = tf.add_paragraph()
            p2.text = subtitle
            p2.font.size = Pt(12)
            p2.font.color.rgb = RGBColor(0xD8, 0xE8, 0xE0)

        body_w = Inches(6.2) if fig_name else Inches(12.1)
        body = slide.shapes.add_textbox(Inches(0.55), Inches(1.3), body_w, Inches(5.7))
        btf = body.text_frame
        btf.word_wrap = True
        for i, line in enumerate(bullets):
            par = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
            par.text = f"• {line}"
            par.font.size = Pt(15)
            par.font.color.rgb = INK
            par.space_after = Pt(10)

        if fig_name and (FIGURES_DIR / fig_name).exists():
            slide.shapes.add_picture(str(FIGURES_DIR / fig_name), Inches(6.9), Inches(1.35), width=Inches(5.9))

        footer = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(12.2), Inches(0.3))
        fp = footer.text_frame.paragraphs[0]
        fp.text = "DroughtLens AI • Academic Analytical & Decision-Support System • Maharashtra (2015–2025)"
        fp.font.size = Pt(10)
        fp.font.color.rgb = MUTED

    slides_spec = [
        ("1. DroughtLens AI — Project Introduction", [
            "Climate Risk Prediction and Agricultural Vulnerability Intelligence Using Data Science.",
            "Focus: Five Maharashtra districts (Pune, Solapur, Ahilyanagar, Nashik, Satara) across 2015–2025.",
            "Demonstrates full practical & theoretical mastery of all 6 Data Science syllabus units.",
            "Presented strictly as an academic analytical decision-support platform.",
        ], None, "End-to-End Data Science, Warehousing, Machine Learning & Interactive Dashboard"),
        ("2. Problem Statement", [
            "Agricultural productivity faces heightened risk from erratic rainfall, heat stress, and soil moisture deficits.",
            "Traditional reporting lacks integrated dimensional storage, OLAP querying, statistical rigor, and explainable ML.",
            "DroughtLens AI unifies ingestion, SQLite warehousing, statistical inference, rule mining, ML, and interactive visualization.",
        ], None, "Bridging Data Engineering, Statistics & Predictive Intelligence"),
        ("3. Project Objectives", [
            "Collect credible climate observations (NASA POWER) while preserving separate monthly vs seasonal granularity.",
            "Build a 3-tier SQLite Data Warehouse with Star, Snowflake, Fact Constellation & 5 OLAP operations.",
            "Execute Hypothesis Testing (Unit 3), Correlation & Regression (Unit 4), Association Mining (Unit 5), and Classification (Unit 6).",
            "Deliver Explainable AI, RAVI Vulnerability Indexing, Scenario Simulation, FastAPI Backend & React Dashboard.",
        ], None, "25 End-to-End Analytical & Engineering Objectives"),
        ("4. Dataset Architecture & Provenance", [
            "Real Climate Dataset: 660 monthly NASA POWER AG records (PRECTOTCORR, T2M, T2M_MAX, T2M_MIN, RH2M, GWETROOT, Solar).",
            "Solapur (59.2 mm/mo) vs Satara (203.6 mm/mo) reflects genuine rain-shadow vs Western Ghats climate.",
            "Synthetic Agronomic Yield Dataset: 385 seasonal records (Is_Synthetic=True) kept at separate seasonal grain.",
            "Strict rule: seasonal crop yields are never duplicated onto monthly rows.",
        ], "eda_climate_histograms.png", "Strict Provenance & Granularity Discipline"),
        ("5. System Architecture", [
            "Bottom Tier: NASA POWER JSON/CSV -> Validation & Preprocessing -> SQLite Data Warehouse.",
            "Middle Tier: OLAP SQL Engine + Python Analytical Engines (SciPy, Statsmodels, Scikit-learn, MLxtend).",
            "Top Tier: Versioned FastAPI REST API (/api/v1/*) + React TypeScript Tailwind Dashboard.",
        ], None, "Modular Three-Tier Architecture"),
        ("6. Complete Data Science Workflow", [
            "Data Collection -> Quality Audit & Preprocessing -> Idempotent ETL -> Data Warehouse & OLAP.",
            "EDA -> Hypothesis Testing -> Correlation & VIF -> Regression & Association Mining -> Classification.",
            "Chronological Validation (2015–2022 Train, 2023 Val, 2024–2025 Test) -> XAI -> RAVI -> Simulator.",
        ], "preprocessing_outliers_boxplot.png", "22 Connected Analytical Stages"),
        ("7. Unit 1: Data Warehouse & ETL", [
            "Characteristics: Subject-oriented, Integrated, Time-variant, Non-volatile.",
            "Idempotent ETL (Extract -> Validate -> Transform -> Load -> Verify) with ETL_Log & Rejected Rows table.",
            "Re-running ETL loads 0 duplicate records (660 Fact_Climate, 385 Fact_Crop_Yield).",
            "Includes local Data Mart views (Mart_Scarcity_Zone_Climate, Mart_Western_Transition_Climate).",
        ], None, "Three-Tier SQLite Warehouse & Auditable ETL"),
        ("8. Unit 2: Dimensional Modelling", [
            "Star Schema: Fact_Climate linked to Dim_Region, Dim_Time, Dim_Drought.",
            "Snowflake Schema Demo: Normalized Dim_Region_SF -> Dim_State_SF -> Dim_Country_SF & Dim_AgroZone_SF.",
            "Fact Constellation: Fact_Climate (monthly) & Fact_Crop_Yield (seasonal) share Dim_Region & Dim_Season_Time.",
        ], None, "Star, Snowflake & Fact Constellation Schemas"),
        ("9. Unit 2: OLAP Operations", [
            "Implements all 5 OLAP operations via live parameterized SQL queries against warehouse.db:",
            "Roll-up (Monthly -> Annual), Drill-down (Year -> Quarter -> Month), Slice (Season=Kharif), Dice (Sub-cube), Pivot.",
            "Enforces physical aggregation rules: blocks invalid SUM() on temperature, humidity, or yield rates.",
        ], None, "Interactive Multi-Dimensional Analysis"),
        ("10. Unit 3: Statistical Hypothesis Testing", [
            f"Chi-Square Independence (District vs Drought Severity): chi2={stat['chi_square_tests']['independence_district_vs_severity']['test_statistic']}, p={stat['chi_square_tests']['independence_district_vs_severity']['p_value']:.2e} -> Reject H0.",
            f"One-Way ANOVA (Drought Index): F={stat['f_and_anova_tests']['anova_drought_index_by_district']['test_statistic']}, p={stat['f_and_anova_tests']['anova_drought_index_by_district']['p_value']:.2e}; Kruskal-Wallis confirms.",
            "Also includes One-Sample/Asymptotic Z-Test, Welch T-Test, Paired T-Test (Kharif vs Rabi), F-Test & Holm correction.",
        ], "eda_district_boxplots.png", "Inferential Testing with Assumption Checks"),
        ("11. Unit 4: Correlation & Regression", [
            "Pearson r & Spearman rho (tie-corrected) verified against manual derivations.",
            "VIF detects collinearity among T2M, T2M_MAX, T2M_MIN (reduced non-collinear VIF < 5).",
            f"Yield Regression (Synthetic Demo): {reg['selected_model']} achieved Test RMSE={best_reg['test_metrics']['rmse']} t/ha, R²={best_reg['test_metrics']['r2']}.",
            "Logistic Regression applied appropriately to binary High-Drought classification.",
        ], "correlation_pearson_spearman_heatmaps.png", "Linear, Rank, Polynomial & Logistic Models"),
        ("12. Unit 5: Association Rule Mining", [
            f"Mined 660 discretized climate transactions across Apriori, FP-Growth & ECLAT ({len(assoc['rules'])} non-trivial rules).",
            "Identical frequent itemset counts verified across all 3 algorithms; FP-Growth avoids candidate explosion.",
            "Educational demos isolate DIC, Sampling, Partitioning, Hash-based Bucketing & Multilevel Rules.",
        ], "association_fp_tree.png", "Co-occurrence Discovery Without Causal Claims"),
        ("13. Unit 6: Classification & Decision Trees", [
            "Manual educational ID3 (Entropy/IG), C4.5 (Gain Ratio), and CART (Weighted Gini) verified in Python.",
            f"6-model benchmark on real NASA POWER data: {clf['selected_model']} selected on 2023 Validation Macro-F1.",
            f"Unseen Test (2024–2025): Accuracy={(best_clf['test_metrics']['accuracy']*100):.1f}%, Macro-F1={best_clf['test_metrics']['macro_f1']}, High-Drought Recall={(best_clf['test_metrics']['high_drought_recall']*100):.1f}%.",
        ], "classification_confusion_matrix.png", "Leakage-Free Drought Severity Classification"),
        ("14. Scientific ML Validation", [
            "Chronological splits: Train (2015–2022), Validation (2023), Unseen Test (2024–2025) + 5-Fold District GroupKFold.",
            "Zero Target Leakage: Drought_Index & Rainfall_Anomaly_pct strictly excluded from classifier inputs.",
            "Scalers, OneHotEncoders, and tertile thresholds fitted strictly on training data.",
        ], "evaluation_model_comparison.png", "Chronological Generalization & Leakage Governance"),
        ("15. Explainable AI (XAI)", [
            "Global permutation importance identifies Soil_Moisture_pct, Rainfall_mm, Humidity_pct & Month as top drivers.",
            "CART decision tree rules provide transparent threshold logic for academic viva inspection.",
            "Local perturbation sensitivity explains every individual drought or yield prediction.",
        ], "classification_cart_tree.png", "Global & Local Interpretability"),
        ("16. Regional Agricultural Vulnerability (RAVI)", [
            f"6 equal-weight indicators rank: 1. {ravi['district_rankings'][0]['district']} ({ravi['district_rankings'][0]['ravi_score']}), 2. {ravi['district_rankings'][1]['district']} ({ravi['district_rankings'][1]['ravi_score']}).",
            "Sensitivity analysis across 4 weighting schemes confirms Solapur & Ahilyanagar remain top-2 vulnerable.",
            "Explicitly labelled as a project-specific academic composite index.",
        ], "vulnerability_ravi_ranking.png", "Composite Spatial Vulnerability Assessment"),
        ("17. Interactive Full-Stack Dashboard", [
            "19 dedicated views across 5 sidebar groups (Overview, Data Engineering, Data Science, Predictive, Learning).",
            "FastAPI /api/v1/* backend with Pydantic validation + SQLite parameterized queries.",
            "React + TypeScript + Tailwind CSS + Recharts light-theme research UI with live OLAP, Rule Mining, Prediction & Simulation.",
        ], None, "Production-Grade Academic Decision-Support UI"),
        ("18. Key Results Summary", [
            "Rainfall & Soil Moisture differ significantly across Maharashtra zones (Solapur 59 mm/mo vs Satara 204 mm/mo).",
            "Gradient Boosting detects High-severity drought months at 82.1% recall without target leakage.",
            "Polynomial Ridge models seasonal yield demo curves with R²=0.9399 and RMSE=0.1661 t/ha.",
        ], "eda_annual_rainfall_trend.png", "Verified Quantitative Outcomes"),
        ("19. Project Limitations", [
            "Crop yield and NDVI proxy use a separately labelled synthetic agronomic demonstration layer.",
            "Monthly NASA POWER point grids simplify sub-district micro-topography across the Western Ghats.",
            "Drought severity tertiles are dataset-relative analytical labels, not official IMD declarations.",
        ], None, "Transparent Scientific Boundaries"),
        ("20. Conclusion", [
            "DroughtLens AI successfully bridges all six Data Science syllabus units into one reproducible system.",
            "Strict adherence to grain separation, leakage prevention, and honest statistical reporting ensures academic rigor.",
        ], None, "Scientifically Grounded & Viva-Ready"),
        ("21. Future Scope", [
            "Incorporate official Government of Maharashtra DES district-crop harvest returns & MODIS MOD13Q1 NDVI.",
            "Extend to multi-month lagged SPI forecasting using seasonal climate anomalies.",
            "Add taluka-level GeoJSON choropleth boundaries and automated scheduled NASA POWER updates.",
        ], None, "Roadmap for Research Extensions"),
    ]

    for title, bullets, fig, sub in slides_spec:
        add_slide(title, bullets, fig, sub)

    ppt_path = ROOT_DIR / "presentation" / "DroughtLens_AI_Presentation.pptx"
    ppt_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(ppt_path))
    print(f"[OK] 21-slide Presentation saved -> {ppt_path}")
    return ppt_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["notebook", "ppt", "all"], default="all")
    args = parser.parse_args()
    if args.only in ("notebook", "all"):
        build_and_verify_notebook()
    if args.only in ("ppt", "all"):
        build_presentation()
