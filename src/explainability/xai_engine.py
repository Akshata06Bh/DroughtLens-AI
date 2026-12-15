"""
Phase 13: Explainable AI (XAI) Engine for DroughtLens AI.
Provides:
  1. Global Explanations:
     - Permutation feature importance on unseen Test (2024-2025) for both models
     - Native model importance / linear coefficients & CART decision tree rules
  2. Local Individual Prediction Explanations:
     - Sensitivity perturbation attributions comparing each input feature against
       the district's training-set median baseline.
Explicitly distinguishes feature importance from causal proof.
"""

import json
import sys
from pathlib import Path
from typing import Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    INTEGRATED_SEASONAL_FILE,
    MODELS_DIR,
    RANDOM_SEED,
    TABLES_DIR,
    TEST_START_YEAR,
    TRAIN_END_YEAR,
)
from src.classification.classification_engine import CLF_CAT_FEATURES, CLF_NUM_FEATURES, CLF_TARGET
from src.regression.regression_engine import REG_CAT_FEATURES, REG_NUM_FEATURES, REG_TARGET


def compute_global_xai() -> dict:
    """Compute global permutation importance + coefficients/rules on unseen test sets."""
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)

    clf_pipe = joblib.load(MODELS_DIR / "drought_classifier.joblib")
    reg_pipe = joblib.load(MODELS_DIR / "yield_regressor.joblib")

    # 1. Drought classifier permutation importance on Test (2024-2025)
    c_test = climate[climate["Year"] >= TEST_START_YEAR]
    c_feats = CLF_NUM_FEATURES + CLF_CAT_FEATURES
    perm_clf = permutation_importance(
        clf_pipe, c_test[c_feats], c_test[CLF_TARGET],
        n_repeats=15, random_state=RANDOM_SEED, scoring="f1_macro",
    )
    clf_importance = sorted(
        [
            {
                "feature": f,
                "importance_mean": round(float(m), 4),
                "importance_std": round(float(s), 4),
            }
            for f, m, s in zip(c_feats, perm_clf.importances_mean, perm_clf.importances_std)
        ],
        key=lambda d: d["importance_mean"],
        reverse=True,
    )

    # 2. Yield regressor permutation importance on Test (2024-2025)
    s_test = seasonal[seasonal["Year"] >= TEST_START_YEAR]
    s_feats = REG_NUM_FEATURES + REG_CAT_FEATURES
    perm_reg = permutation_importance(
        reg_pipe, s_test[s_feats], s_test[REG_TARGET],
        n_repeats=15, random_state=RANDOM_SEED, scoring="neg_root_mean_squared_error",
    )
    reg_importance = sorted(
        [
            {
                "feature": f,
                "importance_mean": round(float(m), 4),
                "importance_std": round(float(s), 4),
            }
            for f, m, s in zip(s_feats, perm_reg.importances_mean, perm_reg.importances_std)
        ],
        key=lambda d: d["importance_mean"],
        reverse=True,
    )

    cart_rules = ""
    rules_path = MODELS_DIR / "drought_cart_rules.txt"
    if rules_path.exists():
        cart_rules = rules_path.read_text(encoding="utf-8")

    reg_results = json.loads((TABLES_DIR / "regression_results.json").read_text(encoding="utf-8"))

    xai = {
        "disclaimer": "Global and local feature attributions reflect predictive contribution inside the trained statistical/ML model and do NOT establish physical causation.",
        "drought_classifier_permutation_importance": clf_importance,
        "yield_regressor_permutation_importance": reg_importance,
        "mlr_linear_coefficients": reg_results.get("mlr_coefficients", []),
        "cart_decision_rules": cart_rules,
    }

    with open(TABLES_DIR / "xai_global.json", "w", encoding="utf-8") as f:
        json.dump(xai, f, indent=2)
    print("[OK] Global Explainable AI computed -> outputs/tables/xai_global.json")
    return xai


def explain_drought_prediction(input_dict: Dict) -> dict:
    """Explain an individual drought severity prediction via baseline sensitivity perturbation."""
    clf_pipe = joblib.load(MODELS_DIR / "drought_classifier.joblib")
    climate = pd.read_csv(CLIMATE_PROCESSED_FILE)
    train_df = climate[climate["Year"] <= TRAIN_END_YEAR]

    district = input_dict["District"]
    dist_train = train_df[train_df["District"] == district]
    if dist_train.empty:
        dist_train = train_df

    row_df = pd.DataFrame([input_dict])
    feats = CLF_NUM_FEATURES + CLF_CAT_FEATURES
    pred_label = str(clf_pipe.predict(row_df[feats])[0])
    classes = list(clf_pipe.classes_)
    probs = clf_pipe.predict_proba(row_df[feats])[0]
    prob_map = {c: round(float(p), 4) for c, p in zip(classes, probs)}
    target_idx = classes.index("High") if "High" in classes else classes.index(pred_label)
    p_high = float(probs[target_idx])

    contributions = []
    for col in CLF_NUM_FEATURES:
        baseline_val = float(dist_train[col].median())
        perturbed = row_df.copy()
        perturbed[col] = baseline_val
        p_base = float(clf_pipe.predict_proba(perturbed[feats])[0][target_idx])
        delta_high_prob = p_high - p_base
        contributions.append({
            "feature": col,
            "input_value": round(float(input_dict[col]), 3),
            "district_train_median": round(baseline_val, 3),
            "effect_on_high_drought_prob": round(delta_high_prob, 4),
            "direction": "Increases High-Drought Prob" if delta_high_prob > 0.01 else ("Decreases High-Drought Prob" if delta_high_prob < -0.01 else "Minimal Effect"),
        })
    contributions.sort(key=lambda d: abs(d["effect_on_high_drought_prob"]), reverse=True)

    return {
        "predicted_severity": pred_label,
        "probabilities": prob_map,
        "contributions": contributions,
        "explanation_summary": (
            f"Estimated severity is {pred_label} (P(High)={prob_map.get('High', 0):.1%}). "
            f"Top driving factors relative to {district}'s training median: "
            + ", ".join(f"{c['feature']} ({c['effect_on_high_drought_prob']:+.3f})" for c in contributions[:3])
        ),
    }


def explain_yield_prediction(input_dict: Dict) -> dict:
    """Explain an individual crop yield prediction via baseline sensitivity perturbation."""
    reg_pipe = joblib.load(MODELS_DIR / "yield_regressor.joblib")
    seasonal = pd.read_csv(INTEGRATED_SEASONAL_FILE)
    train_df = seasonal[seasonal["Year"] <= TRAIN_END_YEAR]

    crop_sub = train_df[train_df["Crop_Name"] == input_dict["Crop_Name"]]
    if crop_sub.empty:
        crop_sub = train_df

    row_df = pd.DataFrame([input_dict])
    feats = REG_NUM_FEATURES + REG_CAT_FEATURES
    pred_yield = float(reg_pipe.predict(row_df[feats])[0])

    contributions = []
    for col in REG_NUM_FEATURES:
        baseline_val = float(crop_sub[col].median())
        perturbed = row_df.copy()
        perturbed[col] = baseline_val
        y_base = float(reg_pipe.predict(perturbed[feats])[0])
        delta_yield = pred_yield - y_base
        contributions.append({
            "feature": col,
            "input_value": round(float(input_dict[col]), 3),
            "crop_train_median": round(baseline_val, 3),
            "effect_on_yield_ton_ha": round(delta_yield, 4),
            "direction": "Increases Estimated Yield" if delta_yield > 0.01 else ("Decreases Estimated Yield" if delta_yield < -0.01 else "Minimal Effect"),
        })
    contributions.sort(key=lambda d: abs(d["effect_on_yield_ton_ha"]), reverse=True)

    return {
        "predicted_yield_ton_ha": round(pred_yield, 3),
        "contributions": contributions,
        "is_synthetic_model": True,
        "explanation_summary": (
            f"Estimated {input_dict['Crop_Name']} yield is {pred_yield:.3f} tonnes/ha (synthetic agronomic model). "
            f"Top drivers vs crop median: "
            + ", ".join(f"{c['feature']} ({c['effect_on_yield_ton_ha']:+.3f} t/ha)" for c in contributions[:3])
        ),
    }


if __name__ == "__main__":
    compute_global_xai()
