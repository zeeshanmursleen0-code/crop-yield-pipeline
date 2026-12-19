"""
export_webapp.py  -  called at the end of train.py.

The web app (folder webapp/) must be self-contained so it can be deployed on Vercel.
So this script copies the freshly trained Pipeline into webapp/model/ and writes a small
reference.json with: the countries, the crops each country grew recently, the last known
climate for each country, the crop prices and the test metrics.
"""

import json
import shutil
from importlib.metadata import version
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "crop_yield_pipeline.joblib"
PRICES_PATH = ROOT / "data" / "crop_prices.csv"
OUT_DIR = ROOT / "webapp" / "model"


def export_webapp_assets(df, metrics):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(MODEL_PATH, OUT_DIR / "crop_yield_pipeline.joblib")

    prices = pd.read_csv(PRICES_PATH)
    countries = {}
    for country, rows in df.groupby("Area"):
        last_year = int(rows["Year"].max())
        recent = rows[rows["Year"] >= last_year - 4]  # the last 5 years of data for this country
        countries[country] = {
            "crops": sorted(recent["Item"].unique().tolist()),  # crops grown recently
            "year": last_year,
            # "typical recent conditions" = average of the last 5 years
            "rain": float(recent["average_rain_fall_mm_per_year"].mean()),
            "temp": float(recent["avg_temp"].mean()),
            "pesticides": float(recent["pesticides_tonnes"].mean()),
        }

    reference = {
        "countries": countries,
        "prices_usd_per_tonne": dict(zip(prices["crop"], prices["usd_per_tonne"].astype(float))),
        "prices_note": "Prices are ASSUMED placeholders (see data/crop_prices.csv), not measured data.",
        "metrics": {
            "test_rmse_hg_ha": metrics["test"]["rmse"],
            "test_mae_hg_ha": metrics["test"]["mae"],
            "test_r2": metrics["test"]["r2"],
            "baseline_test_rmse_hg_ha": metrics["baseline"]["test_rmse"],
            "best_params": metrics["search"]["best_params"],
        },
    }
    with open(OUT_DIR / "reference.json", "w") as f:
        json.dump(reference, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))

    # A joblib file only loads safely with the same scikit-learn version that saved it.
    # So the web app's requirements are pinned to the versions used for this training run.
    pins = [f"{name}=={version(name)}" for name in ("scikit-learn", "pandas", "numpy", "joblib", "flask")]
    (ROOT / "webapp" / "requirements.txt").write_text("\n".join(pins) + "\n")
    print("  exported web app files to webapp/model/ and pinned webapp/requirements.txt")
