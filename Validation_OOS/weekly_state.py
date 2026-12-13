"""DS588: weekly state of each portfolio for the Phase 5 replay page.

For every Friday after a decision: portfolio value (TRY, from 1,000,000), weekly return,
actual market weights and idle cash by currency (actual holdings, not targets).
Same code, data and simulator as run_validation_oos.py; nothing is re-tuned and
no earlier results file is changed.

Usage (from this folder):  python weekly_state.py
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

def runs_for(md, info):
    decisions = p3.decision_mondays(md.prices); sim = p3.SimConfig(); first = pd.Timestamp(decisions[0])
    plain = p3.Backtest(md, sim)
    ew = {pd.Timestamp(d): p3.equal_weight_target(md, d) for d in decisions}
    a11 = R.selection_targets(md, info, decisions, *R.SELECTION['A_v1.1'])
    cfg, icfg = R.SELECTION['B_info_floor']
    b = R.selection_targets(md, info, decisions, cfg, icfg)
    v2 = {d: pol.add_cash_sleeve(w, md, d, info, R.PCFG, 'try', cfg, []) for d, w in b.items()}
    return {'improved_algorithm': pol.PolicyBacktest(md, sim, R.PCFG).run(decisions, lambda d: v2[pd.Timestamp(d)], 'v2'),
            'algorithm': plain.run(decisions, lambda d: a11[pd.Timestamp(d)], 'v11'),
            'equal_weight_weekly': plain.run(decisions, lambda d: ew[pd.Timestamp(d)], 'ew'),
            'buy_and_hold': plain.run(decisions, lambda d: ew[first] if pd.Timestamp(d) == first else None, 'bh')}

def main():
    out = HERE/'results_market_split'; out.mkdir(exist_ok=True); rows = []
    for period, root in RUNS.items():
        md = p3.load_market_data(str(root)); info = s4.InfoData(str(root), list(md.prices.columns))
        for n, r in runs_for(md, info).items():
            w = r.weekly()
            for f, x in w.iterrows():
                rows.append(dict(period=period, portfolio=n, friday=str(pd.Timestamp(f).date()), value_try=x.value,
                                 weekly_return=x['return'], weight_tr=x.weight_tr, weight_us=x.weight_us,
                                 cash_try=x.weight_cash_try, cash_usd=x.weight_cash_usd))
    t = pd.DataFrame(rows); t.to_csv(out/'weekly_state.csv', index=False)
    last = t.groupby(['period', 'portfolio']).value_try.last()/1e6 - 1
    print((last*100).round(2).to_string())

if __name__ == '__main__':
    main()
