"""DS588: split a frozen backtest into calendar quarters and label each quarter by what the markets did.

Nothing is re-run or re-tuned: this only reads the weekly returns written by run_validation_oos.py
and the prices of the same data folder.

Rule (fixed before looking at the algorithm's results):
  - Quarters of 13 weekly decisions (same length as the Phase 3 window).
  - Market proxies: BIST 30 exchange-traded fund (TR:BOE, TRY) and SPY (USD), USD/TRY.
  - A quarter is "both rising" if BIST 30 in USD > 0 and SPY in USD > 0,
    "both falling" if both < 0, otherwise "mixed".

Usage (from this folder):
  python regime_split.py --project-root ../Phase1_2024 --results results_2024
"""
import argparse
from pathlib import Path
import pandas as pd

PORTFOLIOS = {"B_info_floor | try": "improved_algorithm",
              "v1.1 (no sleeve, no band)": "algorithm",
              "equal_weight_weekly": "equal_weight_weekly",
              "buy_and_hold": "buy_and_hold",
              "money_market_only": "money_market_only"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-root", required=True); ap.add_argument("--results", required=True)
    a = ap.parse_args(); res = Path(a.results); proc = Path(a.project_root) / "Data" / "Processed"

    wr = pd.read_csv(res / "weekly_returns.csv", index_col="friday", parse_dates=True).iloc[1:]
    wr = wr[list(PORTFOLIOS)].rename(columns=PORTFOLIOS)
    px = pd.read_csv(proc / "universe_prices_wide.csv", index_col="date", parse_dates=True, usecols=["date", "TR:BOE", "US:SPY"])
    fx = pd.read_csv(proc / "fx_usdtry.csv", index_col="date", parse_dates=True)["usdtry"]
    fridays = wr.index.insert(0, wr.index[0] - pd.Timedelta(weeks=1))
    m = pd.concat([px, fx], axis=1).sort_index().ffill().reindex(fridays, method="ffill")

    rows = []
    for q, w in wr.groupby(wr.index.to_period("Q")):
        start, end = w.index[0] - pd.Timedelta(weeks=1), w.index[-1]
        g = lambda c: m.loc[end, c] / m.loc[start, c] - 1
        fx_r, bist_try, spy_usd = g("usdtry"), g("TR:BOE"), g("US:SPY")
        bist_usd = (1 + bist_try) / (1 + fx_r) - 1
        regime = "both rising" if bist_usd > 0 and spy_usd > 0 else "both falling" if bist_usd < 0 and spy_usd < 0 else "mixed"
        row = dict(quarter=str(q), weeks=len(w), regime=regime,
                   bist30_try=bist_try, bist30_usd=bist_usd, spy_usd=spy_usd,
                   spy_try=(1 + spy_usd) * (1 + fx_r) - 1, usdtry=fx_r)
        row.update({c: (1 + w[c]).prod() - 1 for c in w.columns})
        row["capture_vs_equal_weight"] = row["improved_algorithm"] / row["equal_weight_weekly"] if row["equal_weight_weekly"] > 0 else float("nan")
        rows.append(row)
    out = pd.DataFrame(rows)
    full = {c: (1 + wr[c]).prod() - 1 for c in wr.columns}
    out.to_csv(res / "regime_quarters.csv", index=False)
    pct = lambda x: f"{x:+.1%}"
    fmt = {c: pct for c in out.columns if c not in ("quarter", "weeks", "regime", "capture_vs_equal_weight")}
    pd.set_option("display.width", 250)
    print(out.to_string(index=False, formatters=fmt))
    print("\nWhole period:", {k: f"{v:+.1%}" for k, v in full.items()})
    print(f"Saved {res / 'regime_quarters.csv'}")


if __name__ == "__main__":
    main()
