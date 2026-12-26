""" api_test.py - one small request to check my NASS API key works. """
import os
import requests
from dotenv import load_dotenv

load_dotenv()                      # reads NASS_API_KEY from the .env file
key = os.getenv("NASS_API_KEY")
if not key:
    raise SystemExit("No NASS_API_KEY found. Check that .env is in the project root.")

URL = "https://quickstats.nass.usda.gov/api/api_GET/"


def get(**filters):                                         # Accept any number of search filters, such as crop, state and year
    params = {"key": key, "format": "JSON", **filters}      # Build request parameters
    try:
        r = requests.get(URL, params=params, timeout=60)
    except requests.RequestException as error:
        raise SystemExit(f"Request failed: {error}")
    print("HTTP status:", r.status_code)
    if r.status_code != 200:
        raise SystemExit(r.text[:300])
    return r.json()["data"]


print("--- Corn yield, Iowa, 2020+ ---")
rows = get(source_desc="SURVEY", commodity_desc="CORN", statisticcat_desc="YIELD",
           agg_level_desc="STATE", state_alpha="IA", year__GE=2020)
print("rows returned:", len(rows))
for r in rows[:5]:
    print(r["year"], r["state_alpha"], r["short_desc"], "->", r["Value"], r["unit_desc"])

print("\n--- Corn price received, Iowa, 2020+ ---")
rows = get(source_desc="SURVEY", commodity_desc="CORN", statisticcat_desc="PRICE RECEIVED",
           agg_level_desc="STATE", state_alpha="IA", year__GE=2020)
print("rows returned:", len(rows))
for r in rows[:6]:
    print(r["year"], r["reference_period_desc"], r["short_desc"], "->", r["Value"], r["unit_desc"])
