"""DS588 Phase 4, step 3: cash policy (money market sleeve) and no-trade band, on top of v1.1 and v2.

Variants declared before the first run (see README). Rows flagged post_hoc were added after
seeing results: the two 'US only' variants (idea from the step 2 results) and 'floor only +
sleeve + band', added after the first step 3 run to separate the floor from the information.

Usage (from Phase4_EzgiDonmez):  python run_phase4_step3.py --project-root ../Phase1_EzgiDonmez
"""
import argparse, json, sys
from dataclasses import asdict, replace
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'archive/v1.1_price_only'))
import phase2_algorithm as p2
import phase3_backtest as p3
import phase4_signals as s4
import phase4_algorithm as a4
import phase4_policy as pol
from run_phase4 import FLOORS, check

SELECTION = {'v1.1': None, 'v2': a4.InfoConfig(), 'v2_floor': a4.InfoConfig(**FLOORS),
             'floor_only': a4.InfoConfig(info_weight=0.0, **FLOORS),
             'v2_us_only': a4.InfoConfig(info_markets=('US',))}
P0 = pol.PolicyConfig()
SLEEVE = replace(P0, mmf_sleeve=True)
BAND2 = replace(P0, band=0.02)
BOTH2 = replace(P0, mmf_sleeve=True, band=0.02)
BOTH1 = replace(P0, mmf_sleeve=True, band=0.01)
VARIANTS = {   # name -> (selection, policy, post_hoc)
    'v1.1': ('v1.1', P0, False),
    'v1.1 + sleeve': ('v1.1', SLEEVE, False),
    'v1.1 + band 2pt': ('v1.1', BAND2, False),
    'v1.1 + sleeve + band 2pt': ('v1.1', BOTH2, False),
    'v1.1 + sleeve + band 1pt': ('v1.1', BOTH1, False),
    'v2 + sleeve + band 2pt': ('v2', BOTH2, False),
    'v2 floor + sleeve + band 2pt': ('v2_floor', BOTH2, False),
    'floor only + sleeve + band 2pt (added to complete the grid)': ('floor_only', BOTH2, True),
    'v2 US only (post hoc)': ('v2_us_only', P0, True),
    'v2 US only + sleeve + band 2pt (post hoc)': ('v2_us_only', BOTH2, True),
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root', default='../Phase1_EzgiDonmez')
    root = ap.parse_args().project_root
    out = HERE/'results'
    md = p3.load_market_data(root)
    info = s4.InfoData(root, list(md.prices.columns))
    decisions = p3.decision_mondays(md.prices)
    sim = p3.SimConfig(); cap = sim.initial_capital_try
    base = {}
    for name, icfg in SELECTION.items():
        if icfg is None:
            fn = lambda d: p2.make_target(md.prices, md.meta, p3.decision_time(d), p2.Config(), md.no_trade)['target'].weight
        else:
            fn = lambda d, icfg=icfg: a4.make_target_v2(md.prices, md.meta, p3.decision_time(d), info, p2.Config(), icfg, md.no_trade)['target'].weight
        base[name] = {pd.Timestamp(d): fn(d) for d in decisions}
        print('targets', name, flush=True)
    mmf_ids = md.meta.index[md.meta.market.eq('TR') & md.meta.cash_proxy.astype(bool)]
    runs, targets, bands = {}, {}, {}
    for name, (sel, pcfg, _) in VARIANTS.items():
        tg = {d: (pol.add_mmf_sleeve(w, md, d, info, pcfg) if pcfg.mmf_sleeve else w) for d, w in base[sel].items()}
        targets[name] = tg
        bt = pol.PolicyBacktest(md, sim, pcfg)
        runs[name] = bt.run(decisions, (lambda d, tg=tg: tg[pd.Timestamp(d)]), name)
        bands[name] = pd.DataFrame(bt.band_log)
        print('run', name, flush=True)
    bt = p3.Backtest(md, sim)
    ew = {pd.Timestamp(d): p3.equal_weight_target(md, d) for d in decisions}
    mm = {pd.Timestamp(d): p3.money_market_target(md, d) for d in decisions}
    first = pd.Timestamp(decisions[0])
    runs['equal_weight_weekly'] = bt.run(decisions, lambda d: ew[pd.Timestamp(d)], 'equal_weight_weekly')
    runs['buy_and_hold'] = bt.run(decisions, lambda d: ew[first] if pd.Timestamp(d) == first else None, 'buy_and_hold')
    runs['money_market_only'] = bt.run(decisions, lambda d: mm[pd.Timestamp(d)], 'money_market_only')
    rf = runs['money_market_only'].weekly()['return']
    summary = pd.DataFrame([p3.summarize(r, cap, rf) for r in runs.values()])
    summary.insert(1, 'post_hoc', summary.portfolio.map(lambda n: VARIANTS.get(n, (None, None, False))[2]))
    sleeve_w = {}
    for name in VARIANTS:
        w = runs[name].weekly(); d = runs[name].daily
        held = pd.DataFrame(index=w.index)
        sleeve_w[name] = np.nan
    summary.to_csv(out/'step3_summary.csv', index=False)
    pd.DataFrame({n: r.weekly()['return'] for n, r in runs.items()}).to_csv(out/'step3_weekly_returns.csv')
    p3.fold_table(list(runs.values()), decisions).to_csv(out/'step3_folds.csv', index=False)
    pd.concat({n: b for n, b in bands.items() if len(b)}, names=['variant']).to_csv(out/'step3_band_log.csv')
    rows = [{'variant': n, 'decision': d.date().isoformat(), 'asset_id': a, 'weight': x}
            for n, tg in targets.items() for d, w in tg.items() for a, x in w.items() if x > 0]
    pd.DataFrame(rows).to_csv(out/'step3_targets.csv', index=False)

    checks = []
    ok = True
    for n, (sel, pcfg, _) in VARIANTS.items():
        for d, w in targets[n].items():
            b = base[sel][d]; ids = w.index.union(b.index)
            wa, ba = w.reindex(ids, fill_value=0.0), b.reindex(ids, fill_value=0.0)
            mk = md.meta.market.reindex(ids); added = (wa - ba).drop(['CASH:TRY', 'CASH:USD'], errors='ignore')
            ok &= bool(np.isclose(wa.sum(), 1) and wa.min() >= -1e-12 and wa[mk.isin(['TR', 'US'])].max() <= 0.15 + 1e-10
                       and all(0.2 - 1e-10 <= ba[mk.eq(m)].sum() <= 0.5 + 1e-10 for m in ['TR', 'US'])
                       and added.min() >= -1e-12 and set(added[added > 1e-12].index) <= set(mmf_ids))
    check(checks, 'Step 3 targets respect the rules', ok, f'{len(VARIANTS)*len(decisions)} targets: sum 1, no negative weight, asset cap 15%; the algorithm part keeps each market at 20% to 50%; the sleeve only adds money market funds')
    s = summary.set_index('portfolio')
    check(checks, 'Policy off reproduces v1.1', abs(s.loc['v1.1', 'cumulative_return'] - 0.0158098203718981) < 1e-12,
          f"v1.1 through the policy simulator: {s.loc['v1.1', 'cumulative_return']:.6%}")
    c = min(float(r.batches.cash_after.min()) for n, r in runs.items() if n in VARIANTS)
    check(checks, 'No borrowing', c > -1e-6, f'lowest TRY cash after any rebalancing {c:,.2f} TRY')
    err = summary.max_accounting_error_try.max()
    check(checks, 'Accounting identity', err < 1e-3, f'max daily accounting error {err:.2e} TRY')
    sw = summary.set_index('portfolio').avg_weight_cash
    check(checks, 'Sleeve invests the cash', sw['v1.1 + sleeve'] < 0.05, f"average TRY cash: v1.1 {sw['v1.1']:.1%}, with sleeve {sw['v1.1 + sleeve']:.1%}")
    pd.DataFrame(checks).to_csv(out/'step3_verification.csv', index=False)
    cols = ['portfolio', 'post_hoc', 'cumulative_return', 'annualised_volatility', 'max_drawdown_daily',
            'avg_weekly_turnover', 'costs_pct_capital', 'avg_weight_cash', 'contrib_tr_assets', 'contrib_us_assets_usd', 'contrib_currency']
    pd.set_option('display.width', 250)
    print(summary[cols].round(4).to_string(index=False))
    print(pd.read_csv(out/'step3_folds.csv').set_index('block').T.round(4).to_string())
    print(pd.read_csv(out/'step3_band_log.csv').groupby('variant')[['assets_held_by_band', 'weight_not_traded']].mean().round(3).to_string())

if __name__ == '__main__':
    main()
