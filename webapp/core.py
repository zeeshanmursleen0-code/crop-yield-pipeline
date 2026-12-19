"""
core.py  -  recommendation logic shared by the command line (src/recommend.py)
and the web app (webapp/api/index.py).

Idea: for one country, ask the saved Pipeline "what yield would each crop give?",
then rank the crops by predicted yield and by estimated revenue per hectare.

    estimated revenue per hectare = predicted yield (tonnes/ha) x assumed price (USD/tonne)
"""

import json
from pathlib import Path

import joblib
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parent / "model"

_pipeline = None
_reference = None


def load():
    """load the saved Pipeline and reference data once, then reuse them"""
    global _pipeline, _reference
    if _pipeline is None:
        _pipeline = joblib.load(MODEL_DIR / "crop_yield_pipeline.joblib")
        with open(MODEL_DIR / "reference.json") as f:
            _reference = json.load(f)
    return _pipeline, _reference


def rank_crops(country, rain=None, temp=None, pesticides=None, year=None):
    """Return a list of crops (best revenue first) for one country.
    Any value left as None is filled with the country's typical recent value
    (the average of the last 5 years in the data)."""
    pipeline, ref = load()
    info = ref["countries"].get(country)
    if info is None:
        raise ValueError(f"Unknown country '{country}'. Pick one from the dataset.")

    rain = info["rain"] if rain is None else rain
    temp = info["temp"] if temp is None else temp
    pesticides = info["pesticides"] if pesticides is None else pesticides
    year = info["year"] if year is None else year

    if not (0 <= rain <= 5000):
        raise ValueError("Rainfall must be between 0 and 5000 mm per year.")
    if not (-10 <= temp <= 45):
        raise ValueError("Temperature must be between -10 and 45 degrees C.")
    if pesticides < 0:
        raise ValueError("Pesticides cannot be negative.")

    # one row per crop; the Pipeline does all the preprocessing itself
    rows = pd.DataFrame([
        {"Area": country, "Item": crop, "Year": year,
         "average_rain_fall_mm_per_year": rain, "pesticides_tonnes": pesticides, "avg_temp": temp}
        for crop in info["crops"]
    ])
    predicted = pipeline.predict(rows)

    results = []
    for crop, yield_hg_ha in zip(info["crops"], predicted):
        yield_t_ha = float(yield_hg_ha) / 10000          # 10,000 hg = 1 tonne
        price = ref["prices_usd_per_tonne"].get(crop)
        results.append({
            "crop": crop,
            "yield_hg_ha": round(float(yield_hg_ha)),
            "yield_t_ha": round(yield_t_ha, 2),
            "price_usd_per_tonne": price,
            "revenue_usd_per_ha": round(yield_t_ha * price) if price is not None else None,
        })

    results.sort(key=lambda r: (r["revenue_usd_per_ha"] is None, -(r["revenue_usd_per_ha"] or 0)))
    by_yield = sorted(results, key=lambda r: -r["yield_t_ha"])
    for rank, r in enumerate(by_yield, start=1):
        r["rank_by_yield"] = rank
    for rank, r in enumerate(results, start=1):
        r["rank_by_revenue"] = rank
    return results


def inputs_used(country, rain=None, temp=None, pesticides=None, year=None):
    """the values that rank_crops will really use (so the page can show them)"""
    _, ref = load()
    info = ref["countries"][country]
    return {
        "year": info["year"] if year is None else year,
        "rain": info["rain"] if rain is None else rain,
        "temp": info["temp"] if temp is None else temp,
        "pesticides": info["pesticides"] if pesticides is None else pesticides,
    }
