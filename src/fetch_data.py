"""
fetch_data.py  -  collect crop data from the USDA NASS Quick Stats API and save ONE clean CSV.

For each crop and each US state this script downloads three things:
    yield (e.g. bushels per acre), area harvested (acres) and price received (dollars per unit)
and then calculates

    revenue_usd_per_acre = yield x price        (this is my "earning" measure)

The API key is read from the .env file (NASS_API_KEY) - it is never written in the code.

Run:   python src/fetch_data.py
Output: data/crop_revenue.csv   (the file is rewritten every run, so re-running never creates duplicate rows)
"""

import os
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "crop_revenue.csv"

URL = "https://quickstats.nass.usda.gov/api/api_GET/"
START_YEAR = 2000
END_YEAR = date.today().year - 1      # only COMPLETE years (this year's prices are still partial)
CROPS = ["CORN", "SOYBEANS", "WHEAT", "COTTON", "RICE", "SORGHUM",
         "BARLEY", "OATS", "POTATOES", "PEANUTS"]

# Some crops have a yield unit and a price unit that differ. These factors convert yield to the price unit.
# 1 bushel of sorghum weighs 56 lb = 0.56 CWT (CWT = 100 pounds).
SPECIAL_FACTORS = {("SORGHUM", "BU", "CWT"): 0.56}

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
# NASS writes these instead of a number when a value is hidden or unavailable
NOT_A_NUMBER = {"", "(D)", "(NA)", "(Z)", "(S)", "(X)", "(L)", "(H)"}


# ----------------------------------------------------------------------------
# talking to the API
# ----------------------------------------------------------------------------
def get_rows(key, **filters):
    """One API request. Tries 3 times, then raises an error with a clear message."""
    params = {"key": key, "format": "JSON", **filters}
    last_error = None
    for attempt in range(1, 4):
        try:
            response = requests.get(URL, params=params, timeout=90)
            if response.status_code == 200:
                return response.json()["data"]
            if response.status_code == 400:
                # NASS answers 400 when nothing matches or the query is too big (50,000 rows limit)
                return []
            last_error = f"HTTP {response.status_code}: {response.text[:150]}"
        except requests.RequestException as error:
            last_error = str(error)
        time.sleep(2 * attempt)
    raise RuntimeError(f"API request failed after 3 tries ({last_error})")


# ----------------------------------------------------------------------------
# cleaning helpers
# ----------------------------------------------------------------------------
def to_number(text):
    """'1,234.5' -> 1234.5 ;  '(D)' -> None"""
    text = str(text).strip()
    if text in NOT_A_NUMBER:
        return None
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def prepare(rows):
    """list of dicts -> DataFrame with a numeric 'value' column; unusable values are dropped"""
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["value"] = df["Value"].map(to_number)
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    return df.dropna(subset=["value", "year"])


def keep_total(df):
    """prefer rows for the whole crop (domain TOTAL) when that column exists"""
    if "domain_desc" in df.columns and (df["domain_desc"] == "TOTAL").any():
        return df[df["domain_desc"] == "TOTAL"]
    return df


def main_series(df):
    """one crop can have several series (grain / silage ...). Take the one with the most rows."""
    return df["short_desc"].value_counts().idxmax()


# ----------------------------------------------------------------------------
# one crop
# ----------------------------------------------------------------------------
def fetch_crop(key, crop):
    common = dict(source_desc="SURVEY", commodity_desc=crop, agg_level_desc="STATE", year__GE=START_YEAR)
    stats = {"rows_dropped_no_value": 0}

    # --- yield: keep only the FINAL yearly figure (not the in-season forecasts)
    y_all = prepare(get_rows(key, statisticcat_desc="YIELD", **common))
    if y_all.empty:
        raise ValueError("no yield data")
    y_all = y_all[(y_all["reference_period_desc"] == "YEAR") & y_all["unit_desc"].str.contains("/ ACRE")
                  & (y_all["year"] <= END_YEAR)]
    y_all = keep_total(y_all)
    if y_all.empty:
        raise ValueError("no final yearly yield rows")

    a_all = prepare(get_rows(key, statisticcat_desc="AREA HARVESTED", **common))
    if not a_all.empty:
        a_all = a_all[(a_all["reference_period_desc"] == "YEAR") & (a_all["unit_desc"] == "ACRES")
                      & (a_all["year"] <= END_YEAR)]
        a_all = keep_total(a_all)

    p_all = prepare(get_rows(key, statisticcat_desc="PRICE RECEIVED", **common))
    if not p_all.empty:
        p_all = p_all[p_all["unit_desc"].str.startswith("$ /")]
        p_all = keep_total(p_all)

    # A crop can have several yield series (grain, silage, upland ...). Use the biggest series
    # that ALSO has harvested-area rows and price rows with the same name prefix.
    tried = []
    for series in y_all["short_desc"].value_counts().index:
        prefix = series.split(" - ")[0]                       # e.g. "CORN, GRAIN"
        a = a_all[a_all["short_desc"].str.startswith(prefix + " - ")] if not a_all.empty else a_all
        p = p_all[p_all["short_desc"].str.startswith(prefix + " - ")] if not p_all.empty else p_all
        if a.empty or p.empty:
            tried.append(prefix)
            continue
        break
    else:
        raise ValueError(f"no yield series has area and price rows (tried: {', '.join(tried)})")

    y = y_all[y_all["short_desc"] == series]
    yield_unit = y["unit_desc"].iloc[0]                       # e.g. "BU / ACRE"
    a = a[a["short_desc"] == main_series(a)]

    # --- price received: yearly marketing-year price, otherwise the average of the monthly prices
    price_unit = p["unit_desc"].value_counts().idxmax()
    p = p[p["unit_desc"] == price_unit]
    yearly = p[p["reference_period_desc"] == "MARKETING YEAR"].groupby(["state_alpha", "year"])["value"].mean()
    monthly = p[p["reference_period_desc"].isin(MONTHS)].groupby(["state_alpha", "year"])["value"]
    monthly = monthly.agg(["mean", "count"])
    monthly = monthly[monthly["count"] >= 6]["mean"]   # need at least 6 months to trust the average
    price = yearly.combine_first(monthly).rename("price").reset_index()

    # --- units must match: yield "BU / ACRE" with price "$ / BU"
    yield_per = yield_unit.split(" / ")[0]        # BU
    price_per = price_unit.split(" / ")[1]        # BU
    if yield_per == price_per:
        factor = 1.0
    elif (crop, yield_per, price_per) in SPECIAL_FACTORS:
        factor = SPECIAL_FACTORS[(crop, yield_per, price_per)]
    elif (yield_per, price_per) == ("LB", "CWT"):
        factor = 0.01                              # 100 pounds = 1 CWT
    else:
        raise ValueError(f"units do not match ({yield_unit} vs {price_unit})")

    # --- put the three tables together (one row per state and year)
    y = y.groupby(["state_alpha", "state_name", "year"], as_index=False)["value"].mean().rename(columns={"value": "yield"})
    a = a.groupby(["state_alpha", "year"], as_index=False)["value"].mean().rename(columns={"value": "acres_harvested"})
    df = y.merge(a, on=["state_alpha", "year"]).merge(price, on=["state_alpha", "year"])
    if df.empty:
        raise ValueError(f"yield, area and price rows share no state/year (yield {len(y)}, area {len(a)}, price {len(price)})")
    before = len(df)
    df = df[(df["yield"] > 0) & (df["acres_harvested"] > 0) & (df["price"] > 0)]
    stats["rows_dropped_not_positive"] = before - len(df)

    df["crop"] = crop
    df["series"] = series
    df["yield_unit"] = yield_unit
    df["price_unit"] = price_unit
    df["revenue_usd_per_acre"] = df["yield"] * factor * df["price"]
    df["year"] = df["year"].astype(int)
    stats["series"] = series
    return df, stats


# ----------------------------------------------------------------------------
# all crops
# ----------------------------------------------------------------------------
def main():
    load_dotenv()
    key = os.getenv("NASS_API_KEY")
    if not key:
        sys.exit("No NASS_API_KEY found. Check that .env is in the project root.")

    frames, report = [], []
    for crop in CROPS:
        try:
            df, stats = fetch_crop(key, crop)
            frames.append(df)
            report.append((crop, "OK", len(df), df["state_alpha"].nunique(),
                           f"{df['year'].min()}-{df['year'].max()}", stats["series"]))
        except (ValueError, RuntimeError) as error:   # one bad crop must not stop the others
            report.append((crop, f"SKIPPED: {error}", 0, 0, "-", "-"))
        time.sleep(0.5)                                # be polite to the API

    print("\nCROP REPORT")
    print(f"{'crop':<10}{'status':<12}{'rows':>6}{'states':>8}  {'years':<11}series")
    for crop, status, rows, states, years, series in report:
        print(f"{crop:<10}{status[:11]:<12}{rows:>6}{states:>8}  {years:<11}{series}")
        if status.startswith("SKIPPED"):
            print(f"          -> {status}")

    if not frames:
        sys.exit("No data collected. Nothing was saved.")

    data = pd.concat(frames, ignore_index=True)
    data = data.drop_duplicates(subset=["crop", "state_alpha", "year"])   # no duplicate rows, ever
    data = data.sort_values(["crop", "state_alpha", "year"]).reset_index(drop=True)
    columns = ["year", "state_alpha", "state_name", "crop", "series", "yield", "yield_unit",
               "acres_harvested", "price", "price_unit", "revenue_usd_per_acre"]
    OUT_PATH.parent.mkdir(exist_ok=True)
    data[columns].to_csv(OUT_PATH, index=False)

    print(f"\nSaved {len(data)} rows to {OUT_PATH}")
    print(data.groupby("crop")["revenue_usd_per_acre"].describe()[["count", "mean", "min", "max"]].round(0))


if __name__ == "__main__":
    main()