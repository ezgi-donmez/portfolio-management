"""DS588 Phase 4, step 4: choose the competition version.

Grid declared in config_v2.json before the first run: 4 selection candidates x 3 cash sleeve
policies, all with the 2-point no-trade band and the v2 limits. The choice follows the Phase 3
walk-forward rule. Same 13 decisions, simulator, costs and TRY valuation as Phases 3 and 4.

Usage (from Phase4_EzgiDonmez):  python run_phase4_step4.py --project-root ../Phase1_EzgiDonmez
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

INITIAL_WEEKS, FOLD_WEEKS = 4, 3
SELECTION = {
    'A_v1.1': (p2.Config(), a4.InfoConfig(info_weight=0.0)),
    'B_info_floor': (p2.Config(), a4.InfoConfig(**FLOORS)),
    'C_short_2w': (replace(p2.Config(), short_weeks=2), a4.InfoConfig(info_weight=0.0)),
    'D_buffer_9': (p2.Config(), a4.InfoConfig(info_weight=0.0, buffer_rank=9)),
}
SLEEVES = ['try', 'switch', 'split_70_30']
PCFG = pol.PolicyConfig(mmf_sleeve=True, band=0.02, sleeve_both_markets=True)
BASE = 'A_v1.1 | try'

def selection_targets(md, info, decisions, cfg, icfg):
    """Algorithm targets in decision order (the buffer needs the previous selection)."""
    out, prev = {}, ()
    for d in decisions:
        r = a4.make_target_v2(md.prices, md.meta, p3.decision_time(d), info, cfg, icfg, md.no_trade, prev)
        w = r['target'].weight
        out[pd.Timestamp(d)] = w
        prev = tuple(a for a in w.index if not a.startswith('CASH:') and w[a] > 0)
    return out

def market_totals(w, meta):
    mk = meta.market.reindex(w.index)
    return {m: float(w[mk.eq(m)].sum()) for m in ['TR', 'US']}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root', default='../Phase1_EzgiDonmez')
    root = ap.parse_args().project_root
    out = HERE/'results'
    md = p3.load_market_data(root)
    info = s4.InfoData(root, list(md.prices.columns))
    decisions = p3.decision_mondays(md.prices)
    sim = p3.SimConfig(); cap = sim.initial_capital_try
    algo = {n: selection_targets(md, info, decisions, cfg, icfg) for n, (cfg, icfg) in SELECTION.items()}
    print('selection targets done', flush=True)
    targets, runs, sleeve_log, band_log = {}, {}, [], []
    for sel in SELECTION:
        for pol_name in SLEEVES:
            name = f'{sel} | {pol_name}'
            log = []
            targets[name] = {d: pol.add_cash_sleeve(w, md, d, info, PCFG, pol_name, SELECTION[sel][0], log) for d, w in algo[sel].items()}
            sleeve_log += [dict(variant=name, **x) for x in log]
            bt = pol.PolicyBacktest(md, sim, PCFG)
            runs[name] = bt.run(decisions, (lambda d, tg=targets[name]: tg[pd.Timestamp(d)]), name)
            band_log += [dict(variant=name, **x) for x in bt.band_log]
            print('run', name, flush=True)
    weekly_returns = pd.DataFrame({n: r.weekly()['return'] for n, r in runs.items()})
    choice, folds = p3.walk_forward_choices(weekly_returns, decisions, INITIAL_WEEKS, FOLD_WEEKS, base=BASE)
    bt = pol.PolicyBacktest(md, sim, PCFG)
    runs['walk_forward'] = bt.run(decisions, lambda d: targets[choice[pd.Timestamp(d)]][pd.Timestamp(d)], 'walk_forward')
    past = weekly_returns.dropna(how='all')
    growth_all = (1 + past.fillna(0)).prod() - 1
    competition_choice = growth_all[[BASE] + [c for c in growth_all.index if c != BASE]].idxmax()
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
    usd_share = pd.DataFrame(sleeve_log).groupby('variant').usd_share.mean()
    summary['sleeve_usd_share_avg'] = summary.portfolio.map(usd_share)
    summary.to_csv(out/'step4_summary.csv', index=False)
    weekly_returns.to_csv(out/'step4_weekly_returns.csv')
    folds.to_csv(out/'step4_walk_forward_choices.csv', index=False)
    p3.fold_table(list(runs.values()), decisions).to_csv(out/'step4_folds.csv', index=False)
    pd.DataFrame(sleeve_log).to_csv(out/'step4_sleeve_log.csv', index=False)
    pd.DataFrame(band_log).to_csv(out/'step4_band_log.csv', index=False)
    rows = [{'variant': n, 'decision': d.date().isoformat(), 'asset_id': a, 'weight': x}
            for n, tg in targets.items() for d, w in tg.items() for a, x in w.items() if x > 0]
    pd.DataFrame(rows).to_csv(out/'step4_targets.csv', index=False)

    checks = []
    tbills = md.meta.index[md.meta.market.eq('US') & md.meta.cash_proxy.astype(bool)]
    mmfs = md.meta.index[md.meta.market.eq('TR') & md.meta.cash_proxy.astype(bool)]
    ok = True
    for n, tg in targets.items():
        sel = n.split(' | ')[0]
        for d, w in tg.items():
            b = algo[sel][d]; ids = w.index.union(b.index)
            wa, ba = w.reindex(ids, fill_value=0.0), b.reindex(ids, fill_value=0.0)
            added = (wa - ba).drop(['CASH:TRY', 'CASH:USD'], errors='ignore')
            t_a, t_b = market_totals(wa, md.meta), market_totals(ba, md.meta)
            ok &= bool(np.isclose(wa.sum(), 1) and wa.min() >= -1e-12
                       and wa.drop(['CASH:TRY', 'CASH:USD'], errors='ignore').max() <= 0.15 + 1e-10
                       and all(0.2 - 1e-10 <= t_b[m] <= 0.5 + 1e-10 for m in t_b)
                       and all(0.2 - 1e-10 <= t_a[m] <= 0.8 + 1e-10 for m in t_a)
                       and added.min() >= -1e-12 and set(added[added > 1e-12].index) <= set(mmfs) | set(tbills))
    check(checks, 'v2 rules hold', ok, f'{len(targets)*len(decisions)} targets: sum 1, no negative weight, asset cap 15%, algorithm part 20%-50% per market, market totals 20%-80%, sleeve adds only money market funds and T-bill ETFs')
    s3 = pd.read_csv(out/'step3_summary.csv').set_index('portfolio').loc['v1.1 + sleeve + band 2pt', 'cumulative_return']
    s4_ = summary.set_index('portfolio').loc[BASE, 'cumulative_return']
    check(checks, 'Matches step 3', abs(s3 - s4_) < 1e-9, f'v1.1 + TRY sleeve + band: step 3 {s3:.4%}, step 4 {s4_:.4%}')
    same = all(algo['D_buffer_9'][pd.Timestamp(decisions[0])].equals(algo['A_v1.1'][pd.Timestamp(decisions[0])]) for _ in [0])
    check(checks, 'Buffer has no effect at the first decision', same, 'nothing is held yet on 29 Jun, so D equals A')
    d = pd.Timestamp(decisions[6]); cut = d - pd.Timedelta(days=3)
    md2 = p3.MarketData(md.prices, md.meta, md.no_trade, md.fx.where(md.fx.index <= cut, md.fx*3))
    a = pol.sleeve_candidates(md, d, info, PCFG)[2]; b = pol.sleeve_candidates(md2, d, info, PCFG)[2]
    check(checks, 'Switch rule uses only past exchange rates', a == b, 'USD/TRY x3 after the 10 Aug cutoff: identical switch inputs')
    c = min(float(r.batches.cash_after.min()) for n, r in runs.items() if '|' in n or n == 'walk_forward')
    check(checks, 'No borrowing', c > -1e-6, f'lowest TRY cash after any rebalancing {c:,.2f} TRY')
    err = summary.max_accounting_error_try.max()
    check(checks, 'Accounting identity', err < 1e-3, f'max daily accounting error {err:.2e} TRY')
    pd.DataFrame(checks).to_csv(out/'step4_verification.csv', index=False)
    (out/'step4_choice.json').write_text(json.dumps({'competition_choice': competition_choice,
        'rule': 'highest net growth over all 13 weeks, ties to the base', 'base': BASE,
        'growth_all_13_weeks': {k: float(v) for k, v in growth_all.sort_values(ascending=False).items()}}, indent=2), encoding='utf-8')
    cols = ['portfolio', 'cumulative_return', 'annualised_volatility', 'max_drawdown_daily', 'avg_weekly_turnover',
            'costs_pct_capital', 'avg_weight_cash', 'sleeve_usd_share_avg', 'contrib_currency']
    pd.set_option('display.width', 250)
    print(summary[cols].round(4).to_string(index=False)); print(folds.to_string(index=False))
    print('competition choice:', competition_choice)
    print(pd.read_csv(out/'step4_folds.csv').set_index('block').T.iloc[3:].astype(float).round(4).to_string())

if __name__ == '__main__':
    main()
