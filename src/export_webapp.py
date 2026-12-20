"""
export_webapp.py  -  prepare the files that the recommender and the web app need.

Run it AFTER train.py:
    python src/export_webapp.py

It copies the trained Pipeline into webapp/model/ and writes reference.json with, for every state,
the crops grown there recently, the typical harvested acres and the recent average revenue.
It also pins webapp/requirements.txt to the library versions used for training (a joblib file
only loads safely with the same scikit-learn version that saved it).
"""

import json
import shutil
from importlib.metadata import version
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "crop_revenue.csv"
MODEL_PATH = ROOT / "models" / "crop_revenue_pipeline.joblib"
METRICS_PATH = ROOT / "reports" / "metrics.json"
OUT_DIR = ROOT / "webapp" / "model"

RECENT_YEARS = 5   # "recent" = the last 5 years of data
MIN_YEARS = 3      # a crop must appear in at least 3 of those 5 years to be recommended


def main():
    df = pd.read_csv(DATA_PATH)
    with open(METRICS_PATH) as f:
        metrics = json.load(f)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(MODEL_PATH, OUT_DIR / MODEL_PATH.name)

    last_year = int(df["year"].max())
    recent = df[df["year"] > last_year - RECENT_YEARS]

    states = {}
    for state, rows in recent.groupby("state_alpha"):
        crops = {}
        for crop, r in rows.groupby("crop"):
            if len(r) < MIN_YEARS:
                continue
            crops[crop] = {
                "typical_acres": float(r["acres_harvested"].mean()),
                "recent_avg_revenue": float(r["revenue_usd_per_acre"].mean()),
            }
        if crops:
            states[state] = {"name": rows["state_name"].iloc[0], "crops": crops}

    reference = {
        "last_year": last_year,
        "states": states,
        "metrics": {
            "test_rmse": metrics["test"]["rmse"],
            "test_mae": metrics["test"]["mae"],
            "test_r2": metrics["test"]["r2"],
            "baseline_test_rmse": metrics["baseline"]["test_rmse"],
            "best_model": metrics["search"]["best_params"]["model"],
        },
    }
    with open(OUT_DIR / "reference.json", "w") as f:
        json.dump(reference, f, indent=2)

    pins = [f"{name}=={version(name)}" for name in ("scikit-learn", "pandas", "numpy", "joblib", "flask")]
    (ROOT / "webapp" / "requirements.txt").write_text("\n".join(pins) + "\n")
    print(f"exported {len(states)} states to webapp/model/ and pinned webapp/requirements.txt")


if __name__ == "__main__":
    main()