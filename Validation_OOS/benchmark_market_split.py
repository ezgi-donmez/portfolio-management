"""DS588: market split (Türkiye / US / cash) of the two required benchmarks.

The brief asks to state the market allocations of the equal-weight benchmarks.
Same code, data and simulator as run_validation_oos.py; nothing is re-tuned and no
earlier results file is changed. Output goes to a new folder.

Usage (from this folder):
  python benchmark_market_split.py
"""
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
P4 = HERE.parent/'Phase4_EzgiDonmez'
sys.path.insert(0, str(P4)); sys.path.insert(0, str(P4/'archive/v1.1_price_only'))
import phase3_backtest as p3
import phase4_signals as s4
import phase4_policy as pol
import run_phase4_step4 as R

RUNS = {'historical': HERE.parent/'Phase1_EzgiDonmez', 'validation': HERE.parent/'Phase1_OOS'}
V2 = ('B_info_floor', 'try')

def split(md, info, period):
    decisions = p3.decision_mondays(md.prices)
    sim = p3.SimConfig(); first = pd.Timestamp(decisions[0])
    ew = {pd.Timestamp(d): p3.equal_weight_target(md, d) for d in decisions}
    plain = p3.Backtest(md, sim)
    runs = {'equal_weight_weekly': plain.run(decisions, lambda d: ew[pd.Timestamp(d)], 'ew'),
            'buy_and_hold': plain.run(decisions, lambda d: ew[first] if pd.Timestamp(d) == first else None, 'bh')}
    cfg, icfg = R.SELECTION[V2[0]]
    algo = R.selection_targets(md, info, decisions, cfg, icfg)
    tg = {d: pol.add_cash_sleeve(w, md, d, info, R.PCFG, V2[1], cfg, []) for d, w in algo.items()}
    runs['improved_algorithm'] = pol.PolicyBacktest(md, sim, R.PCFG).run(decisions, lambda d: tg[pd.Timestamp(d)], 'v2')
    tsplit = []
    for d, x in tg.items():
        ids = [k for k in x.index if not k.startswith('CASH')]
        mmf = md.meta.cash_proxy.reindex(ids).fillna(False).astype(bool).to_numpy()
        mk = md.meta.market.reindex(ids).to_numpy()
        tsplit.append(dict(period=period, decision=str(pd.Timestamp(d).date()), tr_money_market=x[ids][mmf].sum(),
                           tr_other=x[ids][(~mmf) & (mk == 'TR')].sum(), us=x[ids][mk == 'US'].sum()))
    rows = []
    for n, r in runs.items():
        w = r.weekly().iloc[1:]                    # skip the starting Friday (all cash)
        for f, x in w.iterrows():
            rows.append(dict(period=period, portfolio=n, friday=str(pd.Timestamp(f).date()) if not isinstance(f, str) else f,
                             weight_tr=x.weight_tr, weight_us=x.weight_us,
                             weight_cash=x.weight_cash_try + x.weight_cash_usd))
    counts = []
    for d, w in ew.items():
        ids = w.drop(['CASH:TRY', 'CASH:USD']).index
        m = md.meta.market.reindex(ids)
        counts.append(dict(period=period, decision=str(d.date()), n_tr=int((m == 'TR').sum()), n_us=int((m == 'US').sum())))
    return rows, counts, tsplit

def main():
    out = HERE/'results_market_split'; out.mkdir(exist_ok=True)
    rows, counts, ts = [], [], []
    for period, root in RUNS.items():
        md = p3.load_market_data(str(root)); info = s4.InfoData(str(root), list(md.prices.columns))
        r, c, t = split(md, info, period); rows += r; counts += c; ts += t
    pd.DataFrame(ts).to_csv(out/'improved_target_split.csv', index=False)
    w = pd.DataFrame(rows); c = pd.DataFrame(counts)
    w.to_csv(out/'weekly_market_split.csv', index=False); c.to_csv(out/'eligible_counts.csv', index=False)
    s = w.groupby(['period', 'portfolio'])[['weight_tr', 'weight_us', 'weight_cash']].agg(['mean', 'min', 'max'])
    s.columns = ['_'.join(x) for x in s.columns]; s.round(4).to_csv(out/'summary_market_split.csv')
    print(s.round(3).to_string()); print(c.groupby('period')[['n_tr', 'n_us']].agg(['min', 'max']))

if __name__ == '__main__':
    main()
