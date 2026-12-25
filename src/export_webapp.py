"""
export_webapp.py  -  prepare the files that the recommender and the web app need.

Run it AFTER train.py:
    python src/export_webapp.py

It copies the trained Pipeline into webapp/model/, writes report.json (the numbers shown on the
dashboard) and writes reference.json with, for every state,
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
CV_PATH = ROOT / "reports" / "cv_results.csv"
FUTURE_PATH = ROOT / "reports" / "future_years.json"   # written by extras/check_future_years.py (optional)
OUT_DIR = ROOT / "webapp" / "model"

RECENT_YEARS = 5   # "recent" = the last 5 years of data
MIN_YEARS = 3      # a crop must appear in at least 3 of those 5 years to be recommended


def param_text(row):
    """one short sentence for one row of cv_results.csv"""
    if row["model"] == "Ridge":
        return f"alpha = {row['param_model__alpha']:g}"
    return f"n_estimators = {int(row['param_model__n_estimators'])}, min_samples_leaf = {int(row['param_model__min_samples_leaf'])}"


def build_report(df, metrics):
    """everything the dashboard shows about the data, the folds, the search and the scores"""
    cv = pd.read_csv(CV_PATH)
    n_folds = metrics["n_folds"]
    rows_train = metrics["rows_train"]
    report = {
        "dataset": {
            "source": "USDA NASS Quick Stats API",
            "rows": metrics["rows_clean"], "states": metrics["n_states"], "crops": metrics["n_crops"],
            "year_min": metrics["year_min"], "year_max": metrics["year_max"],
            "target": metrics["target"], "duplicates_or_missing_removed": metrics["duplicates_or_missing_removed"],
            "rows_train": rows_train, "rows_test": metrics["rows_test"],
            "seed": metrics["seed"], "test_size": metrics["test_size"],
        },
        "cv": {
            "n_folds": n_folds,
            "fit_rows": round(rows_train * (n_folds - 1) / n_folds),
            "validate_rows": round(rows_train / n_folds),
            "best_cv_rmse": metrics["search"]["best_cv_rmse"],
            "best_train_rmse": metrics["search"]["best_train_rmse"],
            "gap": metrics["cv_vs_test_rmse_gap"],
        },
        "search": {
            "n_candidates": metrics["search"]["n_candidates"],
            "total_fits": metrics["search"]["total_fits"],
            "best_params": metrics["search"]["best_params"],
            "scoring": metrics["scoring"],
            "table": [
                {"rank": int(r["rank_test_score"]), "model": r["model"], "params": param_text(r),
                 "cv_rmse": float(r["cv_rmse"]), "cv_std": float(r["cv_rmse_std"]), "train_rmse": float(r["train_rmse"])}
                for _, r in cv.sort_values("rank_test_score").iterrows()
            ],
        },
        "scores": {
            "baseline": metrics["baseline"],
            "test": metrics["test"],
        },
        "importance": metrics["feature_importance_by_column"],
        "crops": [
            {"crop": crop, "avg_revenue": round(float(r["revenue_usd_per_acre"].mean())), "rows": int(len(r))}
            for crop, r in df.groupby("crop")
        ],
        "versions": metrics["library_versions"],
    }
    if FUTURE_PATH.exists():
        with open(FUTURE_PATH) as f:
            report["future_years"] = json.load(f)
    return report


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

    with open(OUT_DIR / "report.json", "w") as f:
        json.dump(build_report(df, metrics), f, indent=2)

    pins = [f"{name}=={version(name)}" for name in ("scikit-learn", "pandas", "numpy", "joblib", "flask")]
    (ROOT / "webapp" / "requirements.txt").write_text("\n".join(pins) + "\n")
    print(f"exported {len(states)} states to webapp/model/ and pinned webapp/requirements.txt")


if __name__ == "__main__":
    main()