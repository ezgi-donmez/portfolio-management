"""DS588 Phase 4, step 2: first controlled comparison of the extension with v1.1.

Same 13 weekly decisions, same simulator, costs, execution timing and TRY valuation as Phase 3
(archive/v1.1_price_only/phase3_backtest.py, SimConfig defaults). Variants were declared in
diagnostics/README.md before this script was first run.

Usage (from Phase4_EzgiDonmez):  python run_phase4.py --project-root ../Phase1_EzgiDonmez
"""
import argparse, json, sys, time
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

FLOORS = dict(us_min_dollar_volume=100_000.0, tr_min_aum_try=100_000_000.0)
VARIANTS = {   # name -> InfoConfig, or None for the archived v1.1 code path
    'v1.1_price_only': None,
    'v2_info': a4.InfoConfig(),
    'v2_info_weight_0.5': a4.InfoConfig(info_weight=0.5),
    'liquidity_floor_only': a4.InfoConfig(info_weight=0.0, **FLOORS),
    'v2_info_plus_floor': a4.InfoConfig(**FLOORS),
}

def check(rows, name, ok, details):
    rows.append({'test': name, 'status': 'PASS' if ok else 'FAIL', 'details': details})
    print(('PASS ' if ok else 'FAIL ') + name + ': ' + details, flush=True)

def target_fn(md, info, icfg):
    if icfg is None:
        return lambda d: p2.make_target(md.prices, md.meta, p3.decision_time(d), p2.Config(), md.no_trade)['target'].weight
    return lambda d: a4.make_target_v2(md.prices, md.meta, p3.decision_time(d), info, p2.Config(), icfg, md.no_trade)['target'].weight

def bridge(base, new):
    """Approximate attribution of new - base (both summarize() rows) into allocation and selection."""
    out = {}
    for m, c in [('TR', 'contrib_tr_assets'), ('US', 'contrib_us_assets_usd')]:
        wb, wn = base['avg_weight_' + m.lower()], new['avg_weight_' + m.lower()]
        rb, rn = base[c]/wb, new[c]/wn
        out[m + ' allocation'] = (wn - wb)*rb
        out[m + ' selection'] = wn*(rn - rb)
    out['Currency'] = new.contrib_currency - base.contrib_currency
    out['Costs'] = new.contrib_costs - base.contrib_costs
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root', default='../Phase1_EzgiDonmez')
    root = ap.parse_args().project_root
    out = HERE/'results'; out.mkdir(exist_ok=True)
    md = p3.load_market_data(root)
    info = s4.InfoData(root, list(md.prices.columns))
    decisions = p3.decision_mondays(md.prices)
    sim = p3.SimConfig(); cap = sim.initial_capital_try
    bt = p3.Backtest(md, sim)
    targets, timings = {}, {}
    for name, icfg in VARIANTS.items():
        t = time.perf_counter(); fn = target_fn(md, info, icfg)
        targets[name] = {pd.Timestamp(d): fn(d) for d in decisions}
        timings[name] = (time.perf_counter() - t)/len(decisions)
        print(f'{name}: targets done ({timings[name]:.2f} s per decision)', flush=True)
    runs = {n: bt.run(decisions, (lambda d, tg=tg: tg[pd.Timestamp(d)]), n) for n, tg in targets.items()}
    ew = {pd.Timestamp(d): p3.equal_weight_target(md, d) for d in decisions}
    mm = {pd.Timestamp(d): p3.money_market_target(md, d) for d in decisions}
    first = pd.Timestamp(decisions[0])
    runs['equal_weight_weekly'] = bt.run(decisions, lambda d: ew[pd.Timestamp(d)], 'equal_weight_weekly')
    runs['buy_and_hold'] = bt.run(decisions, lambda d: ew[first] if pd.Timestamp(d) == first else None, 'buy_and_hold')
    runs['money_market_only'] = bt.run(decisions, lambda d: mm[pd.Timestamp(d)], 'money_market_only')
    rf = runs['money_market_only'].weekly()['return']
    summary = pd.DataFrame([p3.summarize(r, cap, rf) for r in runs.values()])
    summary.to_csv(out/'summary.csv', index=False)
    pd.DataFrame({n: r.weekly()['return'] for n, r in runs.items()}).to_csv(out/'weekly_returns.csv')
    p3.fold_table(list(runs.values()), decisions).to_csv(out/'folds.csv', index=False)
    s = summary.set_index('portfolio')
    br = pd.DataFrame({n: bridge(s.loc['v1.1_price_only'], s.loc[n]) for n in VARIANTS if n != 'v1.1_price_only'}).T
    br['total'] = br.sum(axis=1); br['check_total'] = s.cumulative_return.reindex(br.index) - s.loc['v1.1_price_only', 'cumulative_return']
    br.to_csv(out/'bridge_vs_v1.1.csv')
    rows = []
    for n in VARIANTS:
        for d, w in targets[n].items():
            rows += [{'variant': n, 'decision': d.date().isoformat(), 'asset_id': a, 'weight': x} for a, x in w.items() if x > 0]
    pd.DataFrame(rows).to_csv(out/'targets.csv', index=False)
    for n in ['v1.1_price_only', 'v2_info']:
        runs[n].trades.to_csv(out/f'trades_{n}.csv', index=False)

    checks = []
    zero = {pd.Timestamp(d): target_fn(md, info, a4.InfoConfig(info_weight=0.0))(d) for d in decisions}
    diff = max((zero[d].reindex(targets['v1.1_price_only'][d].index.union(zero[d].index)).fillna(0)
                - targets['v1.1_price_only'][d].reindex(targets['v1.1_price_only'][d].index.union(zero[d].index)).fillna(0)).abs().max()
               for d in zero)
    check(checks, 'info_weight 0 reproduces v1.1', diff < 1e-12, f'max weight difference over 13 decisions {diff:.1e}')
    pick = [pd.Timestamp(decisions[i]) for i in (0, 6, 12)]
    rng = np.random.default_rng(588)
    info2 = s4.InfoData.__new__(s4.InfoData)
    same = []
    for d in pick:
        cutoff = d - pd.Timedelta(days=3)
        for attr in ['shares', 'investors', 'aum', 'dollar_volume']:
            p = getattr(info, attr).copy(); later = p.index > cutoff
            p.loc[later] = p.loc[later]*rng.uniform(0.5, 1e6, size=p.loc[later].shape)
            setattr(info2, attr, p)
        prices2 = md.prices.copy(); later = prices2.index > cutoff
        prices2.loc[later] = prices2.loc[later]*1e6
        a = a4.make_target_v2(md.prices, md.meta, p3.decision_time(d), info, no_trade=md.no_trade)['target'].weight
        b = a4.make_target_v2(prices2, md.meta, p3.decision_time(d), info2, no_trade=md.no_trade)['target'].weight
        same.append(a.index.equals(b.index) and np.allclose(a, b, atol=1e-14))
    check(checks, 'Future data cannot change a decision', all(same),
          'prices x1e6 and flows, investors, fund value, dollar volume randomly rescaled after the cutoff: same weights on 29 Jun, 10 Aug, 21 Sep')
    ok = True
    for n in VARIANTS:
        for d, w in targets[n].items():
            mk = md.meta.market.reindex(w.index)
            ok &= bool(np.isclose(w.sum(), 1) and w.min() >= -1e-12 and w[mk.isin(['TR', 'US'])].max() <= 0.15 + 1e-10
                       and all(0.2 - 1e-10 <= w[mk.eq(m)].sum() <= 0.5 + 1e-10 for m in ['TR', 'US']))
    check(checks, 'Portfolio rules hold', ok, f'{len(VARIANTS)*len(decisions)} targets: sum 1, no negative weight, asset cap 15%, each market 20% to 50%')
    err = summary.max_accounting_error_try.max()
    check(checks, 'Accounting identity', err < 1e-3, f'max daily accounting error {err:.2e} TRY over all runs')
    f4 = a4.make_target_v2(md.prices, md.meta, p3.decision_time(decisions[6]), info, no_trade=md.no_trade)
    miss = f4['market_stats']
    check(checks, 'Information coverage', max(miss['TR']['info_missing_share'], miss['US']['info_missing_share']) < 0.05,
          f"missing signal share on 10 Aug: TR {miss['TR']['info_missing_share']:.1%}, US {miss['US']['info_missing_share']:.1%} (missing gets rank 0.5)")
    pd.DataFrame(checks).to_csv(out/'verification.csv', index=False)
    (out/'run_info.json').write_text(json.dumps({'variants': {n: (asdict(c) if c else 'archived v1.1') for n, c in VARIANTS.items()},
        'sim_config': asdict(sim), 'seconds_per_decision': timings,
        'decisions': [pd.Timestamp(d).date().isoformat() for d in decisions]}, indent=2), encoding='utf-8')
    cols = ['portfolio', 'cumulative_return', 'annualised_volatility', 'max_drawdown_daily', 'avg_weekly_turnover',
            'costs_pct_capital', 'avg_weight_cash']
    pd.set_option('display.width', 200)
    print(summary[cols].round(4).to_string(index=False)); print(br.round(4).to_string())
    print(pd.read_csv(out/'folds.csv').round(4).to_string(index=False))

if __name__ == '__main__':
    main()
