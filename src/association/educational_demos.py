"""
Phase 10 (Unit 5): Educational Demonstrations for Additional Association Mining Techniques:
  - Dynamic Itemset Counting (DIC)
  - Sampling Technique
  - Partitioning Technique
  - Hash-Based Technique (DHP-style bucket pruning)
  - Multilevel Association Rules
Isolated from the main production mining pipeline for academic demonstration.
"""

from collections import defaultdict
from itertools import combinations
from typing import Dict, List, Set, Tuple


SAMPLE_TRANSACTIONS: List[Tuple[str, Set[str]]] = [
    ("T1", {"Rain_Low", "Temp_High", "Humidity_Low", "Drought_High"}),
    ("T2", {"Rain_Low", "Soil_Low", "Drought_High"}),
    ("T3", {"Rain_High", "Humidity_High", "Soil_High", "Drought_Low"}),
    ("T4", {"Rain_Low", "Temp_High", "Soil_Low", "Drought_High"}),
    ("T5", {"Rain_Med", "Temp_High", "Humidity_Low"}),
    ("T6", {"Rain_Low", "Temp_High", "Humidity_Low", "Soil_Low", "Drought_High"}),
]


def demo_apriori_step_by_step() -> dict:
    """Explicit C1 -> L1 -> C2 -> L2 -> C3 -> L3 tables on 6 sample transactions (min_sup_count = 3)."""
    n = len(SAMPLE_TRANSACTIONS)
    min_cnt = 3

    c1 = defaultdict(int)
    for _, items in SAMPLE_TRANSACTIONS:
        for it in items:
            c1[(it,)] += 1
    l1 = {k: v for k, v in sorted(c1.items()) if v >= min_cnt}

    l1_items = sorted([k[0] for k in l1])
    c2_keys = list(combinations(l1_items, 2))
    c2 = {}
    for k in c2_keys:
        c2[k] = sum(1 for _, items in SAMPLE_TRANSACTIONS if set(k).issubset(items))
    l2 = {k: v for k, v in c2.items() if v >= min_cnt}

    # Join & Prune for C3
    c3_candidates = set()
    l2_sets = [set(k) for k in l2]
    for i in range(len(l2_sets)):
        for j in range(i + 1, len(l2_sets)):
            union = sorted(l2_sets[i] | l2_sets[j])
            if len(union) == 3:
                # Apriori pruning: every 2-subset must be in L2
                all_sub_freq = all(set(sub) in l2_sets for sub in combinations(union, 2))
                if all_sub_freq:
                    c3_candidates.add(tuple(union))
    c3 = {k: sum(1 for _, items in SAMPLE_TRANSACTIONS if set(k).issubset(items)) for k in sorted(c3_candidates)}
    l3 = {k: v for k, v in c3.items() if v >= min_cnt}

    return {
        "transactions": [{"tid": tid, "items": sorted(items)} for tid, items in SAMPLE_TRANSACTIONS],
        "min_support_count": min_cnt,
        "min_support_pct": round(min_cnt / n, 3),
        "C1": [{"itemset": list(k), "count": v} for k, v in sorted(c1.items())],
        "L1": [{"itemset": list(k), "count": v} for k, v in l1.items()],
        "C2": [{"itemset": list(k), "count": v} for k, v in c2.items()],
        "L2": [{"itemset": list(k), "count": v} for k, v in l2.items()],
        "C3_after_pruning": [{"itemset": list(k), "count": v} for k, v in c3.items()],
        "L3": [{"itemset": list(k), "count": v} for k, v in l3.items()],
        "apriori_property": "Every non-empty subset of a frequent itemset must also be frequent.",
    }


def demo_eclat_tidsets() -> dict:
    """Educational ECLAT vertical TID-set intersection demonstration."""
    tid_map: Dict[str, Set[str]] = defaultdict(set)
    for tid, items in SAMPLE_TRANSACTIONS:
        for it in items:
            tid_map[it].add(tid)

    freq_1 = {k: sorted(v) for k, v in sorted(tid_map.items()) if len(v) >= 3}
    keys = list(freq_1.keys())
    intersections = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            inter = sorted(tid_map[keys[i]] & tid_map[keys[j]])
            if len(inter) >= 3:
                intersections.append(
                    {"pair": [keys[i], keys[j]], "tid_set": inter, "support_count": len(inter)}
                )
    return {"vertical_tid_sets_L1": freq_1, "tid_intersections_L2": intersections}


def demo_additional_techniques() -> dict:
    """Demonstrate DIC, Sampling, Partitioning, Hash-based (DHP), and Multilevel rules."""
    # 1. Partitioning (2 partitions of 3 transactions each, local min_sup = 0.5 -> count >= 2)
    p1 = SAMPLE_TRANSACTIONS[:3]
    p2 = SAMPLE_TRANSACTIONS[3:]

    def local_freq_1(part):
        c = defaultdict(int)
        for _, its in part:
            for it in its:
                c[it] += 1
        return {k for k, v in c.items() if v / len(part) >= 0.5}

    cand_global = sorted(local_freq_1(p1) | local_freq_1(p2))

    # 2. Hash-based 2-itemset bucketing
    item_order = {"Rain_Low": 1, "Temp_High": 2, "Humidity_Low": 3, "Soil_Low": 4, "Drought_High": 5, "Rain_High": 6, "Humidity_High": 7, "Soil_High": 8, "Drought_Low": 9, "Rain_Med": 10}
    buckets = defaultdict(list)
    for _, its in SAMPLE_TRANSACTIONS:
        for a, b in combinations(sorted(its), 2):
            oa, ob = item_order.get(a, 1), item_order.get(b, 2)
            b_idx = (oa * 10 + ob) % 7
            buckets[b_idx].append((a, b))
    hash_summary = [
        {"bucket": b, "pair_count": len(pairs), "passes_min_cnt_3": len(pairs) >= 3}
        for b, pairs in sorted(buckets.items())
    ]

    # 3. Sampling (first 4 transactions as sample, lowered support 0.4 -> count >= 2)
    sample = SAMPLE_TRANSACTIONS[:4]
    sample_counts = defaultdict(int)
    for _, its in sample:
        for it in its:
            sample_counts[it] += 1
    sample_freq = {k: v for k, v in sorted(sample_counts.items()) if v >= 2}

    return {
        "dynamic_itemset_counting_dic": {
            "working_principle": "Divides the database into M-transaction intervals (checkpoints) and dynamically adds candidate itemsets as solid/dashed circles or squares mid-scan, reducing full database passes.",
            "interval_size_demo": 2,
            "checkpoints": ["After T1-T2: Promote Rain_Low, Drought_High to dashed frequent", "After T3-T4: Add {Rain_Low, Drought_High}", "After T5-T6: Confirm solid frequent sets"],
            "advantages": "Fewer total passes than Apriori.",
            "limitations": "More bookkeeping overhead; sensitive to data skew across blocks.",
        },
        "sampling_technique": {
            "working_principle": "Mines a random sample S of transactions using a lowered support threshold to avoid missing candidates, then verifies against the full dataset.",
            "sample_tids": [t for t, _ in sample],
            "sample_frequent_items": sample_freq,
            "advantages": "Very fast single-pass approximation on massive transaction logs.",
            "limitations": "False negatives possible if sample is unrepresentative.",
        },
        "partitioning_technique": {
            "working_principle": "Splits database into k disjoint partitions; any globally frequent itemset MUST be locally frequent in at least one partition (2-scan guarantee).",
            "partition_1_local_frequent": sorted(local_freq_1(p1)),
            "partition_2_local_frequent": sorted(local_freq_1(p2)),
            "global_candidate_union": cand_global,
            "advantages": "Zero false negatives; each partition fits in RAM.",
            "limitations": "Still requires a second full scan to filter false positives.",
        },
        "hash_based_technique": {
            "working_principle": "Hashes candidate 2-itemsets into buckets during pass 1; any bucket with count < min_support prunes all pairs inside it before C2 generation.",
            "hash_function": "h(x, y) = (order(x)*10 + order(y)) mod 7",
            "buckets": hash_summary,
            "advantages": "Dramatically shrinks C2 candidate set size.",
            "limitations": "Hash collisions can reduce pruning efficiency.",
        },
        "multilevel_association_rules": {
            "working_principle": "Mines rules across concept hierarchies (Level 1: Broad Stress Category -> Level 2: Specific Meteorological Indicator).",
            "concept_hierarchy": {
                "Moisture_Deficit": ["Rain_Low", "Soil_Low", "Humidity_Low"],
                "Thermal_Stress": ["Temp_High"],
            },
            "example_level_1_rule": "Moisture_Deficit & Thermal_Stress -> Drought_High (Support=0.50, Confidence=1.00)",
            "example_level_2_rule": "Rain_Low & Soil_Low & Temp_High -> Drought_High (Support=0.33, Confidence=1.00)",
            "advantages": "Reveals both high-level patterns and actionable specific triggers.",
            "limitations": "Requires careful uniform vs reduced support tuning across hierarchy levels.",
        },
    }
