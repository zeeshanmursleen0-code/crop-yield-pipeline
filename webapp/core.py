"""
core.py  -  recommendation logic shared by the command line (src/recommend.py)
and the web app (webapp/api/index.py).

Idea: for one state, ask the saved Pipeline "what revenue per acre would each crop give?"
and rank the crops. Only crops grown in that state in recent years are considered.
"""

import json
from pathlib import Path

import joblib
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_FILE = "crop_revenue_pipeline.joblib"

_pipeline = None
_reference = None
_report = None


def load():
    """load the saved Pipeline and the reference data once, then reuse them"""
    global _pipeline, _reference
    if _pipeline is None:
        _pipeline = joblib.load(MODEL_DIR / MODEL_FILE)
        with open(MODEL_DIR / "reference.json") as f:
            _reference = json.load(f)
    return _pipeline, _reference


def rank_crops(state, year=None, acres=None):
    """Return the crops of one state, best predicted revenue per acre first."""
    pipeline, ref = load()
    state = str(state).strip().upper()
    info = ref["states"].get(state)               # gives None if the state is not found
    if info is None:
        raise ValueError(f"Unknown state '{state}'. Use a two-letter code such as IA or TX.")

    last_year = ref["last_year"]
    year = last_year if year is None else int(year)
    if not (2000 <= year <= last_year + 5):
        raise ValueError(f"Year must be between 2000 and {last_year + 5}.")
    if acres is not None and acres <= 0:
        raise ValueError("Harvested acres must be positive.")

    crops = list(info["crops"])
    rows = pd.DataFrame([
        {"year": year,
         "acres_harvested": acres if acres is not None else info["crops"][crop]["typical_acres"],
         "state_alpha": state,
         "crop": crop}
        for crop in crops
    ])
    predicted = pipeline.predict(rows)

    results = []
    for crop, value, acres_used in zip(crops, predicted, rows["acres_harvested"]):           # pairs each crop with its result and acres
        results.append({
            "crop": crop,
            "predicted_revenue_usd_per_acre": round(float(value)),
            "recent_avg_revenue_usd_per_acre": round(info["crops"][crop]["recent_avg_revenue"]),
            "acres_used": round(float(acres_used)),
        })
    results.sort(key=lambda r: -r["predicted_revenue_usd_per_acre"])
    for rank, r in enumerate(results, start=1):
        r["rank"] = rank
    return results


def report():
    """the model report (dataset, split, folds, search results, scores) shown on the dashboard"""
    global _report
    if _report is None:
        with open(MODEL_DIR / "report.json") as f:
            _report = json.load(f)
    return _report


def list_states():
    _, ref = load()
    return {code: info["name"] for code, info in sorted(ref["states"].items())}
