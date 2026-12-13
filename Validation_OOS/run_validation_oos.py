"""DS588: out-of-sample validation of the frozen algorithms (v1.1 and v2.0-competition).

Nothing is re-tuned. The code, settings, costs and simulator are imported unchanged from
Phase3/Phase4; only the data folder changes. Earlier results folders are not touched.

Usage (from this folder):
  python run_validation_oos.py --project-root ../Phase1_OOS --out results_oos
  python run_validation_oos.py --project-root ../Phase1_EzgiDonmez --out <tmp>   (reproduction check)
"""
import argparse, json, sys
from pathlib import Path
import pandas as pd

P4 = Path(__file__).resolve().parent.parent/'Phase4_EzgiDonmez'
sys.path.insert(0, str(P4)); sys.path.insert(0, str(P4/'archive/v1.1_price_only'))
import phase3_backtest as p3
import phase4_signals as s4
import phase4_policy as pol
import run_phase4_step4 as R

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project-root', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    md = p3.load_market_data(a.project_root)
    info = s4.InfoData(a.project_root, list(md.prices.columns))
    decisions = p3.decision_mondays(md.prices)
    sim = p3.SimConfig(); cap = sim.initial_capital_try
    algo = {n: R.selection_targets(md, info, decisions, cfg, icfg) for n, (cfg, icfg) in R.SELECTION.items()}
    runs, targets, band_log, sleeve_log = {}, {}, [], []
    for sel in R.SELECTION:                      # same 12-variant grid as Phase 4 step 4
        for pname in R.SLEEVES:
            name = f'{sel} | {pname}'; log = []
            targets[name] = {d: pol.add_cash_sleeve(w, md, d, info, R.PCFG, pname, R.SELECTION[sel][0], log) for d, w in algo[sel].items()}
            sleeve_log += [dict(variant=name, **x) for x in log]
            bt = pol.PolicyBacktest(md, sim, R.PCFG)
            runs[name] = bt.run(decisions, (lambda d, tg=targets[name]: tg[pd.Timestamp(d)]), name)
            band_log += [dict(variant=name, **x) for x in bt.band_log]
    plain = p3.Backtest(md, sim)
    ew = {pd.Timestamp(d): p3.equal_weight_target(md, d) for d in decisions}
    mm = {pd.Timestamp(d): p3.money_market_target(md, d) for d in decisions}
    first = pd.Timestamp(decisions[0])
    runs['v1.1 (no sleeve, no band)'] = plain.run(decisions, lambda d: algo['A_v1.1'][pd.Timestamp(d)], 'v1.1 (no sleeve, no band)')
    runs['equal_weight_weekly'] = plain.run(decisions, lambda d: ew[pd.Timestamp(d)], 'equal_weight_weekly')
    runs['buy_and_hold'] = plain.run(decisions, lambda d: ew[first] if pd.Timestamp(d) == first else None, 'buy_and_hold')
    runs['money_market_only'] = plain.run(decisions, lambda d: mm[pd.Timestamp(d)], 'money_market_only')
    rf = runs['money_market_only'].weekly()['return']
    summary = pd.DataFrame([p3.summarize(r, cap, rf) for r in runs.values()])
    summary.to_csv(out/'summary.csv', index=False)
    pd.DataFrame({n: r.weekly()['return'] for n, r in runs.items()}).to_csv(out/'weekly_returns.csv')
    pd.DataFrame({n: r.daily['value'] for n, r in runs.items()}).to_csv(out/'daily_values.csv')
    pd.concat([r.trades.assign(portfolio=n) for n, r in runs.items() if len(r.trades)]).to_csv(out/'trades.csv', index=False)
    pd.DataFrame(band_log).to_csv(out/'band_log.csv', index=False)
    pd.DataFrame(sleeve_log).to_csv(out/'sleeve_log.csv', index=False)
    rows = [{'variant': n, 'decision': d.date().isoformat(), 'asset_id': k, 'weight': x}
            for n, tg in list(targets.items()) + [('v1.1 (no sleeve, no band)', algo['A_v1.1'])] for d, w in tg.items() for k, x in w.items() if x > 0]
    pd.DataFrame(rows).to_csv(out/'targets.csv', index=False)
    (out/'run_info.json').write_text(json.dumps({'project_root': a.project_root, 'decisions': [d.date().isoformat() for d in decisions],
        'data_from': str(md.prices.index.min().date()), 'data_to': str(md.prices.index.max().date()),
        'frozen': 'v1.1 = A_v1.1 no sleeve no band; v2.0-competition = B_info_floor | try (band 2pt, v2 limits)'}, indent=2))
    cols = ['portfolio', 'cumulative_return', 'annualised_volatility', 'max_drawdown_daily', 'avg_weekly_turnover', 'costs_pct_capital', 'avg_weight_cash']
    pd.set_option('display.width', 250)
    print('decisions', [d.date().isoformat() for d in decisions])
    print(summary[cols].round(4).to_string(index=False))

if __name__ == '__main__':
    main()
