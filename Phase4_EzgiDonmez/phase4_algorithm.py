"""DS588 Phase 4: the v1.1 price-only algorithm extended with non-price information.

What changes compared with v1.1 (archive/v1.1_price_only/phase2_algorithm.py, imported unchanged):
  1. Selection score. In each market the v1.1 score is blended with the rank of one
     information signal known at the Friday cutoff:
        TR funds  net new money over the short window (share count growth, phase4_signals)
        US ETFs   relative dollar volume (last short window / whole long window)
        score_v2 = (1 - info_weight) * score_v1.1 + info_weight * info_rank
     A missing signal gets the neutral rank 0.5.
  2. Optional liquidity floor (off by default): US median dollar volume and TR fund value.
What does not change: eligibility checks, cash hurdle, trend and market budget (breadth),
correlation-penalised greedy selection, inverse-volatility water filling, all limits.
With info_weight = 0 and no floor the target is exactly the v1.1 target (checked in run_phase4.py).
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent/'archive/v1.1_price_only'))
import phase2_algorithm as p2
from phase2_algorithm import Config, InfeasibleTarget
import phase4_signals as s4

INFO_SIGNAL = {'TR': 'flow_short', 'US': 'relative_volume'}

@dataclass(frozen=True)
class InfoConfig:
    info_weight: float = 0.25           # share of the selection score taken by the information rank
    us_min_dollar_volume: float = 0.0   # liquidity floor, USD per day (median over the long window); 0 = off
    tr_min_aum_try: float = 0.0         # liquidity floor, fund value in TRY at the cutoff; 0 = off
    info_markets: tuple = ('TR', 'US')  # markets whose score uses the information rank
    buffer_rank: int = 0                # turnover buffer: a held asset keeps its seat while its score rank
                                        # in the market is at most this; 0 = off
    version: str = 'phase4-price-plus-info-v2.0'

    def validate(self):
        if not 0 <= self.info_weight <= 1:
            raise ValueError('info_weight must be between 0 and 1')
        if self.us_min_dollar_volume < 0 or self.tr_min_aum_try < 0:
            raise ValueError('Liquidity floors must be nonnegative')
        if self.buffer_rank < 0:
            raise ValueError('buffer_rank must be 0 (off) or positive')

def liquidity_ok(extra, meta, cols, icfg):
    """True where the asset passes the floor. With a floor on, a missing value fails."""
    ok = pd.Series(True, index=cols)
    us = meta.market.reindex(cols).eq('US'); tr = ~us
    if icfg.us_min_dollar_volume > 0:
        ok[us] = extra.median_dollar_volume.reindex(cols)[us].ge(icfg.us_min_dollar_volume).to_numpy()
    if icfg.tr_min_aum_try > 0:
        ok[tr] = extra.aum_try.reindex(cols)[tr].ge(icfg.tr_min_aum_try).to_numpy()
    return ok

def greedy_with_keep(ids, score, returns, k, penalty, keep=()):
    """p2.greedy_diverse, except that the assets in `keep` take the first seats (in score order).
    The remaining seats are filled exactly as in v1.1, penalising correlation with every asset
    already seated, kept ones included. With keep empty the result equals p2.greedy_diverse."""
    ids = np.asarray(ids); order = np.argsort(ids, kind='stable')
    ids, score, returns = ids[order], np.asarray(score)[order], np.asarray(returns)[:, order]
    z = returns - returns.mean(axis=0)
    norm = np.linalg.norm(z, axis=0)
    if (norm <= 1e-14).any(): raise ValueError('Undefined correlation')
    z /= norm
    redundant = np.zeros(len(ids)); available = np.ones(len(ids), dtype=bool)
    pos = {a: i for i, a in enumerate(ids)}
    kept = sorted([pos[a] for a in keep if a in pos], key=lambda j: (-score[j], ids[j]))[:k]
    selected, trace = [], []
    def seat(j, utility, how):
        nonlocal redundant
        trace.append({'seat': len(selected) + 1, 'asset_id': ids[j], 'score': float(score[j]),
                      'max_positive_correlation': float(redundant[j]), 'selection_utility': float(utility), 'how': how})
        selected.append(ids[j]); available[j] = False
        corr = np.clip(z.T @ z[:, j], -1, 1)
        redundant = np.maximum(redundant, np.maximum(corr, 0))
    for j in kept:
        seat(j, score[j] - penalty*redundant[j], 'kept by buffer')
    while len(selected) < min(k, len(ids)):
        utility = score - penalty*redundant
        utility[~available] = -np.inf
        j = int(np.argmax(utility))
        seat(j, utility[j], 'greedy')
    return selected, pd.DataFrame(trace)

def market_target_v2(weekly, market, extra, cfg=Config(), icfg=InfoConfig(), hurdle=(0.0, 0.0), prev_selected=()):
    """p2.market_target with the blended selection score. Budget and sizing as in v1.1."""
    n = weekly.shape[1]; k = min(n, cfg.assets_per_market)
    if k*cfg.asset_cap < cfg.market_floor - 1e-12:
        raise InfeasibleTarget(f'Only {n} eligible assets in {market}: cannot satisfy market minimum')
    f, r = p2.features_from_weekly(weekly, cfg, hurdle)
    breadth = float(f.trend_positive.mean())          # price only, over all eligible assets
    desired = cfg.market_floor + (cfg.market_ceiling - cfg.market_floor)*breadth
    budget = min(desired, k*cfg.asset_cap)
    signal = extra[INFO_SIGNAL[market]].reindex(f.index)
    f['info_signal'] = signal
    f['info_rank'] = signal.rank(method='average', pct=True).fillna(0.5)
    f['price_score'] = f.score
    lam = icfg.info_weight if market in icfg.info_markets else 0.0
    f['score'] = (1 - lam)*f.price_score + lam*f.info_rank
    keep = ()
    if icfg.buffer_rank > 0 and len(prev_selected):
        rank = f.score.rank(ascending=False, method='first')
        keep = [a for a in prev_selected if a in rank.index and rank[a] <= icfg.buffer_rank]
    if keep:
        chosen, trace = greedy_with_keep(f.index, f.score.to_numpy(), r, k, cfg.correlation_penalty, keep)
    else:
        chosen, trace = p2.greedy_diverse(f.index, f.score.to_numpy(), r, k, cfg.correlation_penalty)
    a = 1/np.maximum(f.loc[chosen, 'annual_vol'].to_numpy(), cfg.annual_vol_floor)
    weights = pd.Series(p2.capped_proportional(a, budget, cfg.asset_cap), index=chosen)
    stats = {'eligible_assets': n, 'selected_assets': k, 'breadth': breadth, 'hurdle_short': hurdle[0],
             'hurdle_long': hurdle[1], 'desired_budget': desired, 'actual_budget': budget,
             'capacity_clipped': bool(budget < desired - 1e-12), 'info_signal': INFO_SIGNAL[market],
             'info_missing_share': float(signal.isna().mean())}
    return weights, f, trace, stats

def make_target_v2(prices, meta, decision_time, info, cfg=Config(), icfg=InfoConfig(), no_trade=None, prev_selected=()):
    """prev_selected: assets the algorithm selected at the previous decision (used only by the buffer)."""
    icfg.validate()
    weekly, sources, eligibility, cutoff = p2.weekly_information(prices, meta, decision_time, cfg, no_trade)
    extra = s4.info_features(info, cutoff, cfg.short_weeks, cfg.long_weeks)   # rows dated <= cutoff only
    ok = liquidity_ok(extra, meta, weekly.columns, icfg)
    eligibility['liquidity_ok'] = ok.reindex(eligibility.index, fill_value=False).astype(bool)
    weekly, sources = weekly.loc[:, ok], sources.loc[:, ok]
    proxies = meta.index[meta['cash_proxy'].astype(bool)] if 'cash_proxy' in meta else []
    allocations, features, traces, stats = [], [], [], {}
    for market in ['TR', 'US']:
        cols = weekly.columns.intersection(meta.index[meta.market.eq(market)])
        hurdle, n_proxy = p2.cash_hurdle(weekly[cols], [x for x in proxies if x in cols], cfg)
        w, f, trace, stat = market_target_v2(weekly[cols], market, extra, cfg, icfg, hurdle, prev_selected)
        stat['cash_benchmarks'] = n_proxy
        f['market'] = market; trace['market'] = market
        allocations.append(w); features.append(f); traces.append(trace); stats[market] = stat
    weights = pd.concat(allocations)
    weights.loc['CASH:TRY'] = max(0., 1. - weights.sum()); weights.loc['CASH:USD'] = 0.
    f = pd.concat(features)
    target = weights.rename('weight').to_frame(); target.index.name = 'asset_id'
    target = target.join(meta[['market', 'currency', 'name', 'fund_type']])
    target = target.join(f[['price_score', 'info_signal', 'info_rank', 'score', 'momentum_short',
                            'momentum_long', 'annual_vol', 'trend_positive']])
    target['latest_price_date'] = sources.iloc[-1].reindex(target.index)
    for currency in ['TRY', 'USD']:
        target.loc['CASH:' + currency, ['market', 'currency', 'name', 'fund_type']] = ['CASH', currency, 'Uninvested cash', 'cash']
    if not np.isclose(target.weight.sum(), 1) or target.weight.lt(-1e-12).any():
        raise ArithmeticError('Weights must be nonnegative and sum to one')
    if target.loc[target.market.isin(['TR', 'US']), 'weight'].gt(cfg.asset_cap + 1e-10).any():
        raise ArithmeticError('Asset cap violated')
    for market in ['TR', 'US']:
        total = target.loc[target.market.eq(market), 'weight'].sum()
        if not cfg.market_floor - 1e-10 <= total <= cfg.market_ceiling + 1e-10:
            raise ArithmeticError('Market limits violated')
    return {'target': target, 'features': f, 'eligibility': eligibility,
            'trace': pd.concat(traces, ignore_index=True), 'market_stats': stats,
            'decision_time': pd.Timestamp(decision_time).isoformat(), 'price_cutoff': str(cutoff.date()),
            'config': asdict(cfg), 'info_config': asdict(icfg)}
