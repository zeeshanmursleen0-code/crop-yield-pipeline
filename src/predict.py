"""
predict.py  -  reload the SAVED Pipeline with joblib and predict ONE new row.

    python src/predict.py
    python src/predict.py --country India --crop Rice, paddy --rain 1083 --temp 25.4 --pesticides 45000 --year 2013

Notice: I give the raw row (country and crop as text). The saved Pipeline does the
imputing, scaling and one-hot encoding by itself - I do not repeat any preprocessing here.
"""

import argparse
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "crop_yield_pipeline.joblib"


def main():
    parser = argparse.ArgumentParser(description="Predict the yield of one crop in one country.")
    parser.add_argument("--country", default="Pakistan")
    parser.add_argument("--crop", default="Wheat", help='e.g. Wheat, Maize, "Rice, paddy", Potatoes')
    # default row = a "what-if" year (2014) that is NOT in the training data
    parser.add_argument("--year", type=int, default=2014)
    parser.add_argument("--rain", type=float, default=494.0, help="average rainfall, mm per year")
    parser.add_argument("--temp", type=float, default=25.5, help="average temperature, degrees C")
    parser.add_argument("--pesticides", type=float, default=3000.0, help="pesticides used, tonnes")
    args = parser.parse_args()

    pipeline = joblib.load(MODEL_PATH)  # the whole Pipeline: preprocessing + model

    new_row = pd.DataFrame([{
        "Area": args.country,
        "Item": args.crop,
        "Year": args.year,
        "average_rain_fall_mm_per_year": args.rain,
        "pesticides_tonnes": args.pesticides,
        "avg_temp": args.temp,
    }])
    print("New row:")
    print(new_row.to_string(index=False))

    prediction = pipeline.predict(new_row)[0]
    print(f"\nPredicted yield: {prediction:,.0f} hg/ha  =  {prediction / 10000:.2f} tonnes/ha")


if __name__ == "__main__":
    main()
