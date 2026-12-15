"""
Phase 11 & 12 (Unit 6): Drought Severity Classification & Scientific ML Validation.
Implements:
  - Educational exact manual ID3 (Entropy + Information Gain), C4.5 (Gain Ratio),
    and CART (Gini Impurity + Weighted Gini) demonstrations verified in Python.
  - Core Classification Benchmark on Real NASA POWER Monthly Climate (n=660):
      Logistic Regression, KNN, Naive Bayes, CART Decision Tree, Random Forest, Gradient Boosting
  - Mandatory Data Leakage Prevention: Strictly excludes Drought_Index,
    Drought_Severity_Code, and Rainfall_Anomaly_pct from classifier inputs.
  - Chronological split (Train 2015-2022, Val 2023, Unseen Test 2024-2025)
    + District-Grouped Cross-Validation (GroupKFold) to assess geographical generalization.
  - Special attention to High drought severity recall & Macro F1.
"""

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold, StratifiedKFold, cross_val_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    CV_FOLDS,
    FIGURES_DIR,
    MODELS_DIR,
    RANDOM_SEED,
    TABLES_DIR,
    TEST_START_YEAR,
    TRAIN_END_YEAR,
    VAL_YEAR,
)

# STRICTLY LEAKAGE-FREE FEATURES (NO Drought_Index, NO Rainfall_Anomaly_pct!)
CLF_NUM_FEATURES = [
    "Month",
    "Rainfall_mm",
    "Temperature_C",
    "Temp_Max_C",
    "Temp_Min_C",
    "Humidity_pct",
    "Soil_Moisture_pct",
    "Solar_Radiation_MJ_m2_day",
    "Diurnal_Temp_Range_C",
]
CLF_CAT_FEATURES = ["District", "Season"]
CLF_TARGET = "Drought_Severity_Label"
CLASS_ORDER = ["Low", "Moderate", "High"]


def _entropy(labels: List[str]) -> float:
    n = len(labels)
    if n == 0:
        return 0.0
    counts = Counter(labels)
    return -sum((c / n) * math.log2(c / n) for c in counts.values() if c > 0)


def _gini(labels: List[str]) -> float:
    n = len(labels)
    if n == 0:
        return 0.0
    counts = Counter(labels)
    return 1.0 - sum((c / n) ** 2 for c in counts.values())


def educational_tree_calculations() -> dict:
    """
    Small 8-row understandable climate subset demonstrating exact manual calculations for:
      - ID3: Entropy & Information Gain
      - C4.5: Split Information & Gain Ratio
      - CART: Binary Gini, Weighted Gini & Impurity Reduction (verified against sklearn CART)
    """
    toy = pd.DataFrame([
        {"Rain": "Low",  "Soil": "Dry",   "Temp": "Hot",  "Rain_mm": 12, "Severity": "High"},
        {"Rain": "Low",  "Soil": "Dry",   "Temp": "Mild", "Rain_mm": 18, "Severity": "High"},
        {"Rain": "Low",  "Soil": "Moist", "Temp": "Hot",  "Rain_mm": 25, "Severity": "Moderate"},
        {"Rain": "Med",  "Soil": "Dry",   "Temp": "Hot",  "Rain_mm": 45, "Severity": "High"},
        {"Rain": "Med",  "Soil": "Moist", "Temp": "Mild", "Rain_mm": 60, "Severity": "Moderate"},
        {"Rain": "Med",  "Soil": "Moist", "Temp": "Cool", "Rain_mm": 70, "Severity": "Low"},
        {"Rain": "High", "Soil": "Moist", "Temp": "Mild", "Rain_mm": 140,"Severity": "Low"},
        {"Rain": "High", "Soil": "Moist", "Temp": "Cool", "Rain_mm": 180,"Severity": "Low"},
    ])
    y = toy["Severity"].tolist()
    n = len(y)
    parent_ent = _entropy(y)
    parent_gini = _gini(y)

    id3_c45_table = []
    for attr in ["Rain", "Soil", "Temp"]:
        weighted_ent = 0.0
        split_info = 0.0
        branches = []
        for val, grp in toy.groupby(attr):
            sub_y = grp["Severity"].tolist()
            w = len(sub_y) / n
            ent = _entropy(sub_y)
            weighted_ent += w * ent
            split_info -= w * math.log2(w) if w > 0 else 0.0
            branches.append({"value": val, "count": len(sub_y), "class_counts": dict(Counter(sub_y)), "entropy": round(ent, 4)})
        ig = parent_ent - weighted_ent
        gr = ig / split_info if split_info > 0 else 0.0
        id3_c45_table.append({
            "attribute": attr,
            "branches": branches,
            "weighted_child_entropy": round(weighted_ent, 4),
            "information_gain": round(ig, 4),
            "split_information": round(split_info, 4),
            "gain_ratio": round(gr, 4),
        })

    # CART binary split demonstration on Soil == 'Dry' vs 'Moist' and Rain_mm threshold
    cart_candidates = []
    for split_name, mask in [
        ("Soil == Dry", toy["Soil"] == "Dry"),
        ("Rain_mm <= 35.0", toy["Rain_mm"] <= 35.0),
        ("Rain_mm <= 65.0", toy["Rain_mm"] <= 65.0),
    ]:
        left = toy.loc[mask, "Severity"].tolist()
        right = toy.loc[~mask, "Severity"].tolist()
        g_l, g_r = _gini(left), _gini(right)
        wg = (len(left) / n) * g_l + (len(right) / n) * g_r
        cart_candidates.append({
            "split": split_name,
            "left_count": len(left),
            "right_count": len(right),
            "left_gini": round(g_l, 4),
            "right_gini": round(g_r, 4),
            "weighted_gini": round(wg, 4),
            "impurity_reduction": round(parent_gini - wg, 4),
        })
    best_cart = max(cart_candidates, key=lambda c: c["impurity_reduction"])

    # Verify with sklearn CART on Soil_is_Dry + Rain_mm
    X_toy = pd.DataFrame({"Soil_Dry": (toy["Soil"] == "Dry").astype(int), "Rain_mm": toy["Rain_mm"]})
    sk_cart = DecisionTreeClassifier(criterion="gini", max_depth=1, random_state=RANDOM_SEED).fit(X_toy, toy["Severity"])
    sk_root_feat = X_toy.columns[sk_cart.tree_.feature[0]]
    sk_root_thresh = round(float(sk_cart.tree_.threshold[0]), 2)

    return {
        "toy_dataset": toy.to_dict(orient="records"),
        "parent_entropy": round(parent_ent, 4),
        "parent_gini": round(parent_gini, 4),
        "id3_c45_attribute_selection": id3_c45_table,
        "id3_best_root": max(id3_c45_table, key=lambda d: d["information_gain"])["attribute"],
        "c45_best_root": max(id3_c45_table, key=lambda d: d["gain_ratio"])["attribute"],
        "cart_binary_splits": cart_candidates,
        "cart_best_split": best_cart["split"],
        "sklearn_cart_verification": f"Root feature={sk_root_feat}, threshold<={sk_root_thresh}",
    }


def _eval_clf(model_pipe: Pipeline, X: pd.DataFrame, y_true: pd.Series) -> dict:
    y_pred = model_pipe.predict(X)
    y_prob = model_pipe.predict_proba(X) if hasattr(model_pipe, "predict_proba") else None

    cm = confusion_matrix(y_true, y_pred, labels=CLASS_ORDER)
    rep = classification_report(y_true, y_pred, labels=CLASS_ORDER, output_dict=True, zero_division=0)

    roc_auc = None
    if y_prob is not None:
        try:
            classes = list(model_pipe.classes_)
            # Align probability columns to CLASS_ORDER
            idx_map = [classes.index(c) for c in CLASS_ORDER]
            y_prob_aligned = y_prob[:, idx_map]
            y_true_idx = np.array([CLASS_ORDER.index(v) for v in y_true])
            roc_auc = round(float(roc_auc_score(y_true_idx, y_prob_aligned, multi_class="ovr", average="macro")), 4)
        except Exception:
            roc_auc = None

    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "high_drought_precision": round(float(rep["High"]["precision"]), 4),
        "high_drought_recall": round(float(rep["High"]["recall"]), 4),
        "high_drought_f1": round(float(rep["High"]["f1-score"]), 4),
        "roc_auc_macro_ovr": roc_auc,
        "confusion_matrix": cm.tolist(),
        "per_class_report": {
            cls: {
                "precision": round(float(rep[cls]["precision"]), 4),
                "recall": round(float(rep[cls]["recall"]), 4),
                "f1_score": round(float(rep[cls]["f1-score"]), 4),
                "support": int(rep[cls]["support"]),
            }
            for cls in CLASS_ORDER
        },
    }


def run_classification_pipeline() -> dict:
    """Train, validate, compare, and persist leakage-free drought severity classifiers."""
    df = pd.read_csv(CLIMATE_PROCESSED_FILE)

    train_df = df[df["Year"] <= TRAIN_END_YEAR].copy()
    val_df = df[df["Year"] == VAL_YEAR].copy()
    test_df = df[df["Year"] >= TEST_START_YEAR].copy()

    features = CLF_NUM_FEATURES + CLF_CAT_FEATURES
    X_train, y_train = train_df[features], train_df[CLF_TARGET]
    X_val, y_val = val_df[features], val_df[CLF_TARGET]
    X_test, y_test = test_df[features], test_df[CLF_TARGET]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), CLF_NUM_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CLF_CAT_FEATURES),
        ]
    )

    # Tune CART max_depth strictly on Validation (2023)
    cart_tuning = []
    for depth in [2, 3, 4, 5, 6, 8]:
        c_pipe = Pipeline([
            ("prep", preprocessor),
            ("clf", DecisionTreeClassifier(criterion="gini", max_depth=depth, min_samples_leaf=4, random_state=RANDOM_SEED)),
        ])
        c_pipe.fit(X_train, y_train)
        val_f1 = float(f1_score(y_val, c_pipe.predict(X_val), average="macro"))
        tr_acc = float(accuracy_score(y_train, c_pipe.predict(X_train)))
        val_acc = float(accuracy_score(y_val, c_pipe.predict(X_val)))
        cart_tuning.append({
            "max_depth": depth,
            "train_accuracy": round(tr_acc, 4),
            "val_accuracy": round(val_acc, 4),
            "val_macro_f1": round(val_f1, 4),
        })
    best_cart_depth = max(cart_tuning, key=lambda d: d["val_macro_f1"])["max_depth"]

    candidates = {
        "Logistic Regression": Pipeline([
            ("prep", preprocessor),
            ("clf", LogisticRegression(max_iter=1500, random_state=RANDOM_SEED)),
        ]),
        "K-Nearest Neighbors (k=7)": Pipeline([
            ("prep", preprocessor),
            ("clf", KNeighborsClassifier(n_neighbors=7)),
        ]),
        "Gaussian Naive Bayes": Pipeline([
            ("prep", preprocessor),
            ("clf", GaussianNB()),
        ]),
        f"CART Decision Tree (depth={best_cart_depth})": Pipeline([
            ("prep", preprocessor),
            ("clf", DecisionTreeClassifier(criterion="gini", max_depth=best_cart_depth, min_samples_leaf=4, random_state=RANDOM_SEED)),
        ]),
        "Random Forest": Pipeline([
            ("prep", preprocessor),
            ("clf", RandomForestClassifier(n_estimators=220, max_depth=8, min_samples_leaf=2, random_state=RANDOM_SEED)),
        ]),
        "Gradient Boosting": Pipeline([
            ("prep", preprocessor),
            ("clf", GradientBoostingClassifier(n_estimators=160, max_depth=3, learning_rate=0.06, random_state=RANDOM_SEED)),
        ]),
    }

    skf = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
    gkf = GroupKFold(n_splits=5)

    comparison = []
    fitted: Dict[str, Pipeline] = {}
    for name, pipe in candidates.items():
        strat_cv_f1 = cross_val_score(pipe, X_train, y_train, cv=skf, scoring="f1_macro")
        dist_cv_f1 = cross_val_score(pipe, X_train, y_train, cv=gkf, groups=train_df["District"], scoring="f1_macro")
        pipe.fit(X_train, y_train)
        fitted[name] = pipe

        tr_m = _eval_clf(pipe, X_train, y_train)
        va_m = _eval_clf(pipe, X_val, y_val)
        te_m = _eval_clf(pipe, X_test, y_test)
        comparison.append({
            "model": name,
            "stratified_cv_macro_f1": round(float(strat_cv_f1.mean()), 4),
            "district_group_cv_macro_f1": round(float(dist_cv_f1.mean()), 4),
            "train_metrics": tr_m,
            "val_metrics": va_m,
            "test_metrics": te_m,
            "overfitting_gap_acc": round(tr_m["accuracy"] - va_m["accuracy"], 4),
        })

    # Select final model strictly on validation (2023) Macro-F1 + High-drought recall tie-breaker
    best_row = max(comparison, key=lambda r: (r["val_metrics"]["macro_f1"], r["val_metrics"]["high_drought_recall"]))
    best_name = best_row["model"]
    best_pipe = fitted[best_name]

    # Save best model & CART tree text rules
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipe, MODELS_DIR / "drought_classifier.joblib")

    cart_name = f"CART Decision Tree (depth={best_cart_depth})"
    cart_pipe = fitted[cart_name]
    feat_names_out = [fn.replace("num__", "").replace("cat__", "") for fn in cart_pipe.named_steps["prep"].get_feature_names_out()]
    tree_rules_txt = export_text(cart_pipe.named_steps["clf"], feature_names=feat_names_out)
    (MODELS_DIR / "drought_cart_rules.txt").write_text(tree_rules_txt, encoding="utf-8")

    # Misclassification inspection on Unseen Test (2024-2025)
    test_preds = best_pipe.predict(X_test)
    misclassified = []
    for (_, row), pred in zip(test_df.iterrows(), test_preds):
        if pred != row[CLF_TARGET]:
            misclassified.append({
                "district": row["District"],
                "year": int(row["Year"]),
                "month": int(row["Month"]),
                "rainfall_mm": float(row["Rainfall_mm"]),
                "soil_moisture_pct": float(row["Soil_Moisture_pct"]),
                "actual": row[CLF_TARGET],
                "predicted": pred,
            })

    # Generate Decision Tree & Confusion Matrix figures
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(16, 8))
    plot_tree(
        cart_pipe.named_steps["clf"],
        feature_names=feat_names_out,
        class_names=sorted(cart_pipe.classes_.tolist()),
        filled=True,
        rounded=True,
        max_depth=3,
        fontsize=8,
        ax=ax,
    )
    ax.set_title("CART Decision Tree Structure (Top 3 Levels, Gini Criterion)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "classification_cart_tree.png", dpi=150)
    plt.close(fig)

    cm_test = np.array(best_row["test_metrics"]["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(6.5, 5))
    sns.heatmap(cm_test, annot=True, fmt="d", cmap="Greens", xticklabels=CLASS_ORDER, yticklabels=CLASS_ORDER, ax=ax)
    ax.set_title(f"Test Confusion Matrix (2024–2025)\n{best_name}", fontsize=11, fontweight="bold")
    ax.set_xlabel("Predicted Severity")
    ax.set_ylabel("Actual Severity")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "classification_confusion_matrix.png", dpi=150)
    plt.close(fig)

    output = {
        "target": CLF_TARGET,
        "class_order": CLASS_ORDER,
        "excluded_leakage_columns": ["Drought_Index", "Drought_Severity_Code", "Rainfall_Anomaly_pct"],
        "input_features": features,
        "split_strategy": {
            "train": f"2015-{TRAIN_END_YEAR} (n={len(train_df)})",
            "validation": f"{VAL_YEAR} (n={len(val_df)})",
            "test": f"{TEST_START_YEAR}-2025 (n={len(test_df)})",
            "group_cv": "5-fold GroupKFold by District on training split",
        },
        "cart_depth_tuning": cart_tuning,
        "selected_model": best_name,
        "selection_justification": (
            f"{best_name} achieved the highest chronological validation (2023) Macro-F1 "
            f"({best_row['val_metrics']['macro_f1']}) with High-severity recall "
            f"({best_row['val_metrics']['high_drought_recall']}) and strong unseen test generalization "
            f"(Test Accuracy={best_row['test_metrics']['accuracy']}, Test Macro-F1={best_row['test_metrics']['macro_f1']})."
        ),
        "model_comparison": comparison,
        "cart_rules_text": tree_rules_txt,
        "misclassified_test_samples": misclassified[:15],
        "misclassified_test_count": len(misclassified),
        "educational_tree_demos": educational_tree_calculations(),
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "classification_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print(f"[OK] Classification suite complete. Best: {best_name} | Test Acc: {best_row['test_metrics']['accuracy']} | High Recall: {best_row['test_metrics']['high_drought_recall']}")
    return output


if __name__ == "__main__":
    run_classification_pipeline()
