"""DS588 records: weekly portfolio announcements, holdings and performance record.

The Phase 5 real-time competition did not take place. This script rebuilds, from files the frozen
algorithms already wrote, the records the brief asks the competition to produce:

  weekly_announcements.md / .csv   one announcement per decision of the unseen Oct-Nov 2026 period,
                                   for the archived competition version (improved algorithm,
                                   v2.0-competition), in the format of the brief
  holdings_record.csv              units held after each decision's trades (improved and price-only)
  performance_record.csv           weekly value, return, cumulative return, drawdown, traded value
                                   and costs for every portfolio in all three evaluation periods
  performance_summary.csv          one row per period and portfolio (return, volatility, drawdown,
                                   turnover, costs, market weights, contributions)

Nothing is re-simulated: every number is read from Phase4_EzgiDonmez/results and Validation_OOS.
Run from this folder:  python make_records.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OOS = ROOT / "Validation_OOS/results_oos"
Y24 = ROOT / "Validation_OOS/results_2024"
P4 = ROOT / "Phase4_EzgiDonmez/results"

IMPROVED = "B_info_floor | try"            # archived v2.0-competition
ALGORITHM = "v1.1 (no sleeve, no band)"    # archived price-only v1.1
NAMES = {
    "improved_algorithm": "Improved algorithm (v2.0-competition)",
    "algorithm": "Algorithm, price only (v1.1)",
    "equal_weight_weekly": "Equal weight, weekly rebalanced",
    "buy_and_hold": "Equal weight, buy and hold",
    "money_market_only": "Money market funds only (reference)",
}
PERIODS = {
    "development_2026": (P4 / "step3_weekly_returns.csv", P4 / "step3_summary.csv", None,
                         {"improved_algorithm": "v2 floor + sleeve + band 2pt", "algorithm": "v1.1"}),
    "unseen_oct_nov_2026": (OOS / "weekly_returns.csv", OOS / "summary.csv", OOS / "trades.csv",
                            {"improved_algorithm": IMPROVED, "algorithm": ALGORITHM}),
    "unseen_2024": (Y24 / "weekly_returns.csv", Y24 / "summary.csv", Y24 / "trades.csv",
                    {"improved_algorithm": IMPROVED, "algorithm": ALGORITHM}),
}
for _, _, _, m in PERIODS.values():
    m.update({k: k for k in ["equal_weight_weekly", "buy_and_hold", "money_market_only"]})


def pct(x, d=2):
    return f"{x * 100:.{d}f}%"


# ----------------------------------------------------------------- instruments (names, markets)
inst = pd.read_csv(ROOT / "Phase1_OOS/Data/Processed/instruments.csv",
                   usecols=["asset_id", "market", "name", "fund_type", "category"]).set_index("asset_id")
CAT = {"money_market": "Money market fund", "participation": "Participation fund", "bond": "Bond fund",
       "flexible": "Flexible fund", "equity_tr": "Equity fund (Türkiye)", "equity_foreign": "Foreign equity fund",
       "fund_of_funds": "Fund of funds", "gold": "Gold fund", "mixed": "Mixed fund", "other": "Other fund",
       "byf_equity_tr": "ETF (BYF), Turkish equity", "byf_other": "ETF (BYF), other", "byf_gold": "ETF (BYF), gold",
       "byf_participation": "ETF (BYF), participation", "us_etf": "US-listed ETF"}


def describe(aid):
    if aid in inst.index:
        r = inst.loc[aid]
        return str(r["name"]).strip(), ("Türkiye" if r["market"] == "TR" else "United States"), CAT.get(r["category"], r["category"])
    return aid, ("Türkiye" if aid.startswith("TR:") else "United States"), ""


# ----------------------------------------------------------------- weekly announcements (unseen 2026)
tg = pd.read_csv(OOS / "targets.csv")
tg = tg[tg.variant == IMPROVED]
sleeve = pd.read_csv(OOS / "sleeve_log.csv").query("variant == @IMPROVED").set_index("decision")
band = pd.read_csv(OOS / "band_log.csv").query("variant == @IMPROVED").set_index("decision")
wr = pd.read_csv(OOS / "weekly_returns.csv", parse_dates=["friday"])

rows, md = [], []
md.append("# Weekly portfolio announcements, 28 September to 27 November 2026\n")
md.append("Developer: Ezgi Dönmez. Algorithm version: **v2.0-competition** (`Phase4_EzgiDonmez/archive/v2_competition/`, "
          "`config_v2.json`), frozen on 28 November 2026.\n")
md.append("> **Retrospective record.** The Phase 5 real-time competition did not take place, so these announcements were not "
          "submitted live. They are the targets the archived algorithm produced for the nine decisions of the unseen period, "
          "whose TEFAS data was downloaded on 30 November 2026, after the freeze (`Validation_OOS/run_validation_oos.py`). "
          "The announcement text was generated on 13 December 2026 by `Records/make_records.py`; weights, cutoffs and "
          "sleeve values are copied from `Validation_OOS/results_oos/`. Weights are target weights; actual holdings differ "
          "because of execution prices, the no-trade band and price drift (see `holdings_record.csv`).\n")
md.append("Execution rule: US ETFs and BYFs at Monday's close, TEFAS mutual funds at the next unit price; "
          "costs 0.10% (US ETFs, BYFs), 0% (TEFAS mutual funds), 0.20% per USD/TRY conversion.\n")

prev = set()
decisions = sorted(tg.decision.unique())
for k, d in enumerate(decisions):
    dd = pd.Timestamp(d)
    t = tg[tg.decision == d].copy()
    t["name"], t["market"], t["type"] = zip(*t.asset_id.map(describe))
    t = t.sort_values(["market", "weight"], ascending=[False, False])
    w_tr = t.loc[t.market == "Türkiye", "weight"].sum()
    w_us = t.loc[t.market == "United States", "weight"].sum()
    cash_try = max(0.0, 1.0 - t.weight.sum())
    cutoff = sleeve.loc[d, "cutoff"] if d in sleeve.index else (dd - pd.Timedelta(days=3)).date().isoformat()
    window_end = (dd + pd.Timedelta(days=4)).date().isoformat()
    now = set(t.asset_id)
    added, dropped = sorted(now - prev), sorted(prev - now)
    sl = sleeve.loc[d] if d in sleeve.index else None
    bd = band.loc[d] if d in band.index else None

    md.append(f"\n## Announcement {k + 1}: decision Monday {d}\n")
    md.append(f"- Latest available data: Friday {cutoff} close (TEFAS unit prices and US closes of that day)")
    md.append(f"- Effective decision window: {d} to {window_end}")
    md.append(f"- Algorithm version: v2.0-competition (unchanged)")
    md.append(f"- Submission: retrospective, generated 13 December 2026\n")
    md.append("| Holding | Name | Type | Market | Weight |")
    md.append("|---|---|---|---|---:|")
    for _, r in t.iterrows():
        md.append(f"| {r.asset_id} | {r['name']} | {r['type']} | {r.market} | {pct(r.weight)} |")
        rows.append(dict(decision=d, data_cutoff=cutoff, window_end=window_end, holding=r.asset_id, name=r["name"],
                         type=r["type"], market=r.market, weight=round(r.weight, 6)))
    md.append(f"| **Türkiye total** | | | | **{pct(w_tr)}** |")
    md.append(f"| **United States total** | | | | **{pct(w_us)}** |")
    md.append(f"| Cash, TRY | | | | {pct(cash_try)} |")
    md.append(f"| Cash, USD | | | | {pct(0.0)} |")
    md.append(f"| **Total** | | | | **{pct(w_tr + w_us + cash_try)}** |")
    for name, val in [("TOTAL_TR", w_tr), ("TOTAL_US", w_us), ("CASH_TRY", cash_try), ("CASH_USD", 0.0)]:
        rows.append(dict(decision=d, data_cutoff=cutoff, window_end=window_end, holding=name, name="", type="total",
                         market="", weight=round(val, 6)))

    expl = [f"{(t.market == 'Türkiye').sum()} Turkish and {(t.market == 'United States').sum()} US holdings."]
    if sl is not None:
        expl.append(f"Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): "
                    f"{pct(sl['sleeve'])} of the portfolio; median TRY money market 4-week return at the cutoff "
                    f"{pct(sl['try_mmf_4w'])}.")
    if bd is not None:
        expl.append(f"No-trade band: {int(bd['assets_held_by_band'])} positions left unchanged because their target was within "
                    f"2 points of the drifted weight ({pct(bd['weight_not_traded'])} of the portfolio not traded).")
    if k == 0:
        expl.append("First decision of the period: portfolio built from cash.")
    else:
        expl.append(f"Changes against the previous week: added {', '.join(added) if added else 'none'}; "
                    f"removed {', '.join(dropped) if dropped else 'none'}.")
    expl.append("Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new "
                "money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.")
    md.append("\n**Signals and changes.** " + " ".join(expl))
    week = wr[wr.friday == pd.Timestamp(window_end)]
    if len(week):
        md.append(f"\n*Recorded after the week (not part of the announcement):* net return {pct(week[IMPROVED].iloc[0])} "
                  f"against {pct(week['equal_weight_weekly'].iloc[0])} for the weekly equal-weight benchmark.")
    prev = now

(HERE / "weekly_announcements.md").write_text("\n".join(md) + "\n", encoding="utf-8")
pd.DataFrame(rows).to_csv(HERE / "weekly_announcements.csv", index=False)

# ----------------------------------------------------------------- holdings record (units after trades)
hold = []
for period, (_, _, trades_path, mp) in PERIODS.items():
    if trades_path is None:
        continue
    tr = pd.read_csv(trades_path)
    for key in ["improved_algorithm", "algorithm"]:
        x = tr[tr.portfolio == mp[key]].copy()
        x["signed"] = np.where(x.side.str.lower() == "sell", -x.units, x.units)
        x = x[x.side.str.lower().isin(["buy", "sell"])]
        piv = x.pivot_table(index="decision", columns="asset_id", values="signed", aggfunc="sum").fillna(0).sort_index()
        units = piv.cumsum()
        long = units.stack().rename("units_held").reset_index()
        long = long[long.units_held.abs() > 1e-9]
        long.insert(0, "portfolio", NAMES[key])
        long.insert(0, "period", period)
        hold.append(long)
pd.concat(hold).to_csv(HERE / "holdings_record.csv", index=False, float_format="%.6f")

# ----------------------------------------------------------------- weekly performance record
perf = []
for period, (wr_path, _, trades_path, mp) in PERIODS.items():
    w = pd.read_csv(wr_path, parse_dates=["friday"])
    tr = pd.read_csv(trades_path, usecols=["portfolio", "decision", "value_try", "cost_try"]) if trades_path else None
    for key, col in mp.items():
        r = w[col].fillna(0.0)
        v = 1e6 * (1 + r).cumprod()
        df = pd.DataFrame({"period": period, "portfolio": NAMES[key], "friday": w.friday.dt.date,
                           "value_try": v.round(2), "weekly_return": w[col].round(6),
                           "cumulative_return": (v / 1e6 - 1).round(6),
                           "drawdown_from_peak": (v / v.cummax() - 1).round(6)})
        if tr is not None:
            t = tr[tr.portfolio == col].copy()
            t["friday"] = (pd.to_datetime(t.decision) + pd.Timedelta(days=4)).dt.date
            g = t.groupby("friday").agg(traded_value_try=("value_try", lambda s: s.abs().sum()),
                                        costs_try=("cost_try", "sum"))
            df = df.merge(g, left_on="friday", right_index=True, how="left")
            df[["traded_value_try", "costs_try"]] = df[["traded_value_try", "costs_try"]].fillna(0).round(2)
        perf.append(df)
pd.concat(perf).to_csv(HERE / "performance_record.csv", index=False)

# ----------------------------------------------------------------- period summary
cols = {"cumulative_return": "net_return", "annualised_volatility": "annual_volatility",
        "max_drawdown_daily": "largest_daily_fall", "worst_week": "worst_week", "avg_weekly_turnover": "avg_weekly_turnover",
        "costs_pct_capital": "costs_share_of_capital", "avg_weight_tr": "avg_weight_tr", "avg_weight_us": "avg_weight_us",
        "avg_weight_cash": "avg_weight_cash", "contrib_tr_assets": "contrib_turkish_assets",
        "contrib_us_assets_usd": "contrib_us_assets_usd", "contrib_currency": "contrib_usdtry",
        "contrib_costs": "contrib_costs"}
summ = []
for period, (_, sum_path, _, mp) in PERIODS.items():
    s = pd.read_csv(sum_path).set_index("portfolio")
    for key, col in mp.items():
        row = {"period": period, "portfolio": NAMES[key], "weeks": int(s.loc[col, "weeks"])}
        row.update({new: round(float(s.loc[col, old]), 6) for old, new in cols.items()})
        summ.append(row)
pd.DataFrame(summ).to_csv(HERE / "performance_summary.csv", index=False)

print("wrote", ", ".join(p.name for p in sorted(HERE.glob("*.*")) if p.suffix in {".md", ".csv"}))
