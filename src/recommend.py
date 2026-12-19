"""
recommend.py  -  which crop should be planted?

For one country the saved Pipeline predicts the yield of every crop that country grew
recently. The crops are then ranked by estimated revenue per hectare.

    python src/recommend.py --country Pakistan
    python src/recommend.py --country India --rain 900 --temp 26

IMPORTANT: the machine-learning part predicts YIELD only. Prices are assumptions
(data/crop_prices.csv), so the revenue column is an estimate, not a forecast.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "webapp"))  # core.py lives in webapp/ so the web app can reuse it
import core  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Rank crops for a country by predicted yield and revenue.")
    parser.add_argument("--country", default="Pakistan")
    parser.add_argument("--year", type=int, default=None)
    parser.add_argument("--rain", type=float, default=None, help="mm per year (default: recent average)")
    parser.add_argument("--temp", type=float, default=None, help="degrees C (default: recent average)")
    parser.add_argument("--pesticides", type=float, default=None, help="tonnes (default: recent average)")
    args = parser.parse_args()

    try:
        results = core.rank_crops(args.country, args.rain, args.temp, args.pesticides, args.year)
    except ValueError as error:
        sys.exit(f"Error: {error}")

    used = core.inputs_used(args.country, args.rain, args.temp, args.pesticides, args.year)
    print(f"Country: {args.country} | year {used['year']} | rain {used['rain']:.0f} mm | "
          f"temp {used['temp']:.1f} C | pesticides {used['pesticides']:.0f} t\n")
    print(f"{'Rank':<5}{'Crop':<24}{'Yield t/ha':>11}{'Price $/t':>11}{'Revenue $/ha':>14}")
    for r in results:
        print(f"{r['rank_by_revenue']:<5}{r['crop']:<24}{r['yield_t_ha']:>11.2f}"
              f"{r['price_usd_per_tonne']:>11.0f}{r['revenue_usd_per_ha']:>14,}")
    best = results[0]
    print(f"\nBest estimated revenue: {best['crop']} (about ${best['revenue_usd_per_ha']:,} per hectare).")
    print("Note: prices are assumed placeholders; only the yield comes from the ML model.")


if __name__ == "__main__":
    main()
