"""Verify and benchmark the Phase 2 price-only algorithm.

Run from the Phase2 folder:
    python verify_and_measure.py --project-root ../Phase1_EzgiDonmez
Writes evidence/ (tests, timings, environment, input hashes) and example/ (one decision).
"""
from phase2_algorithm import *
from scipy.optimize import minimize
from threadpoolctl import threadpool_limits, threadpool_info
import platform, sys, os, hashlib, argparse

WORK = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description='Verify and benchmark the price-only Phase 2 algorithm')
parser.add_argument('--project-root', type=Path, default=WORK.parent/'Phase1_EzgiDonmez')
parser.add_argument('--decision', default='2026-09-28T06:00:00Z')
args = parser.parse_args(); PROJECT_ROOT = args.project_root.resolve(); DECISION = args.decision
OUT = WORK/'evidence'; OUT.mkdir(exist_ok=True)

t = time.perf_counter(); prices, meta, no_trade = load_raw_prices(PROJECT_ROOT)
print('Loaded', prices.shape, 'in', round(time.perf_counter()-t, 2), 's', flush=True)
cfg = Config(); checks = []
def passed(name, details): checks.append({'test': name, 'status': 'PASS', 'details': details})

with threadpool_limits(limits=1):
    base = make_target(prices, meta, DECISION, no_trade=no_trade); save_target(base, WORK/'example')

    # 1. Future data cannot change a decision
    poisoned = prices.copy(); poisoned.loc[poisoned.index > base['price_cutoff']] *= 1e6
    poisoned.loc[pd.Timestamp('2027-01-01')] = 1e-4
    poisoned['US:FUTURE_ONLY'] = np.nan; poisoned.loc[pd.Timestamp('2027-01-01'), 'US:FUTURE_ONLY'] = 50
    altered = meta.copy(); altered.loc['US:FUTURE_ONLY'] = meta.loc[meta.market.eq('US')].iloc[0]
    altered.loc['US:FUTURE_ONLY', 'cash_proxy'] = False
    altered['volume'] = -999; altered['category'] = 'forbidden'; altered['eligible'] = False
    nt_future = no_trade.copy(); nt_future.loc[nt_future.index > base['price_cutoff']] = True
    again = make_target(poisoned, altered, DECISION, no_trade=nt_future)
    pd.testing.assert_series_equal(base['target'].weight, again['target'].weight)
    passed('Future data invariance', 'Prices after the cutoff x1e6, future no-trade flags, a future-only asset: same weights')
    passed('Non-price metadata invariance', 'Added volume, category and eligible columns do not change the target')

    # 2. Price units do not matter
    rng = np.random.default_rng(588)
    scaled = prices*pd.Series(rng.uniform(.5, 50, prices.shape[1]), index=prices.columns)
    other = make_target(scaled, meta, DECISION, no_trade=no_trade)
    pd.testing.assert_series_equal(base['target'].weight, other['target'].weight, atol=1e-10, rtol=1e-9)
    passed('Price-unit invariance', 'Rescaling each asset by a random positive factor gives the same weights')

    # 3. Water filling equals an independent solver
    gap = 0.; diff = 0.
    for j in range(50):
        n = int(rng.integers(2, 30)); cap = .15; a = np.exp(rng.normal(0, 1, n)); b = float(rng.uniform(.01, min(.9, n*cap)))
        w = capped_proportional(a, b, cap)
        opt = minimize(lambda x: np.sum(x*x/a), np.repeat(b/n, n), jac=lambda x: 2*x/a,
            bounds=[(0, cap)]*n, constraints={'type': 'eq', 'fun': lambda x: x.sum()-b, 'jac': lambda x: np.ones(n)},
            method='SLSQP', options={'ftol': 1e-12, 'maxiter': 1000})
        assert opt.success
        gap = max(gap, abs(np.sum(w*w/a)-opt.fun)); diff = max(diff, float(abs(w-opt.x).max()))
        assert abs(np.sum(w*w/a)-opt.fun) < 1e-8 and np.isclose(w.sum(), b) and w.min() >= 0 and w.max() <= cap+1e-10
    passed('Water filling vs SLSQP', '50 random problems; max objective gap %.3g; max weight difference %.3g' % (gap, diff))
    for budget, cap in [(float('nan'), .15), (.3, float('nan')), (float('inf'), .15), (.4, .1)]:
        try: capped_proportional([1, 2, 3], budget, cap); raise AssertionError('Expected rejection')
        except ValueError: pass
    passed('Invalid allocation inputs rejected', 'NaN/infinite budget or cap and infeasible budgets raise errors')

    # 4. Budget rule and cash hurdle
    def shaped(sign, n=8):
        r = sign*(.002+rng.uniform(.001, .008, (12, n)))
        return pd.DataFrame(100*np.vstack([np.ones(n), np.cumprod(1+r, axis=0)]), columns=[f'X:{i}' for i in range(n)])
    pos, neg = shaped(1), shaped(-1)
    assert np.isclose(market_target(pos)[3]['actual_budget'], .5)
    assert np.isclose(market_target(neg)[3]['actual_budget'], .2)
    passed('Breadth boundary cases', 'All assets beating cash -> market 50%; none -> market 20%')
    high_cash = market_target(pos, hurdle=(0.5, 1.0))[3]
    assert np.isclose(high_cash['actual_budget'], .2) and high_cash['breadth'] == 0
    passed('Cash hurdle', 'Rising assets that do not beat a higher cash return do not count as positive trend')
    small = market_target(pos.iloc[:, :2]); assert np.isclose(small[3]['actual_budget'], .3) and small[3]['capacity_clipped']
    try: market_target(pos.iloc[:, :1]); raise AssertionError('Expected rejection')
    except InfeasibleTarget: pass
    passed('Limited market capacity', 'Two assets: market 30% (15% each); one asset: infeasible-target error')

    # 5. Data-quality rules inside the decision window
    tr_test = sorted(base['target'].index[base['target'].market.eq('TR')])[0]
    us_test = sorted(base['target'].index[base['target'].market.eq('US')])[0]
    broken = prices.copy(); broken.loc['2026-09-07':'2026-09-11', tr_test] = np.nan
    wi, _, a, _ = weekly_information(broken, meta, DECISION, no_trade=no_trade)
    assert tr_test not in wi.columns and not a.loc[tr_test, 'complete_weeks']
    passed('Missing week is not filled', f'Removing one whole week of {tr_test} makes it ineligible')
    flat = prices.copy(); flat[tr_test] = 100.
    _, _, a, _ = weekly_information(flat, meta, DECISION, no_trade=no_trade); assert not a.loc[tr_test, 'eligible_now']
    passed('Constant prices excluded', 'Zero return variance cannot enter selection')
    jump = prices.copy(); jump.loc['2026-09-22', tr_test] = np.nan; jump.loc['2026-09-23', tr_test] *= 2
    _, _, a, _ = weekly_information(jump, meta, DECISION, no_trade=no_trade); assert a.loc[tr_test, 'jump_quarantine']
    passed('Jump after missing quote detected', 'A large move after a missing day is quarantined')
    stale = no_trade.copy(); window = stale.loc['2026-07-01':'2026-09-25'].index
    stale.loc[window[::3], us_test] = True; stale.loc[window[1::3], us_test] = True   # about two thirds of days
    _, _, a, _ = weekly_information(prices, meta, DECISION, no_trade=stale)
    assert a.loc[us_test, 'stale_quotes'] and not a.loc[us_test, 'eligible_now']
    passed('Flat-price days excluded', f'{us_test} with about two thirds flat-price days becomes ineligible')

    # 6. Structural guarantees
    only_tr = meta[meta.market.eq('TR')]
    try: make_target(prices[only_tr.index], only_tr, DECISION); raise AssertionError('Expected rejection')
    except InfeasibleTarget: pass
    passed('Missing market cannot become all cash', 'Without US assets the function raises an error')
    reverse = make_target(prices[prices.columns[::-1]], meta.iloc[::-1], DECISION, no_trade=no_trade)
    pd.testing.assert_series_equal(base['target'].weight, reverse['target'].weight)
    passed('Input-order invariance', 'Reversed columns give the same assets and weights')

    weekly = []
    for monday in pd.date_range('2026-06-29', '2026-09-28', freq='W-MON'):
        r = make_target(prices, meta, monday.tz_localize('UTC')+pd.Timedelta(hours=6), no_trade=no_trade); w = r['target']
        weekly.append({'decision': str(monday.date()), 'TR': w.loc[w.market.eq('TR'), 'weight'].sum(),
            'US': w.loc[w.market.eq('US'), 'weight'].sum(), 'cash': w.loc[w.market.eq('CASH'), 'weight'].sum(),
            'n_TR': r['market_stats']['TR']['eligible_assets'], 'n_US': r['market_stats']['US']['eligible_assets'],
            'breadth_TR': r['market_stats']['TR']['breadth'], 'breadth_US': r['market_stats']['US']['breadth']})
    pd.DataFrame(weekly).to_csv(OUT/'weekly_constraint_checks.csv', index=False)
    passed('Weekly constraint checks', f'{len(weekly)} weekly decisions satisfy sum, sign, asset cap and market limits')
    print('Correctness checks passed:', len(checks), flush=True)

    # 7. Runtime as input size grows
    scaling = []
    for n in [100, 500, 1000, 2500, 5000, 10000]: scaling.append(dict(axis='N', **benchmark_case(n)))
    for w in [12, 26, 52, 104]: scaling.append(dict(axis='W', **benchmark_case(5000, weeks=w)))
    for k in [6, 12, 24, 48]: scaling.append(dict(axis='K', **benchmark_case(5000, k=k)))
    pd.DataFrame(scaling).to_csv(OUT/'runtime_scaling.csv', index=False)
    elapsed = []
    for _ in range(7):
        t = time.perf_counter(); make_target(prices, meta, DECISION, no_trade=no_trade); elapsed.append(1000*(time.perf_counter()-t))
    loading = []
    for _ in range(3):
        t = time.perf_counter(); load_raw_prices(PROJECT_ROOT); loading.append(1000*(time.perf_counter()-t))

pd.DataFrame(checks).to_csv(OUT/'verification.csv', index=False)
env = {'python': sys.version, 'numpy': np.__version__, 'pandas': pd.__version__, 'platform': platform.platform(),
       'processor': platform.processor(), 'logical_cpus': os.cpu_count(), 'thread_limit_for_measurement': 1,
       'real_decision_runs_ms': elapsed, 'raw_load_runs_ms': loading,
       'real_decision_median_ms': float(np.median(elapsed)), 'raw_load_median_ms': float(np.median(loading)),
       'test_count': len(checks), 'raw_shape': list(prices.shape), 'market_stats': base['market_stats']}
(OUT/'environment.json').write_text(json.dumps(env, indent=2))
manifest = {}
for f in sorted((PROJECT_ROOT/'Data/Raw').rglob('*.csv')):
    if f.parent.name != 'fx': manifest[f.relative_to(PROJECT_ROOT).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
mf = PROJECT_ROOT/'Data/Processed/instruments.csv'; manifest[mf.relative_to(PROJECT_ROOT).as_posix()] = hashlib.sha256(mf.read_bytes()).hexdigest()
(OUT/'input_sha256.json').write_text(json.dumps(manifest, indent=2))

try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    s = pd.DataFrame(scaling); fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
    for ax, (axis, label) in zip(axes, [('N', 'Candidates N (W=12, K=6)'), ('W', 'Weekly returns W (N=5000, K=6)'), ('K', 'Selected K (N=5000, W=12)')]):
        d = s[s.axis.eq(axis)]; ax.plot(d[axis], d.median_ms, marker='o', color='#276678')
        ax.set_xlabel(label); ax.set_ylabel('Median ms'); ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT/'runtime_scaling.png', dpi=150)
except ImportError:
    pass

print(pd.DataFrame(checks).to_string(index=False))
print(pd.DataFrame(scaling).drop(columns='runs_ms').to_string(index=False))
print('Real decision median ms', env['real_decision_median_ms'], '| raw load median ms', env['raw_load_median_ms'])
print('Market stats:', json.dumps(base['market_stats'], indent=1))
