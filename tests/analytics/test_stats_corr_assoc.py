"""Tests for Hypothesis Testing, Correlation (manual vs SciPy), and Association Mining."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import TABLES_DIR


def test_manual_correlation_matches_scipy():
    corr = json.loads((TABLES_DIR / "correlation_results.json").read_text(encoding="utf-8"))
    p_demo = corr["educational_examples"]["pearson_manual_demo"]
    s_demo = corr["educational_examples"]["spearman_manual_demo"]
    assert abs(p_demo["r_manual"] - p_demo["r_scipy"]) < 1e-5
    assert abs(s_demo["rho_manual_untied"] - s_demo["rho_scipy"]) < 1e-5


def test_hypothesis_tests_assumptions_and_decisions():
    stat = json.loads((TABLES_DIR / "hypothesis_tests.json").read_text(encoding="utf-8"))
    chi = stat["chi_square_tests"]["independence_district_vs_severity"]
    assert chi["assumption_expected_ge_5"] is True
    assert chi["df"] == 8
    assert chi["p_value"] < 0.05


def test_association_algorithms_agree_on_itemset_counts():
    assoc = json.loads((TABLES_DIR / "association_results.json").read_text(encoding="utf-8"))
    counts = {b["algorithm"]: b["frequent_itemset_count"] for b in assoc["algorithm_comparison"]}
    assert counts["Apriori"] == counts["FP-Growth"] == counts["ECLAT"]
