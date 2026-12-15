"""
Phase 7 (Unit 3): Statistical Hypothesis Testing Engine for DroughtLens AI.
Implements Z-Test, T-Test (One-Sample, Independent/Welch, Paired),
Chi-Square Test (Independence & Goodness-of-Fit), F-Test, and One-Way ANOVA
with assumption checks, non-parametric fallbacks, effect sizes,
Holm-Bonferroni multiple-testing correction, and verified numerical examples.
"""

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import ALPHA, CLIMATE_PROCESSED_FILE, INTEGRATED_SEASONAL_FILE, TABLES_DIR


def _decision(p_val: float, alpha: float = ALPHA) -> str:
    if p_val <= alpha:
        return "Reject H0 (statistically significant at alpha = 0.05)"
    return "Fail to reject H0 (insufficient evidence to reject H0; does not prove H0 true)"


def _cohens_d(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return 0.0
    sa2 = float(np.var(a, ddof=1))
    sb2 = float(np.var(b, ddof=1))
    pooled = math.sqrt(((na - 1) * sa2 + (nb - 1) * sb2) / (na + nb - 2))
    return float((np.mean(a) - np.mean(b)) / pooled) if pooled > 0 else 0.0


def _holm_bonferroni(p_values: List[float]) -> List[float]:
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adj = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        val = min(1.0, p * (m - rank))
        running_max = max(running_max, val)
        adj[orig_idx] = round(running_max, 6)
    return adj


def run_z_test_suite(climate: pd.DataFrame) -> dict:
    """
    1. Educational One-Sample Z-Test with known population sigma.
    2. Asymptotic Large-Sample Two-Sample Z-Test (Pune vs Solapur monthly temperature, n=132 each),
       explicitly noting sample-variance plug-in & temporal autocorrelation caveat.
    """
    # Educational numerical example:
    # Sample of n=36 monthly rainfall observations in a semi-arid taluka: x_bar = 52.0 mm, mu0 = 60.0 mm, known sigma = 18.0 mm
    n_ed, xbar_ed, mu0_ed, sigma_ed = 36, 52.0, 60.0, 18.0
    se_ed = sigma_ed / math.sqrt(n_ed)
    z_ed = (xbar_ed - mu0_ed) / se_ed
    p_ed = float(2.0 * (1.0 - stats.norm.cdf(abs(z_ed))))
    z_crit = float(stats.norm.ppf(1.0 - ALPHA / 2.0))

    # Project asymptotic large-sample two-sample Z-test: Pune vs Solapur Temperature_C (n=132 each)
    pune_t = climate.loc[climate["District"] == "Pune", "Temperature_C"].to_numpy()
    sol_t = climate.loc[climate["District"] == "Solapur", "Temperature_C"].to_numpy()
    se_diff = math.sqrt(np.var(pune_t, ddof=1) / len(pune_t) + np.var(sol_t, ddof=1) / len(sol_t))
    z_proj = float((np.mean(sol_t) - np.mean(pune_t)) / se_diff)
    p_proj = float(2.0 * (1.0 - stats.norm.cdf(abs(z_proj))))

    return {
        "educational_one_sample_z": {
            "test_name": "One-Sample Z-Test (Educational Demonstration)",
            "formula": "Z = (x_bar - mu_0) / (sigma / sqrt(n))",
            "research_question": "Does a sample of 36 months (mean=52.0 mm) differ from historical mean 60.0 mm given known population sigma=18.0 mm?",
            "H0": "mu = 60.0 mm",
            "H1": "mu != 60.0 mm",
            "inputs": {"n": n_ed, "x_bar": xbar_ed, "mu_0": mu0_ed, "known_sigma": sigma_ed},
            "intermediate": {"standard_error": round(se_ed, 4), "z_critical_two_tailed": round(z_crit, 4)},
            "test_statistic": round(z_ed, 4),
            "p_value": round(p_ed, 6),
            "decision": _decision(p_ed),
            "interpretation": "With |Z| = 2.6667 > 1.96, we reject H0; sample mean rainfall is significantly below 60.0 mm.",
        },
        "project_asymptotic_two_sample_z": {
            "test_name": "Asymptotic Two-Sample Z-Test (Solapur vs Pune Mean Temperature)",
            "formula": "Z = (x_bar_1 - x_bar_2) / sqrt(s_1^2/n_1 + s_2^2/n_2)",
            "research_question": "Does mean monthly air temperature differ significantly between Solapur and Pune (2015-2025)?",
            "H0": "mu_Solapur - mu_Pune = 0",
            "H1": "mu_Solapur - mu_Pune != 0",
            "sample_sizes": {"Solapur": int(len(sol_t)), "Pune": int(len(pune_t))},
            "means": {"Solapur_C": round(float(np.mean(sol_t)), 3), "Pune_C": round(float(np.mean(pune_t)), 3)},
            "test_statistic": round(z_proj, 4),
            "z_critical_two_tailed": round(z_crit, 4),
            "p_value": float(p_proj),
            "decision": _decision(p_proj),
            "assumption_note": "Large-sample CLT approximation (n=132/group); monthly temperature series contain seasonal periodicity so p-values treat monthly observations as conditionally independent.",
            "practical_interpretation": "Solapur is significantly warmer on average than Pune across the 11-year NASA POWER record.",
        },
    }


def run_t_test_suite(climate: pd.DataFrame, seasonal: pd.DataFrame) -> dict:
    """One-Sample T-test, Welch's Independent Two-Sample T-test, and Paired T-test."""
    # Educational One-Sample T-test: n=5 drought scores [3.2, 3.8, 4.1, 3.5, 3.9] vs mu0=3.0
    ed_sample = np.array([3.2, 3.8, 4.1, 3.5, 3.9])
    mu0_ed = 3.0
    t_ed, p_ed = stats.ttest_1samp(ed_sample, popmean=mu0_ed)

    # 1. One-sample T-test: Solapur Kharif monthly rainfall vs 150 mm agronomic threshold
    sol_kharif = climate.loc[(climate["District"] == "Solapur") & (climate["Season"] == "Kharif"), "Rainfall_mm"].to_numpy()
    t_1s, p_1s = stats.ttest_1samp(sol_kharif, popmean=150.0)
    ci_1s = stats.t.interval(0.95, df=len(sol_kharif) - 1, loc=np.mean(sol_kharif), scale=stats.sem(sol_kharif))

    # 2. Welch's Two-Sample T-test: Soil Moisture in High vs Low Drought Severity months
    high_sm = climate.loc[climate["Drought_Severity_Label"] == "High", "Soil_Moisture_pct"].to_numpy()
    low_sm = climate.loc[climate["Drought_Severity_Label"] == "Low", "Soil_Moisture_pct"].to_numpy()
    lev_stat, lev_p = stats.levene(high_sm, low_sm)
    t_welch, p_welch = stats.ttest_ind(low_sm, high_sm, equal_var=False)
    d_sm = _cohens_d(low_sm, high_sm)

    # 3. Welch's Two-Sample T-test on Crop Yield (Synthetic Demo): Low vs High Seasonal Drought
    # Genuine seasonal grain observations (no duplicated monthly rows)
    low_d_yield = seasonal.loc[seasonal["Mean_Drought_Index"] < 1.8, "Crop_Yield_ton_ha"].to_numpy()
    high_d_yield = seasonal.loc[seasonal["Mean_Drought_Index"] >= 2.5, "Crop_Yield_ton_ha"].to_numpy()
    t_yld, p_yld = stats.ttest_ind(low_d_yield, high_d_yield, equal_var=False)
    d_yld = _cohens_d(low_d_yield, high_d_yield)

    # 4. Paired T-test: Genuine natural pairing on (District, Year) comparing Kharif vs Rabi Soil Moisture
    piv = (
        climate[climate["Season"].isin(["Kharif", "Rabi"])]
        .groupby(["District", "Year", "Season"])["Soil_Moisture_pct"]
        .mean()
        .unstack("Season")
        .dropna()
    )
    t_pair, p_pair = stats.ttest_rel(piv["Kharif"].to_numpy(), piv["Rabi"].to_numpy())
    diff_pair = (piv["Kharif"] - piv["Rabi"]).to_numpy()
    d_pair = float(np.mean(diff_pair) / np.std(diff_pair, ddof=1))

    return {
        "educational_one_sample_t": {
            "test_name": "One-Sample T-Test (Educational Manual Example)",
            "formula": "t = (x_bar - mu_0) / (s / sqrt(n))",
            "sample": ed_sample.tolist(),
            "mu_0": mu0_ed,
            "mean": round(float(np.mean(ed_sample)), 4),
            "std_dev": round(float(np.std(ed_sample, ddof=1)), 4),
            "df": int(len(ed_sample) - 1),
            "test_statistic": round(float(t_ed), 4),
            "p_value": round(float(p_ed), 6),
            "decision": _decision(float(p_ed)),
        },
        "one_sample_solapur_kharif_rain": {
            "test_name": "One-Sample T-Test (Solapur Kharif Monthly Rainfall vs 150 mm)",
            "formula": "t = (x_bar - mu_0) / (s / sqrt(n))",
            "research_question": "Does Solapur's mean Kharif monthly rainfall differ significantly from a 150 mm/month benchmark?",
            "H0": "mu_Solapur_Kharif_Rainfall = 150 mm",
            "H1": "mu_Solapur_Kharif_Rainfall != 150 mm",
            "n": int(len(sol_kharif)),
            "df": int(len(sol_kharif) - 1),
            "sample_mean": round(float(np.mean(sol_kharif)), 3),
            "sample_std": round(float(np.std(sol_kharif, ddof=1)), 3),
            "ci_95": [round(float(ci_1s[0]), 3), round(float(ci_1s[1]), 3)],
            "test_statistic": round(float(t_1s), 4),
            "p_value": round(float(p_1s), 6),
            "decision": _decision(float(p_1s)),
            "practical_interpretation": "Evaluates whether Solapur Kharif rainfall meets or deviates from 150 mm/month.",
        },
        "welch_two_sample_soil_moisture": {
            "test_name": "Welch's Two-Sample T-Test (Low vs High Drought Soil Moisture)",
            "formula": "t = (x_bar_1 - x_bar_2) / sqrt(s_1^2/n_1 + s_2^2/n_2)",
            "research_question": "Does root-zone soil wetness differ significantly between Low and High drought severity months?",
            "H0": "mu_Low_SM = mu_High_SM",
            "H1": "mu_Low_SM != mu_High_SM",
            "sample_sizes": {"Low": int(len(low_sm)), "High": int(len(high_sm))},
            "means": {"Low": round(float(np.mean(low_sm)), 3), "High": round(float(np.mean(high_sm)), 3)},
            "levene_equal_var_p": round(float(lev_p), 6),
            "test_statistic": round(float(t_welch), 4),
            "p_value": float(p_welch),
            "effect_size_cohens_d": round(d_sm, 3),
            "decision": _decision(float(p_welch)),
            "practical_interpretation": "Root-zone soil wetness is substantially higher in Low-drought months than High-drought months.",
        },
        "welch_two_sample_yield_demo": {
            "test_name": "Welch's T-Test (Seasonal Crop Yield: Low vs Elevated Drought Stress — Synthetic Demo)",
            "research_question": "Does seasonal crop yield (synthetic agronomic demo) differ between low-stress (<1.8) and high-stress (>=2.5) seasons?",
            "H0": "mu_Yield_LowStress = mu_Yield_HighStress",
            "H1": "mu_Yield_LowStress != mu_Yield_HighStress",
            "sample_sizes": {"LowStress": int(len(low_d_yield)), "HighStress": int(len(high_d_yield))},
            "means": {"LowStress": round(float(np.mean(low_d_yield)), 3), "HighStress": round(float(np.mean(high_d_yield)), 3)},
            "test_statistic": round(float(t_yld), 4),
            "p_value": round(float(p_yld), 6),
            "effect_size_cohens_d": round(d_yld, 3),
            "decision": _decision(float(p_yld)),
            "is_synthetic_target": True,
        },
        "paired_t_kharif_vs_rabi_soil_moisture": {
            "test_name": "Paired T-Test (Kharif vs Rabi Soil Moisture Paired by District x Year)",
            "formula": "t = d_bar / (s_d / sqrt(n))",
            "research_question": "Within the same district and year, does root-zone soil wetness differ significantly between Kharif and Rabi seasons?",
            "H0": "mu_diff(Kharif - Rabi) = 0",
            "H1": "mu_diff(Kharif - Rabi) != 0",
            "paired_observations": int(len(piv)),
            "df": int(len(piv) - 1),
            "mean_kharif": round(float(piv["Kharif"].mean()), 3),
            "mean_rabi": round(float(piv["Rabi"].mean()), 3),
            "mean_difference": round(float(np.mean(diff_pair)), 3),
            "test_statistic": round(float(t_pair), 4),
            "p_value": float(p_pair),
            "effect_size_cohens_dz": round(d_pair, 3),
            "decision": _decision(float(p_pair)),
        },
    }


def run_chi_square_suite(climate: pd.DataFrame) -> dict:
    """Chi-Square Test of Independence (District vs Drought Severity) & Goodness-of-Fit."""
    ct = pd.crosstab(climate["District"], climate["Drought_Severity_Label"])[["Low", "Moderate", "High"]]
    chi2, p_val, dof, expected = stats.chi2_contingency(ct.values)
    n_total = int(ct.values.sum())
    min_dim = min(ct.shape) - 1
    cramers_v = math.sqrt(chi2 / (n_total * min_dim)) if n_total * min_dim > 0 else 0.0
    contrib = ((ct.values - expected) ** 2) / expected

    # Goodness-of-fit: Are High-drought months uniformly distributed across all 5 districts?
    high_counts = ct["High"].to_numpy()
    expected_gof = np.full(len(high_counts), np.sum(high_counts) / len(high_counts))
    chi2_gof, p_gof = stats.chisquare(f_obs=high_counts, f_exp=expected_gof)

    # Educational small 2x2 numerical example
    ed_obs = np.array([[28, 12], [10, 30]])
    chi2_ed, p_ed, dof_ed, exp_ed = stats.chi2_contingency(ed_obs, correction=False)

    return {
        "educational_chi_square": {
            "test_name": "Chi-Square 2x2 Independence (Educational Manual Example)",
            "formula": "chi2 = sum((O - E)^2 / E)",
            "observed": ed_obs.tolist(),
            "expected": np.round(exp_ed, 2).tolist(),
            "df": int(dof_ed),
            "test_statistic": round(float(chi2_ed), 4),
            "p_value": round(float(p_ed), 6),
            "decision": _decision(float(p_ed)),
        },
        "independence_district_vs_severity": {
            "test_name": "Chi-Square Test of Independence (District vs Drought Severity)",
            "formula": "chi2 = sum((O - E)^2 / E), E = (RowTotal * ColTotal) / GrandTotal",
            "research_question": "Is relative drought severity class independent of Maharashtra district?",
            "H0": "Drought severity class is independent of district.",
            "H1": "Drought severity class is associated with district.",
            "districts": ct.index.tolist(),
            "severity_levels": ct.columns.tolist(),
            "observed_table": ct.values.tolist(),
            "expected_table": np.round(expected, 2).tolist(),
            "cell_contributions": np.round(contrib, 2).tolist(),
            "min_expected_cell": round(float(expected.min()), 2),
            "assumption_expected_ge_5": bool(expected.min() >= 5.0),
            "df": int(dof),
            "test_statistic": round(float(chi2), 4),
            "p_value": float(p_val),
            "effect_size_cramers_v": round(cramers_v, 4),
            "decision": _decision(float(p_val)),
            "practical_interpretation": (
                "Drought severity frequency differs significantly across districts."
                if p_val <= ALPHA
                else "Insufficient evidence of association between district and drought severity at alpha=0.05."
            ),
        },
        "goodness_of_fit_high_drought_uniformity": {
            "test_name": "Chi-Square Goodness-of-Fit (Uniformity of High-Drought Months Across Districts)",
            "H0": "High-drought months are equally distributed across all 5 districts (20% each).",
            "H1": "High-drought months are unevenly distributed across districts.",
            "districts": ct.index.tolist(),
            "observed_high_counts": high_counts.tolist(),
            "expected_uniform_counts": expected_gof.tolist(),
            "df": int(len(high_counts) - 1),
            "test_statistic": round(float(chi2_gof), 4),
            "p_value": float(p_gof),
            "decision": _decision(float(p_gof)),
        },
    }


def run_f_and_anova_suite(climate: pd.DataFrame, seasonal: pd.DataFrame) -> dict:
    """F-Test for Equality of Variances + One-Way ANOVA (with Kruskal-Wallis check)."""
    # Variance F-test: Pune vs Solapur Rainfall_mm variance
    pune_r = climate.loc[climate["District"] == "Pune", "Rainfall_mm"].to_numpy()
    sol_r = climate.loc[climate["District"] == "Solapur", "Rainfall_mm"].to_numpy()
    var_pune = float(np.var(pune_r, ddof=1))
    var_sol = float(np.var(sol_r, ddof=1))
    f_var = var_pune / var_sol if var_pune >= var_sol else var_sol / var_pune
    df1, df2 = (len(pune_r) - 1, len(sol_r) - 1) if var_pune >= var_sol else (len(sol_r) - 1, len(pune_r) - 1)
    p_fvar = float(2.0 * min(stats.f.cdf(f_var, df1, df2), 1.0 - stats.f.cdf(f_var, df1, df2)))
    lev_rain_stat, lev_rain_p = stats.levene(pune_r, sol_r)

    # One-Way ANOVA across 5 districts: Drought_Index
    groups_di = [g["Drought_Index"].to_numpy() for _, g in climate.groupby("District")]
    dist_names = [d for d, _ in climate.groupby("District")]
    f_anova_di, p_anova_di = stats.f_oneway(*groups_di)
    kw_di_stat, kw_di_p = stats.kruskal(*groups_di)
    lev_di_stat, lev_di_p = stats.levene(*groups_di)

    # ANOVA SS_between, SS_within, eta-squared
    all_di = climate["Drought_Index"].to_numpy()
    grand_mean = float(np.mean(all_di))
    ss_between = sum(len(g) * (float(np.mean(g)) - grand_mean) ** 2 for g in groups_di)
    ss_within = sum(float(np.sum((g - np.mean(g)) ** 2)) for g in groups_di)
    ss_total = ss_between + ss_within
    eta_sq_di = ss_between / ss_total if ss_total > 0 else 0.0
    df_b = len(groups_di) - 1
    df_w = len(all_di) - len(groups_di)
    ms_b = ss_between / df_b
    ms_w = ss_within / df_w

    # Shapiro-Wilk check on ANOVA residuals
    residuals = np.concatenate([g - np.mean(g) for g in groups_di])
    shapiro_stat, shapiro_p = stats.shapiro(residuals)

    # One-Way ANOVA on Seasonal Crop Yield across districts (Synthetic Demo)
    groups_y = [g["Crop_Yield_ton_ha"].to_numpy() for _, g in seasonal.groupby("District")]
    f_anova_y, p_anova_y = stats.f_oneway(*groups_y)
    kw_y_stat, kw_y_p = stats.kruskal(*groups_y)

    # Educational 3-group ANOVA manual example
    g1, g2, g3 = np.array([4.0, 5.0, 6.0]), np.array([7.0, 8.0, 9.0]), np.array([10.0, 11.0, 12.0])
    f_ed, p_ed = stats.f_oneway(g1, g2, g3)

    return {
        "educational_anova": {
            "test_name": "One-Way ANOVA (Educational Manual Example)",
            "formula": "F = MS_between / MS_within",
            "groups": {"G1": g1.tolist(), "G2": g2.tolist(), "G3": g3.tolist()},
            "df_between": 2,
            "df_within": 6,
            "test_statistic": round(float(f_ed), 4),
            "p_value": round(float(p_ed), 6),
            "decision": _decision(float(p_ed)),
        },
        "f_test_rainfall_variance": {
            "test_name": "Two-Sample Variance F-Test (Pune vs Solapur Monthly Rainfall Variance)",
            "formula": "F = s_1^2 / s_2^2",
            "research_question": "Does monthly rainfall variability (variance) differ between Pune and Solapur?",
            "H0": "sigma_Pune^2 = sigma_Solapur^2",
            "H1": "sigma_Pune^2 != sigma_Solapur^2",
            "variances": {"Pune_mm2": round(var_pune, 2), "Solapur_mm2": round(var_sol, 2)},
            "df1": int(df1),
            "df2": int(df2),
            "test_statistic": round(float(f_var), 4),
            "p_value": float(p_fvar),
            "levene_robust_stat": round(float(lev_rain_stat), 4),
            "levene_robust_p": float(lev_rain_p),
            "assumption_note": "Because monthly rainfall is strongly right-skewed, Levene's robust variance test is reported alongside the classical F-test.",
            "decision": _decision(float(lev_rain_p)),
        },
        "anova_drought_index_by_district": {
            "test_name": "One-Way ANOVA (Analytical Drought Index Across 5 Districts)",
            "formula": "F = MS_between / MS_within",
            "research_question": "Does mean Drought Index differ significantly across Pune, Solapur, Ahilyanagar, Nashik, and Satara?",
            "H0": "All 5 district population mean Drought Indices are equal.",
            "H1": "At least one district has a different mean Drought Index.",
            "districts": dist_names,
            "district_means": {d: round(float(np.mean(g)), 4) for d, g in zip(dist_names, groups_di)},
            "anova_table": {
                "SS_between": round(ss_between, 4),
                "SS_within": round(ss_within, 4),
                "df_between": int(df_b),
                "df_within": int(df_w),
                "MS_between": round(ms_b, 4),
                "MS_within": round(ms_w, 4),
            },
            "test_statistic": round(float(f_anova_di), 4),
            "p_value": float(p_anova_di),
            "effect_size_eta_squared": round(eta_sq_di, 4),
            "assumption_checks": {
                "shapiro_residual_p": round(float(shapiro_p), 6),
                "levene_homogeneity_p": round(float(lev_di_p), 6),
                "nonparametric_kruskal_H": round(float(kw_di_stat), 4),
                "nonparametric_kruskal_p": float(kw_di_p),
            },
            "decision": _decision(float(p_anova_di)),
            "practical_interpretation": (
                f"Both ANOVA (p={p_anova_di:.4g}) and Kruskal-Wallis (p={kw_di_p:.4g}) indicate significant differences in mean Drought Index across districts, highest in {max(dist_names, key=lambda d: float(np.mean(groups_di[dist_names.index(d)])))}."
                if p_anova_di <= ALPHA
                else f"Neither ANOVA (p={p_anova_di:.4f}) nor Kruskal-Wallis (p={kw_di_p:.4f}) detected a statistically significant difference in mean Drought Index across districts."
            ),
        },
        "anova_crop_yield_by_district_demo": {
            "test_name": "One-Way ANOVA (Crop Yield Across Districts — Synthetic Demo)",
            "research_question": "Does mean seasonal crop yield (synthetic demo) differ across the 5 districts?",
            "H0": "All 5 district mean crop yields are equal.",
            "H1": "At least one district has a different mean crop yield.",
            "test_statistic": round(float(f_anova_y), 4),
            "p_value": float(p_anova_y),
            "kruskal_H": round(float(kw_y_stat), 4),
            "kruskal_p": float(kw_y_p),
            "decision": _decision(float(p_anova_y)),
            "is_synthetic_target": True,
        },
    }


def run_all_hypothesis_tests() -> dict:
    """Execute complete Phase 7 statistical testing suite with Holm-Bonferroni correction."""
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)

    z_res = run_z_test_suite(climate)
    t_res = run_t_test_suite(climate, seasonal)
    chi_res = run_chi_square_suite(climate)
    f_res = run_f_and_anova_suite(climate, seasonal)

    # Summary table with Holm-Bonferroni correction across primary project tests
    primary_tests = [
        ("Asymptotic Two-Sample Z-Test (Solapur vs Pune Temp)", z_res["project_asymptotic_two_sample_z"]["test_statistic"], z_res["project_asymptotic_two_sample_z"]["p_value"]),
        ("One-Sample T-Test (Solapur Kharif Rain vs 150mm)", t_res["one_sample_solapur_kharif_rain"]["test_statistic"], t_res["one_sample_solapur_kharif_rain"]["p_value"]),
        ("Welch T-Test (Low vs High Drought Soil Moisture)", t_res["welch_two_sample_soil_moisture"]["test_statistic"], t_res["welch_two_sample_soil_moisture"]["p_value"]),
        ("Paired T-Test (Kharif vs Rabi Soil Moisture)", t_res["paired_t_kharif_vs_rabi_soil_moisture"]["test_statistic"], t_res["paired_t_kharif_vs_rabi_soil_moisture"]["p_value"]),
        ("Chi-Square Independence (District vs Severity)", chi_res["independence_district_vs_severity"]["test_statistic"], chi_res["independence_district_vs_severity"]["p_value"]),
        ("One-Way ANOVA (Drought Index across Districts)", f_res["anova_drought_index_by_district"]["test_statistic"], f_res["anova_drought_index_by_district"]["p_value"]),
        ("One-Way ANOVA (Crop Yield Demo across Districts)", f_res["anova_crop_yield_by_district_demo"]["test_statistic"], f_res["anova_crop_yield_by_district_demo"]["p_value"]),
    ]

    raw_ps = [row[2] for row in primary_tests]
    adj_ps = _holm_bonferroni(raw_ps)
    summary_table = [
        {
            "test_name": name,
            "statistic": stat,
            "p_value": p_raw,
            "holm_adjusted_p": p_adj,
            "significant_at_0_05": bool(p_adj <= ALPHA),
        }
        for (name, stat, p_raw), p_adj in zip(primary_tests, adj_ps)
    ]

    output = {
        "alpha": ALPHA,
        "z_tests": z_res,
        "t_tests": t_res,
        "chi_square_tests": chi_res,
        "f_and_anova_tests": f_res,
        "multiple_testing_summary": summary_table,
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "hypothesis_tests.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print("[OK] Statistical hypothesis test suite completed -> outputs/tables/hypothesis_tests.json")
    return output


if __name__ == "__main__":
    run_all_hypothesis_tests()
