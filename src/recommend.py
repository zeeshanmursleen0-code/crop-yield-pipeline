"""
recommend.py  -  which crop should be planted in a US state?

The saved Pipeline predicts the revenue per acre of every crop grown recently in that state,
and the crops are ranked from best to worst.

    python src/recommend.py --state IA
    python src/recommend.py --state TX --year 2025 --acres 500000

REMEMBER: revenue = yield x price. It is NOT profit (costs such as seed, fuel and labour are not in the data).
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "webapp"))  # core.py lives in webapp/ so the web app can reuse it
import core  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Rank crops for a US state by predicted revenue per acre.")
    parser.add_argument("--state", default="IA", help="two-letter state code, e.g. IA, TX, CA")
    parser.add_argument("--year", type=int, default=None, help="default: the latest year in the data")
    parser.add_argument("--acres", type=float, default=None, help="harvested acres (default: typical for each crop)")
    args = parser.parse_args()

    try:
        results = core.rank_crops(args.state, args.year, args.acres)
    except ValueError as error:
        sys.exit(f"Error: {error}")

    name = core.list_states()[args.state.upper()]
    print(f"State: {name}\n")
    print(f"{'Rank':<6}{'Crop':<12}{'Predicted $/acre':>18}{'Recent average $/acre':>24}")
    for r in results:
        print(f"{r['rank']:<6}{r['crop']:<12}{r['predicted_revenue_usd_per_acre']:>18,}"
              f"{r['recent_avg_revenue_usd_per_acre']:>24,}")
    best = results[0]
    print(f"\nHighest predicted revenue: {best['crop']} (about ${best['predicted_revenue_usd_per_acre']:,} per acre).")
    print("Note: revenue is not profit - costs are not in the data.")


if __name__ == "__main__":
    main()