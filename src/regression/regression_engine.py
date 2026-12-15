"""
Phase 9 (Unit 4): Regression Analysis & Crop Yield Modelling Engine.
Implements:
  - Simple Linear Regression (with manual slope/intercept numerical verification)
  - Multiple Linear Regression (with coefficients, Adjusted R^2, residual diagnostics)
  - Polynomial Regression (Degree 1, 2, 3 underfitting/overfitting validation comparison)
  - Logistic Regression (Binary High-Drought classification benchmark; NOT yield)
  - Tree & Ensemble Benchmarks (Decision Tree, Random Forest, Gradient Boosting)
Enforces chronological split (Train 2015-2022, Val 2023, Unseen Test 2024-2025),
training-only scaler/encoder fitting via sklearn Pipelines, and zero target leakage
(excludes Production_tonnes & Cultivated_Area_ha).
"""

import json
import math
import sys
from pathlib import Path
from typing import Dict, List

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import KFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler
from sklearn.tree import DecisionTreeRegressor

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    CV_FOLDS,
    FIGURES_DIR,
    INTEGRATED_SEASONAL_FILE,
    MODELS_DIR,
    RANDOM_SEED,
    TABLES_DIR,
    TEST_START_YEAR,
    TRAIN_END_YEAR,
    VAL_YEAR,
)

REG_NUM_FEATURES = [
    "Seasonal_Rainfall_mm",
    "Mean_Temperature_C",
    "Mean_Humidity_pct",
    "Mean_Soil_Moisture_pct",
    "Mean_Solar_Rad_MJ",
    "Synthetic_NDVI_Proxy",
]
REG_CAT_FEATURES = ["District", "Season", "Crop_Name"]
REG_TARGET = "Crop_Yield_ton_ha"


def _reg_metrics(y_true: np.ndarray, y_pred: np.ndarray, n_predictors: int = 1) -> dict:
    n = len(y_true)
    mae = float(mean_absolute_error(y_true, y_pred))
    mse = float(mean_squared_error(y_true, y_pred))
    rmse = math.sqrt(mse)
    r2 = float(r2_score(y_true, y_pred))
    adj_r2 = (
        1.0 - (1.0 - r2) * (n - 1) / (n - n_predictors - 1)
        if n > n_predictors + 1
        else r2
    )
    return {
        "mae": round(mae, 4),
        "mse": round(mse, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "adjusted_r2": round(float(adj_r2), 4),
    }


def manual_slr_example() -> dict:
    """Manual step-by-step Simple Linear Regression verified against scikit-learn."""
    x = np.array([100.0, 200.0, 300.0, 400.0, 500.0])
    y = np.array([0.85, 1.15, 1.35, 1.65, 1.85])
    x_bar, y_bar = float(np.mean(x)), float(np.mean(y))
    dx, dy = x - x_bar, y - y_bar
    b_slope = float(np.sum(dx * dy) / np.sum(dx ** 2))
    a_intercept = y_bar - b_slope * x_bar
    y_hat = a_intercept + b_slope * x
    residuals = y - y_hat

    sk = LinearRegression().fit(x.reshape(-1, 1), y)
    return {
        "x_rainfall_mm": x.tolist(),
        "y_yield_ton_ha": y.tolist(),
        "x_mean": x_bar,
        "y_mean": y_bar,
        "manual_slope_b": round(b_slope, 6),
        "manual_intercept_a": round(a_intercept, 6),
        "sklearn_slope": round(float(sk.coef_[0]), 6),
        "sklearn_intercept": round(float(sk.intercept_), 6),
        "predicted": [round(float(v), 4) for v in y_hat],
        "residuals": [round(float(v), 4) for v in residuals],
        "equation": f"Y = {a_intercept:.4f} + {b_slope:.6f} * X",
    }


def run_regression_suite() -> dict:
    """Train, validate, compare, and persist regression models + logistic binary demo."""
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)

    train_df = seasonal[seasonal["Year"] <= TRAIN_END_YEAR].copy()
    val_df = seasonal[seasonal["Year"] == VAL_YEAR].copy()
    test_df = seasonal[seasonal["Year"] >= TEST_START_YEAR].copy()

    X_train = train_df[REG_NUM_FEATURES + REG_CAT_FEATURES]
    y_train = train_df[REG_TARGET].to_numpy()
    X_val = val_df[REG_NUM_FEATURES + REG_CAT_FEATURES]
    y_val = val_df[REG_TARGET].to_numpy()
    X_test = test_df[REG_NUM_FEATURES + REG_CAT_FEATURES]
    y_test = test_df[REG_TARGET].to_numpy()

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), REG_NUM_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), REG_CAT_FEATURES),
        ]
    )

    # 1. Simple Linear Regression (Rainfall only)
    slr = Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())])
    slr.fit(train_df[["Seasonal_Rainfall_mm"]], y_train)
    slr_raw = LinearRegression().fit(train_df[["Seasonal_Rainfall_mm"]], y_train)
    slr_val = _reg_metrics(y_val, slr.predict(val_df[["Seasonal_Rainfall_mm"]]), 1)
    slr_test = _reg_metrics(y_test, slr.predict(test_df[["Seasonal_Rainfall_mm"]]), 1)

    # 2. Polynomial Regression comparison (Degrees 1, 2, 3 on Seasonal_Rainfall_mm + Mean_Soil_Moisture_pct)
    poly_comparison = []
    poly_feats = ["Seasonal_Rainfall_mm", "Mean_Soil_Moisture_pct", "Mean_Temperature_C"]
    for deg in [1, 2, 3]:
        p_pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("poly", PolynomialFeatures(degree=deg, include_bias=False)),
            ("ridge", Ridge(alpha=1.0)),
        ])
        p_pipe.fit(train_df[poly_feats], y_train)
        tr_m = _reg_metrics(y_train, p_pipe.predict(train_df[poly_feats]), deg * len(poly_feats))
        va_m = _reg_metrics(y_val, p_pipe.predict(val_df[poly_feats]), deg * len(poly_feats))
        poly_comparison.append(
            {
                "degree": deg,
                "train_rmse": tr_m["rmse"],
                "train_r2": tr_m["r2"],
                "val_rmse": va_m["rmse"],
                "val_r2": va_m["r2"],
                "fit_diagnosis": "Underfit" if deg == 1 and va_m["r2"] < 0.25 else ("Good/Balanced" if va_m["rmse"] <= tr_m["rmse"] * 1.35 else "Potential Overfit"),
            }
        )

    # 3. Full-feature regression candidates (Chronological Validation)
    candidates = {
        "Multiple Linear Regression": Pipeline([("prep", preprocessor), ("model", LinearRegression())]),
        "Polynomial (Deg-2 Ridge)": Pipeline([
            ("prep", preprocessor),
            ("poly", PolynomialFeatures(degree=2, include_bias=False)),
            ("model", Ridge(alpha=10.0, random_state=RANDOM_SEED)),
        ]),
        "Decision Tree Regressor": Pipeline([
            ("prep", preprocessor),
            ("model", DecisionTreeRegressor(max_depth=5, min_samples_leaf=4, random_state=RANDOM_SEED)),
        ]),
        "Random Forest Regressor": Pipeline([
            ("prep", preprocessor),
            ("model", RandomForestRegressor(n_estimators=200, max_depth=8, min_samples_leaf=2, random_state=RANDOM_SEED)),
        ]),
        "Gradient Boosting Regressor": Pipeline([
            ("prep", preprocessor),
            ("model", GradientBoostingRegressor(n_estimators=180, max_depth=3, learning_rate=0.06, random_state=RANDOM_SEED)),
        ]),
    }

    kf = KFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
    comparison_rows = [
        {
            "model": "Simple Linear Regression (Rainfall only)",
            "cv_rmse_mean": round(float(-cross_val_score(slr, train_df[["Seasonal_Rainfall_mm"]], y_train, cv=kf, scoring="neg_root_mean_squared_error").mean()), 4),
            "train_metrics": _reg_metrics(y_train, slr.predict(train_df[["Seasonal_Rainfall_mm"]]), 1),
            "val_metrics": slr_val,
            "test_metrics": slr_test,
        }
    ]

    fitted_pipes: Dict[str, Pipeline] = {}
    for name, pipe in candidates.items():
        cv_scores = -cross_val_score(pipe, X_train, y_train, cv=kf, scoring="neg_root_mean_squared_error")
        pipe.fit(X_train, y_train)
        fitted_pipes[name] = pipe
        n_p = pipe.named_steps["prep"].transform(X_train[:1]).shape[1]
        tr_m = _reg_metrics(y_train, pipe.predict(X_train), n_p)
        va_m = _reg_metrics(y_val, pipe.predict(X_val), n_p)
        te_m = _reg_metrics(y_test, pipe.predict(X_test), n_p)
        comparison_rows.append(
            {
                "model": name,
                "cv_rmse_mean": round(float(cv_scores.mean()), 4),
                "cv_rmse_std": round(float(cv_scores.std()), 4),
                "train_metrics": tr_m,
                "val_metrics": va_m,
                "test_metrics": te_m,
            }
        )

    # Select best model strictly by validation (2023) RMSE
    selectable = [r for r in comparison_rows if r["model"] in fitted_pipes]
    best_entry = min(selectable, key=lambda r: r["val_metrics"]["rmse"])
    best_name = best_entry["model"]
    best_pipe = fitted_pipes[best_name]

    # Extract MLR coefficients for interpretability
    mlr_pipe = fitted_pipes["Multiple Linear Regression"]
    mlr_feat_names = mlr_pipe.named_steps["prep"].get_feature_names_out().tolist()
    mlr_coefs = mlr_pipe.named_steps["model"].coef_.tolist()
    mlr_coef_table = [
        {"feature": fn.replace("num__", "").replace("cat__", ""), "coefficient": round(float(c), 4)}
        for fn, c in sorted(zip(mlr_feat_names, mlr_coefs), key=lambda x: abs(x[1]), reverse=True)
    ]

    # Save best yield regression model
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipe, MODELS_DIR / "yield_regressor.joblib")

    # Save actual vs predicted points & residual diagnostics for test set
    y_test_pred = best_pipe.predict(X_test)
    residuals_test = y_test - y_test_pred
    pred_points = [
        {
            "district": row["District"],
            "year": int(row["Year"]),
            "season": row["Season"],
            "crop": row["Crop_Name"],
            "actual_yield": round(float(act), 4),
            "predicted_yield": round(float(prd), 4),
            "residual": round(float(res), 4),
        }
        for (_, row), act, prd, res in zip(test_df.iterrows(), y_test, y_test_pred, residuals_test)
    ]

    # 4. Logistic Regression binary classification demo on Monthly Climate (High Drought vs Non-High)
    # Leakage-free inputs: NO Drought_Index, NO Rainfall_Anomaly_pct
    clf_num = ["Rainfall_mm", "Temperature_C", "Temp_Max_C", "Temp_Min_C", "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day"]
    clf_cat = ["District", "Season"]
    c_train = climate[climate["Year"] <= TRAIN_END_YEAR]
    c_test = climate[climate["Year"] >= TEST_START_YEAR]
    y_bin_tr = (c_train["Drought_Severity_Label"] == "High").astype(int).to_numpy()
    y_bin_te = (c_test["Drought_Severity_Label"] == "High").astype(int).to_numpy()

    log_pipe = Pipeline([
        ("prep", ColumnTransformer([("num", StandardScaler(), clf_num), ("cat", OneHotEncoder(handle_unknown="ignore"), clf_cat)])),
        ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_SEED)),
    ])
    log_pipe.fit(c_train[clf_num + clf_cat], y_bin_tr)
    y_bin_pred = log_pipe.predict(c_test[clf_num + clf_cat])
    y_bin_prob = log_pipe.predict_proba(c_test[clf_num + clf_cat])[:, 1]

    logistic_demo = {
        "task": "Binary Classification: High Drought Severity (1) vs Low/Moderate (0) on Real Monthly Climate",
        "equation": "P(Y=1) = 1 / (1 + e^(-z))",
        "disclaimer": "Logistic Regression is a classification model (probability of High drought), NOT used for continuous crop yield.",
        "test_accuracy": round(float(accuracy_score(y_bin_te, y_bin_pred)), 4),
        "test_precision": round(float(precision_score(y_bin_te, y_bin_pred)), 4),
        "test_recall": round(float(recall_score(y_bin_te, y_bin_pred)), 4),
        "test_f1": round(float(f1_score(y_bin_te, y_bin_pred)), 4),
        "test_roc_auc": round(float(roc_auc_score(y_bin_te, y_bin_prob)), 4),
    }

    # Plots: Actual vs Predicted + Residuals
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].scatter(y_test, y_test_pred, color="#174D3C", alpha=0.8)
    lims = [min(y_test.min(), y_test_pred.min()) - 0.1, max(y_test.max(), y_test_pred.max()) + 0.1]
    axes[0].plot(lims, lims, "r--", linewidth=1.5, label="Ideal y = x")
    axes[0].set_title(f"Unseen Test (2024–2025): Actual vs Predicted Yield\n({best_name})", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Actual Crop Yield (tonnes/ha, Synthetic Demo)")
    axes[0].set_ylabel("Predicted Crop Yield (tonnes/ha)")
    axes[0].legend()

    axes[1].scatter(y_test_pred, residuals_test, color="#D97706", alpha=0.8)
    axes[1].axhline(0, color="#172B24", linestyle="--", linewidth=1.2)
    axes[1].set_title("Test Residual Plot (Actual − Predicted)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Predicted Crop Yield (tonnes/ha)")
    axes[1].set_ylabel("Residual (tonnes/ha)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "regression_actual_vs_predicted_residuals.png", dpi=150)
    plt.close(fig)

    output = {
        "target": REG_TARGET,
        "is_synthetic_target": True,
        "synthetic_disclaimer": "Crop yield targets come from the separately labelled synthetic agronomic demonstration dataset; real-world yield accuracy is not claimed.",
        "split_strategy": {
            "train_years": f"2015-{TRAIN_END_YEAR} (n={len(train_df)})",
            "validation_year": f"{VAL_YEAR} (n={len(val_df)})",
            "test_years": f"{TEST_START_YEAR}-2025 (n={len(test_df)})",
        },
        "excluded_leakage_columns": ["Production_tonnes", "Cultivated_Area_ha", "Mean_Drought_Index", "High_Drought_Months"],
        "selected_model": best_name,
        "selection_criterion": "Lowest chronological Validation (2023) RMSE",
        "slr_equation": f"Crop_Yield = {slr_raw.intercept_:.4f} + {slr_raw.coef_[0]:.6f} * Seasonal_Rainfall_mm",
        "manual_slr_demo": manual_slr_example(),
        "polynomial_degree_comparison": poly_comparison,
        "mlr_coefficients": mlr_coef_table,
        "mlr_intercept": round(float(mlr_pipe.named_steps["model"].intercept_), 4),
        "model_comparison": comparison_rows,
        "test_predictions": pred_points,
        "logistic_regression_binary_demo": logistic_demo,
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "regression_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print(f"[OK] Regression suite completed. Best model: {best_name} | Test RMSE: {best_entry['test_metrics']['rmse']} | Test R2: {best_entry['test_metrics']['r2']}")
    return output


if __name__ == "__main__":
    run_regression_suite()
