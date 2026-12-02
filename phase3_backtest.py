"""DS588 Phase 3: historical validation of the Phase 2 algorithm against benchmarks.

The Phase 2 module (phase2_algorithm.py) is used unchanged to produce
the weekly targets. This module turns those targets into simulated trades and a
portfolio value in TRY, with execution delays, trading costs and currency conversion,
and runs the rolling (walk-forward) validation.

Timing of one week:
  Monday 09:00 Istanbul  decision, using prices up to the previous Friday only
  Monday                 US ETFs and Turkish ETFs (BYF) trade at Monday's close
  next TR trading day    TEFAS mutual funds (YAT) trade at the next unit price (forward pricing)
  Friday                 portfolio is valued; weekly return = Friday value / previous Friday value
"""
from dataclasses import dataclass, asdict, replace
from pathlib import Path
import json
import warnings
import numpy as np
import pandas as pd
import phase2_algorithm as p2
from phase2_algorithm import Config, InfeasibleTarget

# SECTION Simulation settings
@dataclass(frozen=True)
class SimConfig:
    initial_capital_try: float = 1_000_000.0
    cost_us_etf: float = 0.0010      # commission + half spread, share of traded value
    cost_byf: float = 0.0010         # Borsa Istanbul commission, share of traded value
    cost_tefas_fund: float = 0.0     # most TEFAS funds charge no entry or exit fee
    cost_fx: float = 0.0020          # spread paid on every USD/TRY conversion
    cash_policy: str = 'zero'        # 'zero': TRY cash earns nothing; 'money_market': earns the median MMF return
    tefas_lag: int = 1               # TEFAS mutual funds trade at the n-th unit price after the order day
    version: str = 'phase3-sim-v1.1'

    def validate(self):
        if self.initial_capital_try <= 0:
            raise ValueError('Initial capital must be positive')
        costs = [self.cost_us_etf, self.cost_byf, self.cost_tefas_fund, self.cost_fx]
        if not all(0 <= c < 0.05 for c in costs):
            raise ValueError('Costs must be between 0 and 5%')
        if not isinstance(self.tefas_lag, int) or not 1 <= self.tefas_lag <= 3:
            raise ValueError('tefas_lag must be 1, 2 or 3')
        if self.cash_policy not in ('zero', 'money_market'):
            raise ValueError("cash_policy must be 'zero' or 'money_market'")

# SECTION Data
@dataclass
class MarketData:
    prices: pd.DataFrame     # date x asset, local currency (TRY or USD)
    meta: pd.DataFrame       # market, currency, fund_type, name, cash_proxy
    no_trade: pd.DataFrame   # date x asset, US flat-price days (used by Phase 2 eligibility)
    fx: pd.Series            # USD/TRY by date

def load_fx(project_root):
    root = Path(project_root)
    path = root/'Data/Processed/fx_usdtry.csv'
    if not path.exists():
        raw = sorted((root/'Data/Raw/fx').glob('usdtry_daily*.csv'))
        if not raw:
            raise FileNotFoundError('USD/TRY file not found (Data/Processed/fx_usdtry.csv)')
        path = raw[-1]
    fx = pd.read_csv(path, usecols=['date', 'usdtry'])
    fx['date'] = pd.to_datetime(fx.date).dt.tz_localize(None).dt.normalize()
    fx = fx.dropna().drop_duplicates('date').set_index('date').usdtry.sort_index()
    if (fx <= 0).any():
        raise ValueError('USD/TRY must be positive')
    return fx

def load_market_data(project_root):
    prices, meta, no_trade = p2.load_raw_prices(project_root)
    return MarketData(prices, meta, no_trade, load_fx(project_root))

# SECTION Decision calendar
def decision_time(monday):
    """Monday 09:00 Istanbul = 06:00 UTC."""
    return pd.Timestamp(monday).tz_localize('UTC') + pd.Timedelta(hours=6)

def decision_mondays(prices, long_weeks=12):
    """Mondays with a full lookback window before them and a full holding week after them."""
    first_friday = pd.date_range(prices.index.min(), periods=7, freq='D')
    first_friday = first_friday[first_friday.weekday == 4][0]
    first = first_friday + pd.Timedelta(weeks=long_weeks) + pd.Timedelta(days=3)
    last = prices.index.max() - pd.Timedelta(days=4)   # the Friday after must be observed
    return list(pd.date_range(first, last, freq='W-MON'))

# SECTION Targets
def phase2_target(md, monday, cfg=Config(), weighting='inverse_vol'):
    """Phase 2 target weights. weighting='inverse_vol' is exactly phase2_algorithm.make_target;
    weighting='equal' gives the same selected assets equal weights (a Phase 3 comparison)."""
    t = decision_time(monday)
    if weighting == 'inverse_vol':
        return p2.make_target(md.prices, md.meta, t, cfg, md.no_trade)['target'].weight
    if weighting != 'equal':
        raise ValueError('weighting must be inverse_vol or equal')
    weekly, _, _, _ = p2.weekly_information(md.prices, md.meta, t, cfg, md.no_trade)
    proxies = md.meta.index[md.meta.cash_proxy.astype(bool)]
    parts = []
    for market in ['TR', 'US']:
        cols = weekly.columns.intersection(md.meta.index[md.meta.market.eq(market)])
        hurdle, _ = p2.cash_hurdle(weekly[cols], [x for x in proxies if x in cols], cfg)
        n = len(cols); k = min(n, cfg.assets_per_market)
        if k*cfg.asset_cap < cfg.market_floor - 1e-12:
            raise InfeasibleTarget(f'Only {n} eligible assets in {market}')
        f, r = p2.features_from_weekly(weekly[cols], cfg, hurdle)
        breadth = float(f.trend_positive.mean())
        budget = min(cfg.market_floor + (cfg.market_ceiling - cfg.market_floor)*breadth, k*cfg.asset_cap)
        chosen, _ = p2.greedy_diverse(f.index, f.score.to_numpy(), r, k, cfg.correlation_penalty)
        parts.append(pd.Series(p2.capped_proportional(np.ones(k), budget, cfg.asset_cap), index=chosen))
    w = pd.concat(parts)
    w.loc['CASH:TRY'] = max(0., 1 - w.sum()); w.loc['CASH:USD'] = 0.
    return w

def eligible_universe(md, monday, cfg=Config()):
    """Assets that pass the Phase 2 data checks at this decision (both markets)."""
    weekly, _, _, _ = p2.weekly_information(md.prices, md.meta, decision_time(monday), cfg, md.no_trade)
    return list(weekly.columns)

def equal_weight_target(md, monday):
    ids = eligible_universe(md, monday)
    w = pd.Series(1/len(ids), index=ids)
    w.loc['CASH:TRY'] = 0.; w.loc['CASH:USD'] = 0.
    return w

# Two extra reference portfolios (not required by the brief), to separate selection from
# currency and cash effects. Same eligible universe, same execution and costs.
def balanced_equal_weight_target(md, monday):
    """50% Türkiye and 50% US, equal weights inside each market."""
    ids = pd.Index(eligible_universe(md, monday))
    market = md.meta.market.reindex(ids)
    w = pd.concat([pd.Series(0.5/(market == m).sum(), index=ids[market == m]) for m in ['TR', 'US']])
    w.loc['CASH:TRY'] = 0.; w.loc['CASH:USD'] = 0.
    return w

def money_market_target(md, monday):
    """Equal weights in the eligible Turkish money market funds (the cash benchmark funds)."""
    ids = pd.Index(eligible_universe(md, monday))
    mmf = ids[md.meta.cash_proxy.reindex(ids).astype(bool) & md.meta.market.reindex(ids).eq('TR')]
    if not len(mmf):
        raise InfeasibleTarget('No eligible money market fund')
    w = pd.Series(1/len(mmf), index=mmf)
    w.loc['CASH:TRY'] = 0.; w.loc['CASH:USD'] = 0.
    return w

# SECTION Simulator
class Backtest:
    """Holdings-based simulation in TRY. Tracks units of every asset, TRY cash and USD cash."""

    def __init__(self, md, sim=SimConfig()):
        sim.validate()
        self.md, self.sim = md, sim
        self.assets = list(md.prices.columns)
        self.col = {a: i for i, a in enumerate(self.assets)}
        self.days = pd.bdate_range(md.prices.index.min(), md.prices.index.max())
        raw = md.prices.reindex(self.days)
        self.has_price = raw.notna().to_numpy()
        self.M = raw.ffill().to_numpy()                       # last known price, local currency
        fx = md.fx.reindex(md.fx.index.union(self.days)).ffill().reindex(self.days)
        self.FX = fx.to_numpy()
        meta = md.meta.reindex(self.assets)
        self.is_us = meta.market.eq('US').to_numpy()
        ftype = meta.fund_type.astype(str).to_numpy()
        self.next_day = ftype == 'YAT'                        # TEFAS mutual funds: forward pricing
        self.cost = np.where(self.is_us, sim.cost_us_etf,
                             np.where(ftype == 'BYF', sim.cost_byf, sim.cost_tefas_fund))
        mmf = [self.col[a] for a in meta.index[meta.market.eq('TR') & meta.cash_proxy.astype(bool)]]
        self.mmf_return = np.zeros(len(self.days))
        if mmf:
            with np.errstate(invalid='ignore', divide='ignore'), warnings.catch_warnings():
                warnings.simplefilter('ignore', RuntimeWarning)
                daily = self.M[1:, mmf]/self.M[:-1, mmf] - 1
                self.mmf_return[1:] = np.nan_to_num(np.nanmedian(daily, axis=1))

    def day_index(self, date):
        return self.days.get_loc(pd.Timestamp(date))

    def _batch(self, t_dec, t_end, target, u, cash, usd):
        """Orders for one decision. Sizes come from the Friday valuation (known at the decision);
        each order executes at the first price available on or after its execution day."""
        ref = t_dec - 1                                       # Friday before the decision
        P, fxr = self.M[ref], self.FX[ref]
        fxv = np.where(self.is_us, fxr, 1.0)
        held = u > 0
        C = np.zeros(len(u)); C[held] = u[held]*P[held]*fxv[held]
        V = cash + usd*fxr + C.sum()
        w = np.zeros(len(u))
        risky = target.drop(['CASH:TRY', 'CASH:USD'], errors='ignore')
        unknown = [a for a in risky.index if a not in self.col]
        if unknown:
            raise KeyError(f'Target contains unknown assets: {unknown[:3]}')
        w[[self.col[a] for a in risky.index]] = risky.to_numpy()
        if w.min() < -1e-12 or abs(target.sum() - 1) > 1e-9:
            raise ValueError('Target weights must be nonnegative and sum to one')
        delta = w*V - C
        tol = 1e-9*V
        sell = held & (delta < -tol)
        buy = (delta > tol)
        if not np.isfinite(P[buy]).all():
            raise ValueError('Target asset without a price at the decision')
        # execution day: exchange-traded assets on the first day with a price from Monday;
        # TEFAS mutual funds at the tefas_lag-th unit price after Monday (forward pricing)
        first = np.where(self.next_day, t_dec + 1, t_dec)
        nth = np.where(self.next_day, self.sim.tefas_lag, 1)
        idx = np.flatnonzero(sell | buy)
        exec_day = np.full(len(u), -1)
        for i in idx:
            days_with_price = np.flatnonzero(self.has_price[first[i]:t_end, i])
            if len(days_with_price) >= nth[i]:
                exec_day[i] = first[i] + int(days_with_price[nth[i] - 1])
        missed = (sell | buy) & (exec_day < 0)
        sell &= ~missed; buy &= ~missed
        units_sell = np.zeros(len(u))
        units_sell[sell] = np.where(w[sell] == 0, u[sell],
                                    np.minimum(u[sell], -delta[sell]/(P[sell]*fxv[sell])))
        Pe = np.full(len(u), np.nan); Pe[exec_day >= 0] = self.M[exec_day[exec_day >= 0], np.flatnonzero(exec_day >= 0)]
        proceeds = units_sell*np.nan_to_num(Pe)               # local currency
        sell_cost = self.cost*proceeds
        buy_amount = np.where(buy, delta/fxv, 0.)             # local currency, before scaling
        buy_cost = self.cost*buy_amount
        us, tr = self.is_us, ~self.is_us
        us_days = exec_day[(sell | buy) & us]
        t_conv = int(us_days.max()) if len(us_days) else t_dec
        fxc, cfx = self.FX[t_conv], self.sim.cost_fx

        def balances(f):
            b_usd = usd + (proceeds - sell_cost)[us].sum() - f*(buy_amount + buy_cost)[us].sum()
            conv = b_usd*fxc*(1 - cfx) if b_usd > 0 else b_usd*fxc*(1 + cfx)
            b_try = cash + (proceeds - sell_cost)[tr].sum() - f*(buy_amount + buy_cost)[tr].sum() + conv
            return b_try, b_usd, conv

        # Sale proceeds pay for purchases. If they come out lower than the Friday estimate,
        # all purchases are scaled down in the same proportion so cash never ends below zero.
        f = 1.0
        if balances(1.0)[0] < 0:
            lo, hi = 0.0, 1.0
            for _ in range(60):
                mid = (lo + hi)/2
                lo, hi = (mid, hi) if balances(mid)[0] >= 0 else (lo, mid)
            f = lo
        b_try, b_usd, conv = balances(f)
        units_buy = np.zeros(len(u))
        units_buy[buy] = f*buy_amount[buy]/Pe[buy]
        fx_exec = np.where(us, self.FX[np.maximum(exec_day, 0)], 1.0)
        events, trades = [], []
        for i in np.flatnonzero(sell | buy):
            du = units_buy[i] - units_sell[i]
            gross = proceeds[i] if sell[i] else f*buy_amount[i]
            cost_local = sell_cost[i] if sell[i] else f*buy_cost[i]
            flow = (proceeds[i] - sell_cost[i]) if sell[i] else -(gross + cost_local)
            events.append((exec_day[i], i, du, 0. if us[i] else flow, flow if us[i] else 0., cost_local*fx_exec[i]))
            trades.append({'asset_id': self.assets[i], 'side': 'sell' if sell[i] else 'buy',
                           'exec_date': self.days[exec_day[i]].date().isoformat(), 'price': Pe[i],
                           'units': abs(du), 'value_try': gross*fx_exec[i], 'cost_try': cost_local*fx_exec[i]})
        conv_cost = abs(b_usd)*fxc*cfx if abs(b_usd) > 0 else 0.
        if abs(b_usd) > 1e-12:
            events.append((t_conv, -1, 0., conv, -b_usd, conv_cost))
            trades.append({'asset_id': 'FX:USDTRY', 'side': 'sell USD' if b_usd > 0 else 'buy USD',
                           'exec_date': self.days[t_conv].date().isoformat(), 'price': fxc,
                           'units': abs(b_usd), 'value_try': abs(b_usd)*fxc, 'cost_try': conv_cost})
        traded = sum(x['value_try'] for x in trades if x['asset_id'] != 'FX:USDTRY')
        info = {'portfolio_value_ref': V, 'turnover': traded/V, 'fill_factor': f,
                'missed_orders': int(missed.sum()), 'cash_after': b_try}
        return events, trades, info

    def run(self, decisions, target_fn, name='portfolio'):
        """target_fn(monday) returns a weight Series (asset_id -> weight, with CASH:TRY and
        CASH:USD), or None to keep the current holdings without trading."""
        cutoffs = [pd.Timestamp(d) - pd.Timedelta(days=3) for d in decisions]
        t0 = self.day_index(cutoffs[0])
        t_last = self.day_index(cutoffs[-1] + pd.Timedelta(days=7))
        dec_idx = [self.day_index(d) for d in decisions]
        bounds = dict(zip(dec_idx, dec_idx[1:] + [t_last + 1]))
        u = np.zeros(len(self.assets)); cash = self.sim.initial_capital_try; usd = 0.
        pending = {}; daily = []; batches = []; trade_rows = []; targets = {}
        V_prev = cash
        for t in range(t0, t_last + 1):
            if t in bounds:
                monday = self.days[t]
                target = target_fn(monday)
                if target is not None:
                    targets[monday] = target
                    events, trades, info = self._batch(t, bounds[t], target, u, cash, usd)
                    for e in events:
                        pending.setdefault(e[0], []).append(e)
                    for x in trades:
                        x['decision'] = monday.date().isoformat()
                    trade_rows += trades
                    batches.append({'decision': monday.date().isoformat(), **info})
            row = {'date': self.days[t], 'pnl_tr': 0., 'pnl_us_local': 0., 'pnl_fx': 0., 'cash_interest': 0., 'costs': 0.}
            if t > t0:
                d = np.nan_to_num(self.M[t] - self.M[t-1])
                dfx = self.FX[t] - self.FX[t-1]
                row['pnl_tr'] = float((u*d)[~self.is_us].sum())
                row['pnl_us_local'] = float((u*d)[self.is_us].sum()*self.FX[t-1])
                row['pnl_fx'] = float((u*np.nan_to_num(self.M[t]))[self.is_us].sum()*dfx + usd*dfx)
                if self.sim.cash_policy == 'money_market':
                    row['cash_interest'] = max(cash, 0.)*self.mmf_return[t]
                    cash += row['cash_interest']
            for _, i, du, dcash, dusd, c in pending.pop(t, []):
                if i >= 0:
                    u[i] += du
                    if u[i] < 0 and u[i] > -1e-9: u[i] = 0.
                cash += dcash; usd += dusd; row['costs'] += c
            if (u < -1e-9).any():
                raise ArithmeticError('Negative holdings')
            mv = u*np.nan_to_num(self.M[t])
            row['value_tr'] = float(mv[~self.is_us].sum())
            row['value_us'] = float(mv[self.is_us].sum()*self.FX[t])
            row['cash_try'] = cash; row['cash_usd_try'] = usd*self.FX[t]
            row['value'] = row['value_tr'] + row['value_us'] + cash + row['cash_usd_try']
            if t > t0:
                expected = V_prev + row['pnl_tr'] + row['pnl_us_local'] + row['pnl_fx'] + row['cash_interest'] - row['costs']
                row['accounting_error'] = row['value'] - expected
            else:
                row['accounting_error'] = 0.
            V_prev = row['value']
            daily.append(row)
        daily = pd.DataFrame(daily).set_index('date')
        return SimResult(name, daily, pd.DataFrame(batches), pd.DataFrame(trade_rows), targets,
                         cutoffs + [cutoffs[-1] + pd.Timedelta(days=7)])

# SECTION Results and metrics
@dataclass
class SimResult:
    name: str
    daily: pd.DataFrame
    batches: pd.DataFrame
    trades: pd.DataFrame
    targets: dict
    fridays: list

    def weekly(self):
        d = self.daily
        fr = pd.DatetimeIndex(self.fridays)
        v = d.value.reindex(fr)
        flows = d[['pnl_tr', 'pnl_us_local', 'pnl_fx', 'cash_interest', 'costs']].cumsum().reindex(fr).diff()
        w = pd.DataFrame({'value': v, 'return': v.pct_change(),
                          'weight_tr': d.value_tr.reindex(fr)/v, 'weight_us': d.value_us.reindex(fr)/v,
                          'weight_cash_try': d.cash_try.reindex(fr)/v,
                          'weight_cash_usd': d.cash_usd_try.reindex(fr)/v})
        prev = v.shift(1)
        for c in flows.columns:
            w['contrib_' + c] = flows[c]/prev
        if len(self.batches):
            b = self.batches.set_index(pd.to_datetime(self.batches.decision) + pd.Timedelta(days=4))
            w['turnover'] = b.turnover.reindex(fr)
        else:
            w['turnover'] = np.nan
        w['costs_try'] = flows['costs']
        w.index.name = 'friday'
        return w

def max_drawdown(values):
    v = np.asarray(values, dtype=float)
    return float((v/np.maximum.accumulate(v) - 1).min())

def summarize(res, capital, rf_weekly=None):
    """rf_weekly: weekly returns of the money market reference, for the excess-return ratio."""
    w = res.weekly(); r = w['return'].dropna(); d = res.daily
    weeks = len(r)
    ann_ret = (w.value.iloc[-1]/capital)**(52/weeks) - 1 if weeks else np.nan
    sd = r.std(ddof=1)
    excess = (r - rf_weekly.reindex(r.index)) if rf_weekly is not None else None
    after = w.iloc[1:]                     # first row is the start (all cash)
    contrib = d[['pnl_tr', 'pnl_us_local', 'pnl_fx', 'cash_interest', 'costs']].sum()/capital
    b = res.batches
    return {'portfolio': res.name, 'weeks': len(r),
            'cumulative_return': float(w.value.iloc[-1]/capital - 1),
            'mean_weekly_return': float(r.mean()),
            'annualised_return': float(ann_ret),
            'return_to_volatility': float(r.mean()/sd*np.sqrt(52)) if sd > 0 else np.nan,
            'excess_vs_money_market': float(np.prod(1 + r) - np.prod(1 + rf_weekly.reindex(r.index))) if excess is not None else np.nan,
            'sharpe_vs_money_market': float(excess.mean()/excess.std(ddof=1)*np.sqrt(52)) if excess is not None and excess.std(ddof=1) > 0 else np.nan,
            'annualised_volatility': float(r.std(ddof=1)*np.sqrt(52)) if len(r) > 1 else np.nan,
            'max_drawdown_daily': max_drawdown(d.value),
            'worst_week': float(r.min()), 'best_week': float(r.max()),
            'first_build_turnover': float(b.turnover.iloc[0]) if len(b) else 0.,
            'avg_weekly_turnover': float(after.turnover.iloc[1:].fillna(0).mean()) if len(after) > 1 else 0.,
            'missed_orders': int(b.missed_orders.sum()) if len(b) else 0,
            'min_fill_factor': float(b.fill_factor.min()) if len(b) else 1.,
            'total_costs_try': float(d.costs.sum()), 'costs_pct_capital': float(d.costs.sum()/capital),
            'avg_weight_tr': float(after.weight_tr.mean()), 'avg_weight_us': float(after.weight_us.mean()),
            'avg_weight_cash': float((after.weight_cash_try + after.weight_cash_usd).mean()),
            'contrib_tr_assets': float(contrib.pnl_tr), 'contrib_us_assets_usd': float(contrib.pnl_us_local),
            'contrib_currency': float(contrib.pnl_fx), 'contrib_cash_interest': float(contrib.cash_interest),
            'contrib_costs': float(-contrib.costs),
            'max_accounting_error_try': float(d.accounting_error.abs().max())}

# SECTION Walk-forward validation
def walk_forward_choices(weekly_returns, decisions, initial_weeks=4, fold_weeks=3, base='base'):
    """Choose the setting with the highest past net growth, using only weeks already valued.

    The first `initial_weeks` decisions use the Phase 2 setting (nothing to choose from yet).
    After that, every `fold_weeks` decisions the choice is refreshed. Ties keep the first
    column, which is the Phase 2 setting.
    """
    columns = [base] + [c for c in weekly_returns.columns if c != base]
    wr = weekly_returns[columns]
    choice, folds, current = {}, [], base
    for i, d in enumerate(decisions):
        cutoff = pd.Timestamp(d) - pd.Timedelta(days=3)
        if i >= initial_weeks and (i - initial_weeks) % fold_weeks == 0:
            past = wr.loc[wr.index <= cutoff].dropna(how='all')
            growth = (1 + past.fillna(0)).prod() - 1
            current = growth.idxmax()
            folds.append({'fold_start': pd.Timestamp(d).date().isoformat(), 'weeks_used': len(past),
                          'last_week_used': past.index.max().date().isoformat(), 'chosen': current,
                          'chosen_past_growth': float(growth[current]), 'base_past_growth': float(growth[base])})
        choice[pd.Timestamp(d)] = current
    return choice, pd.DataFrame(folds)

def fold_table(results, decisions, initial_weeks=4, fold_weeks=3):
    """Net return of each portfolio in the development block and in each later fold."""
    fridays = [pd.Timestamp(d) + pd.Timedelta(days=4) for d in decisions]
    starts = [0] + list(range(initial_weeks, len(decisions), fold_weeks))
    rows = []
    for k, s in enumerate(starts):
        e = starts[k+1] if k + 1 < len(starts) else len(decisions)
        row = {'block': 'development' if k == 0 else f'fold {k}',
               'first_decision': pd.Timestamp(decisions[s]).date().isoformat(),
               'last_valuation': fridays[e-1].date().isoformat(), 'weeks': e - s}
        for res in results:
            v = res.daily.value
            start_value = v.loc[pd.Timestamp(decisions[s]) - pd.Timedelta(days=3)]
            row[res.name] = float(v.loc[fridays[e-1]]/start_value - 1)
        rows.append(row)
    return pd.DataFrame(rows)

# SECTION Variants for the sensitivity analysis
def variants():
    """One change at a time from the Phase 2 setting. Declared before looking at results."""
    b = Config()
    return {
        'base': (b, 'inverse_vol'),
        'penalty_0': (replace(b, correlation_penalty=0.0), 'inverse_vol'),
        'penalty_0.5': (replace(b, correlation_penalty=0.5), 'inverse_vol'),
        'equal_weights': (b, 'equal'),
        'k_4': (replace(b, assets_per_market=4), 'inverse_vol'),
        'k_10': (replace(b, assets_per_market=10), 'inverse_vol'),
        'short_2w': (replace(b, short_weeks=2), 'inverse_vol'),
        'long_8w': (replace(b, long_weeks=8), 'inverse_vol'),
        'cap_10': (replace(b, asset_cap=0.10), 'inverse_vol'),
        'floor_30': (replace(b, market_floor=0.30), 'inverse_vol'),
        'floor_40': (replace(b, market_floor=0.40), 'inverse_vol'),
    }

def precompute_targets(md, decisions, cfg, weighting):
    return {pd.Timestamp(d): phase2_target(md, d, cfg, weighting) for d in decisions}
