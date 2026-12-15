"""
Phase 8 (Unit 4): Correlation Analysis & Multicollinearity Engine.
Implements Pearson r, Spearman rho (with proper tie handling),
p-value significance matrices, VIF multicollinearity diagnostics,
and manually solved numerical examples verified against SciPy.
"""

import json
import math
import sys
from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    FIGURES_DIR,
    INTEGRATED_SEASONAL_FILE,
    TABLES_DIR,
)

CLIMATE_CORR_FEATURES = [
    "Rainfall_mm",
    "Temperature_C",
    "Temp_Max_C",
    "Temp_Min_C",
    "Humidity_pct",
    "Soil_Moisture_pct",
    "Solar_Radiation_MJ_m2_day",
    "Drought_Index",
]


def manual_pearson_spearman_examples() -> dict:
    """Manually solved small examples verified against SciPy."""
    # Example 1: Pearson r (Rainfall vs Drought Severity proxy on 5 points)
    x = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
    y = np.array([4.2, 3.5, 2.8, 2.1, 1.4])
    x_bar, y_bar = float(np.mean(x)), float(np.mean(y))
    dx, dy = x - x_bar, y - y_bar
    prod = dx * dy
    dx2, dy2 = dx ** 2, dy ** 2
    r_manual = float(np.sum(prod) / math.sqrt(np.sum(dx2) * np.sum(dy2)))
    r_scipy, p_scipy = stats.pearsonr(x, y)

    # Example 2: Spearman rho (untied + tied rank handling verification)
    sx = np.array([12, 25, 18, 40, 30])
    sy = np.array([3.8, 2.5, 3.1, 1.4, 2.0])
    rx = stats.rankdata(sx, method="average")
    ry = stats.rankdata(sy, method="average")
    d = rx - ry
    d2 = d ** 2
    n = len(sx)
    rho_manual = 1.0 - (6.0 * float(np.sum(d2))) / (n * (n ** 2 - 1))
    rho_scipy, sp_p = stats.spearmanr(sx, sy)

    # Tied ranks example
    tx = np.array([10, 20, 20, 35, 50])
    ty = np.array([4.5, 3.2, 3.8, 2.1, 1.5])
    trx = stats.rankdata(tx, method="average")
    try_ = stats.rankdata(ty, method="average")
    rho_tied_scipy, _ = stats.spearmanr(tx, ty)

    return {
        "pearson_manual_demo": {
            "x": x.tolist(),
            "y": y.tolist(),
            "x_mean": x_bar,
            "y_mean": y_bar,
            "dx": dx.tolist(),
            "dy": dy.tolist(),
            "dx_dy_product": prod.tolist(),
            "sum_dx2": float(np.sum(dx2)),
            "sum_dy2": float(np.sum(dy2)),
            "r_manual": round(r_manual, 6),
            "r_scipy": round(float(r_scipy), 6),
            "p_value": round(float(p_scipy), 8),
        },
        "spearman_manual_demo": {
            "x": sx.tolist(),
            "y": sy.tolist(),
            "rank_x": rx.tolist(),
            "rank_y": ry.tolist(),
            "d": d.tolist(),
            "d_squared": d2.tolist(),
            "sum_d_squared": float(np.sum(d2)),
            "rho_manual_untied": round(rho_manual, 6),
            "rho_scipy": round(float(rho_scipy), 6),
            "p_value": round(float(sp_p), 6),
        },
        "spearman_tied_ranks_demo": {
            "x": tx.tolist(),
            "y": ty.tolist(),
            "average_rank_x": trx.tolist(),
            "average_rank_y": try_.tolist(),
            "rho_scipy_tie_corrected": round(float(rho_tied_scipy), 6),
        },
    }


def _corr_with_pvalues(df: pd.DataFrame, cols: List[str], method: str) -> tuple[dict, dict, list]:
    """Compute correlation matrix, p-value matrix, and sorted pair comparisons."""
    n = len(cols)
    mat = np.zeros((n, n))
    pmat = np.zeros((n, n))
    pairs = []

    for i in range(n):
        for j in range(n):
            if i == j:
                mat[i, j] = 1.0
                pmat[i, j] = 0.0
            else:
                a = df[cols[i]].to_numpy()
                b = df[cols[j]].to_numpy()
                if method == "pearson":
                    r, p = stats.pearsonr(a, b)
                else:
                    r, p = stats.spearmanr(a, b)
                mat[i, j] = round(float(r), 4)
                pmat[i, j] = float(p)
                if i < j:
                    pairs.append(
                        {
                            "feature_1": cols[i],
                            "feature_2": cols[j],
                            "coefficient": round(float(r), 4),
                            "p_value": float(p),
                            "significant_at_0_05": bool(p <= 0.05),
                            "strength": (
                                "Very Strong" if abs(r) >= 0.8 else
                                "Strong" if abs(r) >= 0.6 else
                                "Moderate" if abs(r) >= 0.4 else
                                "Weak"
                            ),
                        }
                    )

    pairs.sort(key=lambda d: abs(d["coefficient"]), reverse=True)
    return (
        pd.DataFrame(mat, index=cols, columns=cols).to_dict(),
        pd.DataFrame(pmat, index=cols, columns=cols).to_dict(),
        pairs,
    )


def compute_vif(df: pd.DataFrame, feature_cols: List[str]) -> list[dict]:
    """Compute Variance Inflation Factor (VIF) to detect multicollinearity."""
    X = df[feature_cols].dropna().to_numpy(dtype=float)
    X_with_const = np.column_stack([np.ones(len(X)), X])
    vif_rows = []
    for idx, col in enumerate(feature_cols):
        vif_val = float(variance_inflation_factor(X_with_const, idx + 1))
        vif_rows.append(
            {
                "feature": col,
                "vif": round(vif_val, 3),
                "multicollinearity_flag": "High (VIF >= 10)" if vif_val >= 10 else ("Moderate (5 <= VIF < 10)" if vif_val >= 5 else "Low (VIF < 5)"),
            }
        )
    return sorted(vif_rows, key=lambda r: r["vif"], reverse=True)


def run_correlation_analysis() -> dict:
    """Run full Pearson, Spearman, seasonal yield correlation, and VIF analysis."""
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)

    p_mat, p_pvals, p_pairs = _corr_with_pvalues(climate, CLIMATE_CORR_FEATURES, "pearson")
    s_mat, s_pvals, s_pairs = _corr_with_pvalues(climate, CLIMATE_CORR_FEATURES, "spearman")

    # Build combined Pearson vs Spearman comparison table
    s_lookup = {(r["feature_1"], r["feature_2"]): r["coefficient"] for r in s_pairs}
    comparison = []
    for r in p_pairs:
        sp_coef = s_lookup[(r["feature_1"], r["feature_2"])]
        comparison.append(
            {
                "feature_1": r["feature_1"],
                "feature_2": r["feature_2"],
                "pearson_r": r["coefficient"],
                "spearman_rho": sp_coef,
                "diff_abs": round(abs(r["coefficient"] - sp_coef), 4),
                "pearson_p_value": r["p_value"],
                "strength": r["strength"],
            }
        )

    # Seasonal yield correlations (Synthetic Demo, at compatible seasonal grain)
    seasonal_cols = [
        "Seasonal_Rainfall_mm",
        "Mean_Temperature_C",
        "Mean_Humidity_pct",
        "Mean_Soil_Moisture_pct",
        "Mean_Drought_Index",
        "Synthetic_NDVI_Proxy",
        "Crop_Yield_ton_ha",
    ]
    _, _, seasonal_pearson_pairs = _corr_with_pvalues(seasonal, seasonal_cols, "pearson")

    # VIF on observable non-target climate inputs (full vs reduced non-collinear set)
    full_vif = compute_vif(
        climate,
        ["Rainfall_mm", "Temperature_C", "Temp_Max_C", "Temp_Min_C", "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day"],
    )
    reduced_vif = compute_vif(
        climate,
        ["Rainfall_mm", "Temperature_C", "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day"],
    )

    # Generate Pearson & Spearman side-by-side heatmaps
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    p_df = pd.DataFrame(p_mat).loc[CLIMATE_CORR_FEATURES, CLIMATE_CORR_FEATURES]
    s_df = pd.DataFrame(s_mat).loc[CLIMATE_CORR_FEATURES, CLIMATE_CORR_FEATURES]
    sns.heatmap(p_df, annot=True, fmt=".2f", cmap="RdYlGn", vmin=-1, vmax=1, ax=axes[0])
    axes[0].set_title("Pearson Linear Correlation Matrix (Monthly Climate)", fontsize=11, fontweight="bold")
    sns.heatmap(s_df, annot=True, fmt=".2f", cmap="RdYlGn", vmin=-1, vmax=1, ax=axes[1])
    axes[1].set_title("Spearman Rank Correlation Matrix (Monthly Climate)", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "correlation_pearson_spearman_heatmaps.png", dpi=150)
    plt.close(fig)

    result = {
        "disclaimer": "Correlation measures linear (Pearson) or monotonic (Spearman) statistical association and does NOT imply causation.",
        "features": CLIMATE_CORR_FEATURES,
        "pearson_matrix": p_mat,
        "pearson_pvalues": p_pvals,
        "spearman_matrix": s_mat,
        "spearman_pvalues": s_pvals,
        "comparison_table": comparison,
        "seasonal_yield_correlations_synthetic": [
            r for r in seasonal_pearson_pairs if "Crop_Yield_ton_ha" in (r["feature_1"], r["feature_2"])
        ],
        "vif_full_features": full_vif,
        "vif_reduced_noncollinear": reduced_vif,
        "educational_examples": manual_pearson_spearman_examples(),
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "correlation_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("[OK] Correlation & VIF analysis completed -> outputs/tables/correlation_results.json")
    return result


if __name__ == "__main__":
    run_correlation_analysis()
