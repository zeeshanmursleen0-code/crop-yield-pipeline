"""
predict.py  -   reload the SAVED Pipeline with joblib and predict ONE new row.

    python src/predict.py
    python src/predict.py --state TX --crop WHEAT --year 2025 --acres 2500000

I give the raw row  (state and crop as text). The saved Pipeline does the imputing, scaling
and one-hot encoding by  itself - I do not repeat any preprocessing here.
"""

import argparse
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "crop_revenue_pipeline.joblib"


def main():
    parser = argparse.ArgumentParser(description="Predict revenue per acre of one crop in one state.")
    parser.add_argument("--state", default="IA", help="two-letter state code, e.g. IA")
    parser.add_argument("--crop", default="CORN", help="CORN, SOYBEANS, WHEAT, OATS, BARLEY, SORGHUM, POTATOES, PEANUTS, RICE")
    parser.add_argument("--year", type=int, default=2026, help="default 2026 = a year that is NOT in the training data")
    parser.add_argument("--acres", type=float, default=13000000, help="harvested acres")
    args = parser.parse_args()

    pipeline = joblib.load(MODEL_PATH)  # the whole Pipeline: preprocessing + model

    new_row = pd.DataFrame([{
        "year": args.year,
        "acres_harvested": args.acres,
        "state_alpha": args.state.upper(),
        "crop": args.crop.upper(),
    }])
    print("New row:")
    print(new_row.to_string(index=False))

    prediction = pipeline.predict(new_row)[0]
    print(f"\nPredicted revenue: ${prediction:,.0f} per acre")


if __name__ == "__main__":
    main()
