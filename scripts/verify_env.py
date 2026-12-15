"""
Phase 0: Environment Verification Script for DroughtLens AI.
Checks Python version, core Data Science / ML / API packages, Node.js, and workspace directories.
"""

import importlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    DATA_DIR,
    DATABASE_DIR,
    MODELS_DIR,
    OUTPUTS_DIR,
)

REQUIRED_PACKAGES = [
    "pandas",
    "numpy",
    "scipy",
    "statsmodels",
    "sklearn",
    "mlxtend",
    "joblib",
    "matplotlib",
    "seaborn",
    "plotly",
    "fastapi",
    "pydantic",
    "uvicorn",
    "requests",
    "httpx",
    "pytest",
]


def verify_environment() -> dict:
    results = {
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "packages": {},
        "missing_packages": [],
        "node_version": None,
        "npm_version": None,
        "directories_ready": True,
    }

    for pkg in REQUIRED_PACKAGES:
        try:
            mod = importlib.import_module(pkg)
            results["packages"][pkg] = getattr(mod, "__version__", "installed")
        except ImportError:
            results["packages"][pkg] = "MISSING"
            results["missing_packages"].append(pkg)

    try:
        node_out = subprocess.check_output(["node", "--version"], text=True).strip()
        results["node_version"] = node_out
    except Exception:
        results["node_version"] = "NOT FOUND"

    npm_bin = shutil.which("npm.cmd") or shutil.which("npm")
    if npm_bin:
        try:
            results["npm_version"] = subprocess.check_output([npm_bin, "--version"], text=True).strip()
        except Exception:
            results["npm_version"] = "ERROR"
    else:
        results["npm_version"] = "NOT FOUND"

    for d in [DATA_DIR, DATABASE_DIR, MODELS_DIR, OUTPUTS_DIR]:
        if not d.exists():
            results["directories_ready"] = False

    return results


if __name__ == "__main__":
    report = verify_environment()
    print(json.dumps(report, indent=2))
    if report["missing_packages"] or not report["directories_ready"]:
        sys.exit(1)
    print("\n[OK] DroughtLens AI environment verified successfully.")
