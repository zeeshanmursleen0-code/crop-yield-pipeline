"""explore_data.py - a quick look at the data I collected from the API (EDA)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
df = pd.read_csv(ROOT / "data" / "crop_revenue.csv")

print("shape:", df.shape)
print("missing values:", int(df.isna().sum().sum()))
print("duplicate (crop, state, year) rows:", int(df.duplicated(["crop", "state_alpha", "year"]).sum()))
print("years:", df["year"].min(), "-", df["year"].max(),
      "| states:", df["state_alpha"].nunique(), "| crops:", df["crop"].nunique())

print("\nrows per crop:")
print(df["crop"].value_counts().to_string())

print("\nrevenue per acre (USD) by crop:")
print(df.groupby("crop")["revenue_usd_per_acre"].describe().round(0).to_string())

cols = ["year", "state_alpha", "crop", "yield", "price", "acres_harvested", "revenue_usd_per_acre"]
print("\n8 highest revenue rows (are they believable?):")
print(df.nlargest(8, "revenue_usd_per_acre")[cols].round(1).to_string(index=False))

print("\n5 smallest harvested areas:")
print(df.nsmallest(5, "acres_harvested")[cols].round(1).to_string(index=False))

print("\naverage revenue per acre by year (all crops):")
print(df.groupby("year")["revenue_usd_per_acre"].mean().round(0).to_string())

# one picture: average revenue per acre by crop
figures = ROOT / "reports" / "figures"
figures.mkdir(parents=True, exist_ok=True)
means = df.groupby("crop")["revenue_usd_per_acre"].mean().sort_values()
plt.figure(figsize=(7, 4))
plt.barh(means.index, means.values)
plt.xlabel("Average revenue per acre (USD), 2000-2025")
plt.title("Average revenue per acre by crop")
plt.tight_layout()
plt.savefig(figures / "revenue_by_crop.png", dpi=130)
print("\nsaved plot: reports/figures/revenue_by_crop.png")