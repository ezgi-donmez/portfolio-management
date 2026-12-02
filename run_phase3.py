"""DS588 Phase 3: run all historical comparisons, sensitivity runs and checks.

Usage (from the Phase3_EzgiDonmez folder):
    python run_phase3.py --project-root ../Phase1_EzgiDonmez

Writes everything to results/. Nothing is downloaded.
"""
import argparse, hashlib, json, platform, sys, time
from dataclasses import asdict, replace
from pathlib import Path
import numpy as np
import pandas as pd
import phase2_algorithm as p2
import phase3_backtest as p3

WORK = Path(__file__).resolve().parent
INITIAL_WEEKS, FOLD_WEEKS = 4, 3
MAIN = ['base', 'walk_forward', 'equal_weight_weekly', 'buy_and_hold']
REFS = ['balanced_equal_weight', 'money_market_only']      # extra references, not required by the brief
COLORS = {'base': '#2a78d6', 'walk_forward': '#eb6834', 'equal_weight_weekly': '#1baf7a',
          'buy_and_hold': '#eda100', 'balanced_equal_weight': '#e87ba4', 'money_market_only': '#008300'}
LABELS = {'base': 'Phase 2 setting (fixed)', 'walk_forward': 'Walk-forward choice',
          'equal_weight_weekly': 'Equal weight, weekly rebalanced', 'buy_and_hold': 'Equal weight, buy and hold',
          'balanced_equal_weight': 'Reference: 50% TR / 50% US equal weight', 'money_market_only': 'Reference: money market funds only'}
VARIANT_LABELS = {'base': 'Phase 2 setting', 'penalty_0': 'Correlation penalty 0', 'penalty_0.5': 'Correlation penalty 0.5',
                  'equal_weights': 'Equal weights (same picks)', 'k_4': '4 assets per market', 'k_10': '10 assets per market',
                  'short_2w': 'Short window 2 weeks', 'long_8w': 'Long window 8 weeks', 'cap_10': 'Asset cap 10%',
                  'floor_30': 'Market minimum 30%', 'floor_40': 'Market minimum 40%'}
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'

def check(rows, name, ok, details):
    rows.append({'test': name, 'status': 'PASS' if ok else 'FAIL', 'details': details})
    print(('PASS ' if ok else 'FAIL ') + name + ': ' + details)

# SECTION Experiments
def run_all(md, decisions, sim):
    bt = p3.Backtest(md, sim)
    timings = {}
    t = time.perf_counter()
    targets = {name: p3.precompute_targets(md, decisions, cfg, weighting)
               for name, (cfg, weighting) in p3.variants().items()}
    timings['targets_all_variants_s'] = time.perf_counter() - t
    t = time.perf_counter()
    runs = {name: bt.run(decisions, (lambda d, tg=tg: tg[pd.Timestamp(d)]), name) for name, tg in targets.items()}
    timings['simulate_all_variants_s'] = time.perf_counter() - t
    weekly_returns = pd.DataFrame({n: r.weekly()['return'] for n, r in runs.items()})
    choice, folds = p3.walk_forward_choices(weekly_returns, decisions, INITIAL_WEEKS, FOLD_WEEKS)
    runs['walk_forward'] = bt.run(decisions, lambda d: targets[choice[pd.Timestamp(d)]][pd.Timestamp(d)], 'walk_forward')
    t = time.perf_counter()
    bench = {'equal_weight': {pd.Timestamp(d): p3.equal_weight_target(md, d) for d in decisions},
             'balanced': {pd.Timestamp(d): p3.balanced_equal_weight_target(md, d) for d in decisions},
             'money_market': {pd.Timestamp(d): p3.money_market_target(md, d) for d in decisions}}
    for name, fn in portfolio_functions(targets, bench, choice, decisions).items():
        if name not in runs:
            runs[name] = bt.run(decisions, fn, name)
    timings['benchmarks_s'] = time.perf_counter() - t
    return bt, targets, bench, runs, weekly_returns, choice, folds, timings

def portfolio_functions(targets, bench, choice, decisions):
    """Target function of every portfolio that is compared (None = keep holdings)."""
    first = pd.Timestamp(decisions[0])
    return {'base': lambda d: targets['base'][pd.Timestamp(d)],
            'walk_forward': lambda d: targets[choice[pd.Timestamp(d)]][pd.Timestamp(d)],
            'equal_weight_weekly': lambda d: bench['equal_weight'][pd.Timestamp(d)],
            'buy_and_hold': lambda d: bench['equal_weight'][first] if pd.Timestamp(d) == first else None,
            'balanced_equal_weight': lambda d: bench['balanced'][pd.Timestamp(d)],
            'money_market_only': lambda d: bench['money_market'][pd.Timestamp(d)]}

def summaries(runs, capital, names):
    rf = runs['money_market_only'].weekly()['return']
    return pd.DataFrame([p3.summarize(runs[n], capital, rf) for n in names])

def extra_runs(md, decisions, sim, targets, bench, choice):
    """Cash policy, TEFAS pricing delay and cost sensitivity, same targets."""
    out = {}
    fns = portfolio_functions(targets, bench, choice, decisions)
    settings = {'money_market_cash': replace(sim, cash_policy='money_market'),
                'tefas_lag_2': replace(sim, tefas_lag=2),
                'costs_x0': replace(sim, cost_us_etf=0, cost_byf=0, cost_tefas_fund=0, cost_fx=0),
                'costs_x2': replace(sim, cost_us_etf=2*sim.cost_us_etf, cost_byf=2*sim.cost_byf,
                                    cost_tefas_fund=2*sim.cost_tefas_fund, cost_fx=2*sim.cost_fx)}
    for label, s in settings.items():
        bt = p3.Backtest(md, s)
        for name, fn in fns.items():
            out[(label, name)] = bt.run(decisions, fn, f'{name} [{label}]')
    return out

def sensitivity_table(runs, extra, capital):
    rf = runs['money_market_only'].weekly()['return']
    rows = [dict(group='setting', variant=n, **p3.summarize(runs[n], capital, rf)) for n in p3.variants()]
    rows += [dict(group=label, variant=name, **p3.summarize(r, capital, rf)) for (label, name), r in extra.items()]
    return pd.DataFrame(rows)

# SECTION Checks
def toy_market():
    """Three assets with hand-made prices: a TEFAS fund, a Turkish ETF and a US ETF."""
    days = pd.bdate_range('2026-06-01', '2026-07-31')
    prices = pd.DataFrame({'TR:FUND': 10.0, 'TR:BYF': 5.0, 'US:ETF': 20.0}, index=days)
    meta = pd.DataFrame({'market': ['TR', 'TR', 'US'], 'currency': ['TRY', 'TRY', 'USD'],
                         'fund_type': ['YAT', 'BYF', 'US_ETF'], 'name': ['fund', 'byf', 'etf'],
                         'cash_proxy': [False, False, False]}, index=prices.columns)
    fx = pd.Series(40.0, index=days)
    return p3.MarketData(prices, meta, prices.astype(bool) & False, fx)

def run_checks(md, decisions, sim, targets, bench, runs, weekly_returns, choice, folds, extra):
    ew_targets = bench['equal_weight']
    rows = []
    cap = sim.initial_capital_try
    # 1. hand-checked toy cases
    toy = toy_market(); monday = pd.Timestamp('2026-07-06')
    w = pd.Series({'TR:FUND': 1/3, 'TR:BYF': 1/3, 'US:ETF': 1/3, 'CASH:TRY': 0., 'CASH:USD': 0.})
    zero = replace(sim, cost_us_etf=0, cost_byf=0, cost_tefas_fund=0, cost_fx=0)
    r = p3.Backtest(toy, zero).run([monday], lambda d: w, 'toy')
    check(rows, 'Constant prices, no costs', abs(r.daily.value.iloc[-1] - cap) < 1e-6 and
          abs(r.weekly().weight_us.iloc[-1] - 1/3) < 1e-9,
          f'value stays {r.daily.value.iloc[-1]:,.2f} TRY and weights equal the target')
    toy2 = toy_market()
    toy2.prices.loc['2026-07-07':, 'TR:FUND'] = 20.0          # fund price doubles on Tuesday
    toy2.fx.loc['2026-07-08':] = 44.0                        # USD/TRY +10% on Wednesday
    r = p3.Backtest(toy2, zero).run([monday], lambda d: w, 'toy2')
    tr = r.trades.set_index('asset_id')
    fund_units = cap/3/20.0                                   # bought at Tuesday's price
    expected = cap/3 + cap/3 + cap/3*1.10                     # FX gain on the US third
    ok = (abs(tr.loc['TR:FUND', 'units'] - fund_units) < 1e-9 and tr.loc['TR:FUND', 'exec_date'] == '2026-07-07'
          and tr.loc['TR:BYF', 'exec_date'] == '2026-07-06' and abs(r.daily.value.iloc[-1] - expected) < 1e-6
          and abs(r.daily.pnl_fx.sum() - cap/3*0.10) < 1e-6)
    check(rows, 'Execution timing and currency effect', ok,
          'TEFAS fund trades at the next day price (20, not 10); BYF and US ETF on Monday; '
          f'a 10% USD/TRY rise adds {r.daily.pnl_fx.sum():,.0f} TRY to the US third')
    r = p3.Backtest(toy2, replace(zero, tefas_lag=2)).run([monday], lambda d: w, 'toy2b')
    tr = r.trades.set_index('asset_id')
    check(rows, 'Two-day TEFAS pricing delay', tr.loc['TR:FUND', 'exec_date'] == '2026-07-08'
          and tr.loc['TR:BYF', 'exec_date'] == '2026-07-06',
          'with tefas_lag = 2 the fund order placed on Monday 6 July executes at the price of Wednesday 8 July; the BYF still on Monday')
    costly = replace(zero, cost_byf=0.01)
    r = p3.Backtest(toy, costly).run([monday], lambda d: w, 'toy3')
    ok = abs(r.daily.costs.sum() - (cap - r.daily.value.iloc[-1])) < 1e-6 and r.daily.cash_try.iloc[-1] >= -1e-9
    check(rows, 'Costs paid from cash', ok,
          f'1% BYF cost: {r.daily.costs.sum():,.2f} TRY, purchases scaled by {r.batches.fill_factor.iloc[0]:.6f} so cash ends at {r.daily.cash_try.iloc[-1]:.2f}')
    # 2. accounting identity and no negative cash in every simulation
    allruns = list(runs.values()) + list(extra.values())
    err = max(float(x.daily.accounting_error.abs().max()) for x in allruns)
    check(rows, 'Accounting identity', err < 1e-6*cap,
          f'daily value change = TR + US + currency + cash interest - costs in {len(allruns)} runs (max error {err:.2e} TRY)')
    low = min(float(x.batches.cash_after.min()) for x in allruns if len(x.batches))
    check(rows, 'No borrowing', low >= -1e-6, f'lowest cash after any rebalancing {low:.4f} TRY')
    # 3. future data
    T = pd.Timestamp(decisions[len(decisions)//2])
    md2 = p3.MarketData(md.prices.copy(), md.meta, md.no_trade.copy(), md.fx.copy())
    rng = np.random.default_rng(588)
    after = md2.prices.index >= T
    md2.prices.loc[after] = md2.prices.loc[after]*rng.uniform(0.2, 5.0, size=md2.prices.loc[after].shape)
    md2.fx.loc[md2.fx.index >= T] *= 3
    md2.no_trade.loc[md2.no_trade.index >= T] = True
    dec_before = [d for d in decisions if pd.Timestamp(d) <= T]
    tg2 = p3.precompute_targets(md2, dec_before, p2.Config(), 'inverse_vol')
    same_targets = all(tg2[k].sort_index().equals(targets['base'][k].sort_index()) for k in tg2)
    r2 = p3.Backtest(md2, sim).run(dec_before, lambda d: p3.phase2_target(md2, d), 'perturbed')
    days_before = r2.daily.index[r2.daily.index < T]
    same_values = np.allclose(r2.daily.value.loc[days_before], runs['base'].daily.value.loc[days_before], rtol=0, atol=1e-9)
    check(rows, 'Future data cannot change past decisions', same_targets and same_values,
          f'prices randomly changed and USD/TRY x3 from {T.date()}: same targets for {len(dec_before)} decisions '
          'and same daily values before that date')
    # 4. walk-forward uses only the past
    noisy = weekly_returns.copy()
    ok = True
    for f in folds.itertuples():
        cut = pd.Timestamp(f.fold_start) - pd.Timedelta(days=3)
        ok &= pd.Timestamp(f.last_week_used) <= cut
        n2 = noisy.copy(); n2.loc[n2.index > cut] = rng.normal(0, 0.5, n2.loc[n2.index > cut].shape)
        c2, _ = p3.walk_forward_choices(n2, decisions, INITIAL_WEEKS, FOLD_WEEKS)
        ok &= c2[pd.Timestamp(f.fold_start)] == f.chosen
    check(rows, 'Walk-forward choice uses only the past', bool(ok),
          f'{len(folds)} choices; replacing later weekly returns with noise gives the same choices')
    # 5. benchmarks
    bh_trades = runs['buy_and_hold'].trades
    check(rows, 'Buy and hold never rebalances', bh_trades.decision.nunique() == 1,
          f'all {len(bh_trades)} trades are in the first week ({bh_trades.decision.iloc[0]})')
    ok = all(np.allclose(v.drop(['CASH:TRY', 'CASH:USD']), 1/(len(v) - 2)) and
             set(v.index) - {'CASH:TRY', 'CASH:USD'} == set(p3.eligible_universe(md, k)) for k, v in ew_targets.items())
    n = [len(v) - 2 for v in ew_targets.values()]
    check(rows, 'Equal-weight benchmark universe', ok,
          f'equal weights over the assets eligible that week ({min(n):,} to {max(n):,} assets)')
    ok = True
    for k in decisions:
        b, m = bench['balanced'][pd.Timestamp(k)], bench['money_market'][pd.Timestamp(k)]
        mk = md.meta.market.reindex(b.drop(['CASH:TRY', 'CASH:USD']).index)
        ok &= abs(b[mk.index][mk.eq('TR')].sum() - 0.5) < 1e-9 and abs(b[mk.index][mk.eq('US')].sum() - 0.5) < 1e-9
        ids = m.drop(['CASH:TRY', 'CASH:USD']).index
        ok &= bool(md.meta.cash_proxy.reindex(ids).astype(bool).all()) and abs(m.sum() - 1) < 1e-9
    check(rows, 'Reference portfolios', bool(ok),
          '50/50 reference has exactly half in each market; money market reference holds only the cash benchmark funds')
    # 6. equal-weight variant changes only the sizes
    ok = True
    for k in targets['base']:
        a, b = targets['base'][k], targets['equal_weights'][k]
        ok &= set(a[a > 0].index) - {'CASH:TRY'} == set(b[b > 0].index) - {'CASH:TRY'}
        ok &= abs(a.get('CASH:TRY', 0) - b.get('CASH:TRY', 0)) < 1e-9
    check(rows, 'Equal-weight variant keeps the selection', bool(ok),
          'same assets and same market budgets as the Phase 2 setting; only the sizes differ')
    # 7. costs
    v0 = extra[('costs_x0', 'base')].daily.value.iloc[-1]; v1 = runs['base'].daily.value.iloc[-1]
    v2 = extra[('costs_x2', 'base')].daily.value.iloc[-1]
    check(rows, 'Higher costs give lower value', v0 >= v1 >= v2,
          f'final value with costs x0 / x1 / x2: {v0:,.0f} / {v1:,.0f} / {v2:,.0f} TRY')
    return pd.DataFrame(rows)

# SECTION Figures
def style(ax):
    ax.spines[['top', 'right']].set_visible(False)
    for s in ['left', 'bottom']: ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.grid(axis='y', color=GRID, linewidth=0.8); ax.set_axisbelow(True)

def figures(runs, sens, out, capital):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    # cumulative value
    fig, ax = plt.subplots(figsize=(7.5, 3.8), dpi=200)
    for n in MAIN + REFS:
        v = runs[n].weekly().value/capital*100
        ref = n in REFS
        ax.plot(v.index, v.values, color=COLORS[n], linewidth=1.5 if ref else 2, linestyle='--' if ref else '-',
                marker=None if ref else 'o', markersize=3, label=LABELS[n])
    ax.axhline(100, color=INK2, linewidth=0.8, linestyle=':')
    ax.set_ylabel('Value (start = 100)', color=INK2, fontsize=8); style(ax)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
    ax.legend(frameon=False, fontsize=7, labelcolor=INK, loc='upper left')
    ax.set_title('Portfolio value in TRY after costs, Friday valuations', color=INK, fontsize=9, loc='left')
    fig.tight_layout(); fig.savefig(out/'fig_value.png'); plt.close(fig)
    # market allocation, small multiples
    fig, axes = plt.subplots(1, 3, figsize=(7.5, 2.6), dpi=200, sharey=True)
    parts = [('weight_tr', 'Türkiye', '#2a78d6'), ('weight_us', 'United States', '#eb6834'),
             ('cash', 'Cash', '#1baf7a')]
    for ax, n in zip(axes, ['base', 'walk_forward', 'equal_weight_weekly']):
        w = runs[n].weekly().iloc[1:].copy(); w['cash'] = w.weight_cash_try + w.weight_cash_usd
        bottom = np.zeros(len(w)); x = np.arange(len(w))
        for col, label, c in parts:
            ax.bar(x, w[col]*100, bottom=bottom, color=c, width=0.8, edgecolor='white', linewidth=1, label=label)
            bottom += w[col].to_numpy()*100
        ax.set_title(LABELS[n], color=INK, fontsize=8, loc='left'); style(ax)
        ax.set_xticks(x[::4]); ax.set_xticklabels([d.strftime('%d %b') for d in w.index[::4]])
    axes[0].set_ylabel('Share of portfolio (%)', color=INK2, fontsize=8)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=7, labelcolor=INK, loc='lower center', ncol=3)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(out/'fig_allocation.png'); plt.close(fig)
    # sensitivity
    s = sens[sens.group == 'setting'].set_index('variant')
    fig, ax = plt.subplots(figsize=(7.5, 3.2), dpi=200)
    y = np.arange(len(s))
    ax.barh(y, s.cumulative_return*100, color=['#2a78d6' if v == 'base' else '#9fbfe9' for v in s.index], height=0.6)
    for bench, ls in [('equal_weight_weekly', '--'), ('buy_and_hold', ':')]:
        val = (runs[bench].weekly().value.iloc[-1]/capital - 1)*100
        ax.axvline(val, color=INK2, linestyle=ls, linewidth=1.2, label=LABELS[bench])
    ax.axvline(0, color=INK2, linewidth=0.8)
    ax.legend(frameon=False, fontsize=7, labelcolor=INK, loc='lower right')
    ax.set_yticks(y); ax.set_yticklabels([VARIANT_LABELS.get(v, v) for v in s.index], fontsize=7.5); ax.invert_yaxis()
    ax.set_xlabel('Cumulative net return (%)', color=INK2, fontsize=8); style(ax); ax.grid(axis='x', color=GRID)
    ax.set_title('One change at a time from the Phase 2 setting (full period)', color=INK, fontsize=9, loc='left')
    fig.tight_layout(); fig.savefig(out/'fig_sensitivity.png'); plt.close(fig)

# SECTION Main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project-root', default=str(WORK.parent/'Phase1_EzgiDonmez'))
    ap.add_argument('--out', default=str(WORK/'results'))
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    sim = p3.SimConfig()
    t = time.perf_counter(); md = p3.load_market_data(args.project_root); load_s = time.perf_counter() - t
    decisions = p3.decision_mondays(md.prices, long_weeks=12)
    print(f'{len(decisions)} decisions: {decisions[0].date()} to {decisions[-1].date()}')
    bt, targets, bench, runs, weekly_returns, choice, folds, timings = run_all(md, decisions, sim)
    extra = extra_runs(md, decisions, sim, targets, bench, choice)
    cap = sim.initial_capital_try
    main_names = MAIN + REFS
    summary = summaries(runs, cap, main_names)
    summary.to_csv(out/'summary.csv', index=False)
    sens = sensitivity_table(runs, extra, cap)
    sens.to_csv(out/'sensitivity.csv', index=False)
    folds.to_csv(out/'walk_forward_choices.csv', index=False)
    pd.Series({d.date().isoformat(): c for d, c in choice.items()}, name='setting').rename_axis('decision').to_csv(out/'walk_forward_by_week.csv')
    blocks = p3.fold_table([runs[n] for n in main_names], decisions, INITIAL_WEEKS, FOLD_WEEKS)
    blocks.to_csv(out/'folds.csv', index=False)
    weekly = pd.concat([runs[n].weekly().assign(portfolio=n) for n in main_names])
    weekly.to_csv(out/'weekly.csv')
    weekly_returns.to_csv(out/'weekly_returns_by_setting.csv')
    for n in ['base', 'walk_forward']:
        runs[n].trades.to_csv(out/f'trades_{n}.csv', index=False)
        runs[n].batches.to_csv(out/f'rebalancing_{n}.csv', index=False)
    pd.concat([s.rename('weight').rename_axis('asset_id').reset_index().assign(decision=k.date().isoformat())
               for k, s in targets['base'].items()]).query('weight > 0').to_csv(out/'targets_base.csv', index=False)
    verification = run_checks(md, decisions, sim, targets, bench, runs, weekly_returns, choice, folds, extra)
    verification.to_csv(out/'verification.csv', index=False)
    figures(runs, sens, out, cap)
    files = sorted((Path(args.project_root)/'Data/Raw').rglob('*.csv')) + [Path(args.project_root)/'Data/Processed/instruments.csv',
                                                                        Path(args.project_root)/'Data/Processed/fx_usdtry.csv']
    hashes = {str(f.relative_to(args.project_root)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files if f.exists()}
    env = {'python': sys.version, 'numpy': np.__version__, 'pandas': pd.__version__, 'platform': platform.platform(),
           'processor': platform.processor(), 'decisions': [d.date().isoformat() for d in decisions],
           'load_s': load_s, **timings, 'sim_config': asdict(sim), 'phase2_config': asdict(p2.Config()),
           'initial_weeks': INITIAL_WEEKS, 'fold_weeks': FOLD_WEEKS,
           'tests_passed': int(verification.status.eq('PASS').sum()), 'tests': len(verification),
           'input_sha256': hashes}
    (out/'environment.json').write_text(json.dumps(env, indent=2), encoding='utf-8')
    show = summary.set_index('portfolio')[['cumulative_return', 'annualised_volatility', 'max_drawdown_daily', 'return_to_volatility',
                                           'sharpe_vs_money_market', 'avg_weekly_turnover', 'costs_pct_capital',
                                           'avg_weight_tr', 'avg_weight_us', 'avg_weight_cash']]
    print(show.round(4).to_string())
    print(blocks.round(4).to_string(index=False))
    print(folds.to_string(index=False))
    print(sens[sens.group != 'setting'].pivot(index='group', columns='variant', values='cumulative_return')[main_names].round(4).to_string())
    print(f"{env['tests_passed']}/{env['tests']} checks passed. Results in {out}")
    if env['tests_passed'] != env['tests']:
        sys.exit(1)

if __name__ == '__main__':
    main()
