"""
Phase 10 (Unit 5): Association Rule Mining Engine (Apriori, FP-Growth, ECLAT).
Mines co-occurring meteorological & soil stress patterns on real NASA POWER
climate transactions (660 district-month records), filters trivial same-dimension
rules, compares Apriori vs FP-Growth vs ECLAT runtime/memory/itemsets,
and visualizes an FP-Tree.
"""

import json
import sys
import time
import tracemalloc
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Dict, List, Set, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    FIGURES_DIR,
    MIN_CONFIDENCE,
    MIN_LIFT,
    MIN_SUPPORT,
    TABLES_DIR,
)
from src.association.educational_demos import (
    demo_additional_techniques,
    demo_apriori_step_by_step,
    demo_eclat_tidsets,
)


def build_climate_transactions(df: pd.DataFrame) -> tuple[List[List[str]], dict]:
    """
    Discretize real monthly climate variables into categorical items using
    explicit dataset tertiles (p33 / p67). Documented as analytical thresholds,
    NOT official meteorological standards.
    """
    cuts = {}
    for col in ["Rainfall_mm", "Temperature_C", "Humidity_pct", "Soil_Moisture_pct", "Solar_Radiation_MJ_m2_day"]:
        cuts[col] = {
            "p33": round(float(np.percentile(df[col], 33.33)), 2),
            "p67": round(float(np.percentile(df[col], 66.67)), 2),
        }

    transactions: List[List[str]] = []
    for _, r in df.iterrows():
        items = []
        # Rainfall
        if r["Rainfall_mm"] <= cuts["Rainfall_mm"]["p33"]:
            items.append("Rainfall_Low")
        elif r["Rainfall_mm"] >= cuts["Rainfall_mm"]["p67"]:
            items.append("Rainfall_High")
        else:
            items.append("Rainfall_Moderate")

        # Temperature
        if r["Temperature_C"] >= cuts["Temperature_C"]["p67"]:
            items.append("Temperature_High")
        elif r["Temperature_C"] <= cuts["Temperature_C"]["p33"]:
            items.append("Temperature_Low")

        # Humidity
        if r["Humidity_pct"] <= cuts["Humidity_pct"]["p33"]:
            items.append("Humidity_Low")
        elif r["Humidity_pct"] >= cuts["Humidity_pct"]["p67"]:
            items.append("Humidity_High")

        # Soil Moisture
        if r["Soil_Moisture_pct"] <= cuts["Soil_Moisture_pct"]["p33"]:
            items.append("Soil_Moisture_Low")
        elif r["Soil_Moisture_pct"] >= cuts["Soil_Moisture_pct"]["p67"]:
            items.append("Soil_Moisture_High")

        # Solar Radiation
        if r["Solar_Radiation_MJ_m2_day"] >= cuts["Solar_Radiation_MJ_m2_day"]["p67"]:
            items.append("Solar_High")

        # Season & Drought Severity
        items.append(f"Season_{r['Season']}")
        items.append(f"Drought_{r['Drought_Severity_Label']}")
        transactions.append(sorted(set(items)))

    return transactions, cuts


def run_eclat(transactions: List[List[str]], min_support: float) -> pd.DataFrame:
    """Pure Python vertical TID-set ECLAT implementation matching mlxtend output schema."""
    n_tx = len(transactions)
    min_count = max(1, int(np.ceil(min_support * n_tx)))

    tid_sets: Dict[str, Set[int]] = defaultdict(set)
    for tid, items in enumerate(transactions):
        for it in items:
            tid_sets[it].add(tid)

    freq_1 = [(it, tids) for it, tids in sorted(tid_sets.items()) if len(tids) >= min_count]
    results: List[Tuple[float, frozenset]] = []

    def dfs(prefix: List[str], candidates: List[Tuple[str, Set[int]]]):
        for idx, (item, tids) in enumerate(candidates):
            new_set = prefix + [item]
            results.append((len(tids) / n_tx, frozenset(new_set)))
            next_cands = []
            for j in range(idx + 1, len(candidates)):
                other_item, other_tids = candidates[j]
                inter = tids & other_tids
                if len(inter) >= min_count:
                    next_cands.append((other_item, inter))
            if next_cands:
                dfs(new_set, next_cands)

    dfs([], freq_1)
    return pd.DataFrame(results, columns=["support", "itemsets"])


def _item_group(item: str) -> str:
    return item.split("_")[0]


def _extract_meaningful_rules(freq_df: pd.DataFrame, min_conf: float, min_lift: float, n_tx: int) -> list[dict]:
    """Generate association rules and remove trivial same-feature or empty rules."""
    if freq_df.empty:
        return []
    rules = association_rules(freq_df, metric="confidence", min_threshold=min_conf)
    if rules.empty:
        return []
    rules = rules[rules["lift"] >= min_lift].copy()

    cleaned = []
    for _, row in rules.iterrows():
        ant = sorted(list(row["antecedents"]))
        con = sorted(list(row["consequents"]))
        # Prevent trivial rules involving attributes from the exact same underlying variable
        ant_groups = {_item_group(i) for i in ant}
        con_groups = {_item_group(i) for i in con}
        if ant_groups & con_groups:
            continue
        supp = float(row["support"])
        conf = float(row["confidence"])
        lift = float(row["lift"])
        cleaned.append(
            {
                "antecedent": ant,
                "consequent": con,
                "support_count": int(round(supp * n_tx)),
                "support": round(supp, 4),
                "confidence": round(conf, 4),
                "lift": round(lift, 4),
                "interpretation": f"When {' & '.join(ant)} co-occur, {' & '.join(con)} appears in {conf*100:.1f}% of cases (Lift={lift:.2f}x baseline).",
            }
        )
    cleaned.sort(key=lambda r: (r["lift"], r["confidence"], r["support"]), reverse=True)
    return cleaned


def build_fp_tree_visualization(transactions: List[List[str]], min_support: float) -> dict:
    """Build FP-tree structure on top frequent items and render a clean visual tree diagram."""
    n_tx = len(transactions)
    min_cnt = int(np.ceil(min_support * n_tx))
    counts = defaultdict(int)
    for tx in transactions:
        for it in tx:
            counts[it] += 1

    freq_items = {k: v for k, v in counts.items() if v >= min_cnt}
    ordered_header = sorted(freq_items.items(), key=lambda x: (-x[1], x[0]))
    rank = {k: idx for idx, (k, _) in enumerate(ordered_header)}

    # Build lightweight tree for top 6 frequent items so diagram stays readable
    top_items = {k for k, _ in ordered_header[:6]}
    tree_nodes = {"root": {"name": "Root", "count": n_tx, "children": {}}}

    for tx in transactions:
        filtered = sorted([it for it in tx if it in top_items], key=lambda x: rank[x])
        curr = tree_nodes["root"]
        for it in filtered:
            if it not in curr["children"]:
                curr["children"][it] = {"name": it, "count": 0, "children": {}}
            curr["children"][it]["count"] += 1
            curr = curr["children"][it]

    # Plot top branches of FP-Tree
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.axis("off")

    def draw_node(node: dict, x: float, y: float, dx: float, depth: int):
        if depth > 3:
            return
        label = f"{node['name']}\n({node['count']})"
        bbox = dict(boxstyle="round,pad=0.35", facecolor="#174D3C" if depth == 0 else "#E8F0EC", edgecolor="#174D3C")
        tcolor = "white" if depth == 0 else "#172B24"
        ax.text(x, y, label, ha="center", va="center", fontsize=8.5, fontweight="bold", color=tcolor, bbox=bbox)
        children = sorted(node["children"].values(), key=lambda c: -c["count"])[:3]
        if not children:
            return
        total_w = dx * (len(children) - 1)
        start_x = x - total_w / 2.0
        for idx, ch in enumerate(children):
            cx = start_x + idx * dx
            cy = y - 1.0
            ax.plot([x, cx], [y - 0.18, cy + 0.18], color="#789C85", linewidth=1.4)
            draw_node(ch, cx, cy, dx / 2.3, depth + 1)

    draw_node(tree_nodes["root"], 0.0, 3.2, 4.5, 0)
    ax.set_xlim(-7.5, 7.5)
    ax.set_ylim(-0.5, 3.8)
    ax.set_title("FP-Tree Top Frequent Climate Branches (NASA POWER Transactions)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "association_fp_tree.png", dpi=150)
    plt.close(fig)

    return {
        "header_table": [{"item": k, "support_count": v, "support": round(v / n_tx, 4)} for k, v in ordered_header],
        "tree_top_branches": tree_nodes["root"],
    }


def mine_with_thresholds(min_support: float = MIN_SUPPORT, min_confidence: float = MIN_CONFIDENCE, min_lift: float = MIN_LIFT) -> dict:
    """Run Apriori, FP-Growth, and ECLAT identically with user-adjustable thresholds."""
    df = pd.read_csv(CLIMATE_PROCESSED_FILE)
    transactions, cuts = build_climate_transactions(df)
    n_tx = len(transactions)

    te = TransactionEncoder()
    te_ary = te.fit(transactions).transform(transactions)
    one_hot = pd.DataFrame(te_ary, columns=te.columns_)

    benchmarks = []

    # 1. Apriori
    tracemalloc.start()
    t0 = time.perf_counter()
    freq_ap = apriori(one_hot, min_support=min_support, use_colnames=True)
    t_ap = (time.perf_counter() - t0) * 1000.0
    _, peak_ap = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rules_ap = _extract_meaningful_rules(freq_ap, min_confidence, min_lift, n_tx)
    benchmarks.append({
        "algorithm": "Apriori",
        "execution_time_ms": round(t_ap, 3),
        "peak_memory_kb": round(peak_ap / 1024.0, 2),
        "frequent_itemset_count": int(len(freq_ap)),
        "rule_count": int(len(rules_ap)),
    })

    # 2. FP-Growth
    tracemalloc.start()
    t0 = time.perf_counter()
    freq_fp = fpgrowth(one_hot, min_support=min_support, use_colnames=True)
    t_fp = (time.perf_counter() - t0) * 1000.0
    _, peak_fp = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rules_fp = _extract_meaningful_rules(freq_fp, min_confidence, min_lift, n_tx)
    benchmarks.append({
        "algorithm": "FP-Growth",
        "execution_time_ms": round(t_fp, 3),
        "peak_memory_kb": round(peak_fp / 1024.0, 2),
        "frequent_itemset_count": int(len(freq_fp)),
        "rule_count": int(len(rules_fp)),
    })

    # 3. ECLAT
    tracemalloc.start()
    t0 = time.perf_counter()
    freq_ec = run_eclat(transactions, min_support=min_support)
    t_ec = (time.perf_counter() - t0) * 1000.0
    _, peak_ec = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rules_ec = _extract_meaningful_rules(freq_ec, min_confidence, min_lift, n_tx)
    benchmarks.append({
        "algorithm": "ECLAT",
        "execution_time_ms": round(t_ec, 3),
        "peak_memory_kb": round(peak_ec / 1024.0, 2),
        "frequent_itemset_count": int(len(freq_ec)),
        "rule_count": int(len(rules_ec)),
    })

    # Itemsets formatted nicely
    freq_sorted = freq_fp.sort_values("support", ascending=False).head(30)
    top_itemsets = [
        {
            "itemset": sorted(list(r["itemsets"])),
            "length": len(r["itemsets"]),
            "support_count": int(round(float(r["support"]) * n_tx)),
            "support": round(float(r["support"]), 4),
        }
        for _, r in freq_sorted.iterrows()
    ]

    return {
        "disclaimer": "Discretization thresholds are dataset-derived percentiles (p33/p67), NOT official agricultural thresholds. Association rules show co-occurrence, NOT causation.",
        "total_transactions": n_tx,
        "thresholds": {"min_support": min_support, "min_confidence": min_confidence, "min_lift": min_lift},
        "discretization_cuts": cuts,
        "algorithm_comparison": benchmarks,
        "frequent_itemsets": top_itemsets,
        "rules": rules_fp[:60],
        "sample_transactions": transactions[:10],
    }


def run_association_pipeline() -> dict:
    """Run full Phase 10 association mining + educational demos + FP-tree export."""
    res = mine_with_thresholds(MIN_SUPPORT, MIN_CONFIDENCE, MIN_LIFT)
    df = pd.read_csv(CLIMATE_PROCESSED_FILE)
    txs, _ = build_climate_transactions(df)
    res["fp_tree"] = build_fp_tree_visualization(txs, MIN_SUPPORT)
    res["educational_demos"] = {
        "apriori_step_by_step": demo_apriori_step_by_step(),
        "eclat_tidsets": demo_eclat_tidsets(),
        "additional_techniques": demo_additional_techniques(),
    }

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLES_DIR / "association_results.json", "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(f"[OK] Association Rule Mining complete: {len(res['rules'])} rules extracted across 3 algorithms.")
    return res


if __name__ == "__main__":
    run_association_pipeline()
