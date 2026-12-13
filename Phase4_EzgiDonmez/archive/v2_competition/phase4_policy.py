"""DS588 Phase 4, step 3: two portfolio policy changes. Neither uses new information,
so they are reported separately from the information extension.

1. Money market sleeve. Whatever v1.1 / v2 leaves in TRY cash is invested in Turkish money
   market funds (the same name rule as the cash benchmark: 'PARA PİYASASI'), chosen among the
   funds that pass the v1.1 data checks and hold at least `mmf_min_aum_try`, ranked by 12-week
   return, split equally over at least `mmf_count` funds and never above the 15% asset cap
   (counting what the algorithm already holds in that fund). The algorithm's own target keeps
   the 20%-50% market limits exactly as in v1.1; the sleeve only adds money market funds on top,
   as a cash substitute, so with the sleeve the Turkish total may exceed 50%. Whether this is
   allowed depends on the instructor's competition rules.

2. No-trade band. At each decision, an asset whose target weight is within `band` of its
   current (drifted) weight is not traded: its target is set to the current weight. Held
   positions above the asset cap are always traded back. If the band would push a market's
   total outside 20%-50% (with the sleeve: below 20%, as the sleeve lifts the Turkish total),
   that market trades to its full target. Cash absorbs the rest;
   if cash would go negative, purchases that are not held are scaled down.
"""
from dataclasses import dataclass
import math
import numpy as np
import pandas as pd
import phase2_algorithm as p2
import phase3_backtest as p3

@dataclass(frozen=True)
class PolicyConfig:
    mmf_sleeve: bool = False
    mmf_count: int = 3
    mmf_min_aum_try: float = 100_000_000.0
    band: float = 0.0                   # absolute weight, e.g. 0.02 = 2 percentage points; 0 = off
    asset_cap: float = 0.15
    market_floor: float = 0.20
    market_ceiling: float = 0.50
    sleeve_both_markets: bool = False   # v2 rules: each market total between floor and 1 - floor

def _fill(w, amount, ranked, n_min, cap):
    """Spread `amount` equally over at least n_min of the ranked assets, never above the cap
    (counting weight already held). Returns what could not be placed."""
    n = max(n_min, math.ceil(amount/cap - 1e-12))
    left = amount
    ranked = list(ranked)
    while left > 1e-12 and ranked:
        batch, ranked = ranked[:n], ranked[n:]
        share = left/len(batch)
        for a in batch:
            add = min(share, max(cap - float(w.get(a, 0.0)), 0.0))
            w.loc[a] = float(w.get(a, 0.0)) + add
            left -= add
    return left

def sleeve_candidates(md, monday, info, pcfg, cfg=p2.Config()):
    """Ranked TRY money market funds and USD T-bill ETFs that pass the v1.1 data checks at this decision,
    plus the inputs of the switch rule. Everything is read on or before the Friday cutoff."""
    weekly, _, _, cutoff = p2.weekly_information(md.prices, md.meta, p3.decision_time(monday), cfg, md.no_trade)
    meta = md.meta.reindex(weekly.columns)
    proxy = meta.cash_proxy.astype(bool)
    mmf = weekly.columns[meta.market.eq('TR') & proxy]
    aum = info.aum.loc[info.aum.index <= cutoff].ffill().iloc[-1].reindex(mmf)
    mmf = mmf[aum.ge(pcfg.mmf_min_aum_try).to_numpy()]
    tb = weekly.columns[meta.market.eq('US') & proxy]
    dv = info.dollar_volume.loc[(info.dollar_volume.index <= cutoff) &
                                (info.dollar_volume.index > cutoff - pd.Timedelta(weeks=cfg.long_weeks))]
    try_ranked = list((weekly[mmf].iloc[-1]/weekly[mmf].iloc[0] - 1).sort_values(ascending=False, kind='stable').index)
    usd_ranked = list(dv.median().reindex(tb).sort_values(ascending=False, kind='stable').index)
    fx = md.fx.loc[md.fx.index <= cutoff]
    fx_now = fx.iloc[-1]
    fx_4w = fx.loc[fx.index <= cutoff - pd.Timedelta(weeks=4)].iloc[-1]
    fx_1w = fx.loc[fx.index <= cutoff - pd.Timedelta(weeks=1)].iloc[-1]
    w4 = weekly.iloc[-1]/weekly.iloc[-5] - 1
    stats = {'cutoff': cutoff.date().isoformat(),
             'try_mmf_4w': float(w4.reindex(mmf).median()) if len(mmf) else np.nan,
             'usd_tbill_4w_in_try': float((1 + w4.reindex(tb).median())*(fx_now/fx_4w) - 1) if len(tb) else np.nan,
             'usdtry_1w': float(fx_now/fx_1w - 1)}
    return try_ranked, usd_ranked, stats

def add_cash_sleeve(target, md, monday, info, pcfg, policy='try', cfg=p2.Config(), log=None):
    """Move CASH:TRY into cash substitutes. policy: 'try', 'switch' or 'split_70_30' (see config_v2.json)."""
    w = target.copy()
    sleeve = float(w.get('CASH:TRY', 0.0))
    try_ranked, usd_ranked, st = sleeve_candidates(md, monday, info, pcfg, cfg)
    if policy == 'try':
        usd_share = 0.0
    elif policy == 'split_70_30':
        usd_share = 0.3
    elif policy == 'switch':
        go_usd = (st['usd_tbill_4w_in_try'] > st['try_mmf_4w']) or (st['usdtry_1w'] > 0.02)
        usd_share = 1.0 if go_usd else 0.0
    else:
        raise ValueError('policy must be try, switch or split_70_30')
    if sleeve > 1e-12:
        left = _fill(w, sleeve*usd_share, usd_ranked, pcfg.mmf_count, pcfg.asset_cap) if usd_share > 0 else 0.0
        left = _fill(w, sleeve*(1 - usd_share) + left, try_ranked, pcfg.mmf_count, pcfg.asset_cap)
        w.loc['CASH:TRY'] = max(left, 0.0)
    if log is not None:
        log.append({'decision': pd.Timestamp(monday).date().isoformat(), 'policy': policy, 'sleeve': sleeve,
                    'usd_share': usd_share, **st})
    return w

def add_mmf_sleeve(target, md, monday, info, pcfg, cfg=p2.Config()):
    """Step 3 version (TRY money market funds only), kept so step 3 reproduces unchanged."""
    w = target.copy()
    sleeve = float(w.get('CASH:TRY', 0.0))
    if sleeve <= 1e-12:
        return w
    weekly, _, _, cutoff = p2.weekly_information(md.prices, md.meta, p3.decision_time(monday), cfg, md.no_trade)
    meta = md.meta.reindex(weekly.columns)
    mmf = weekly.columns[meta.market.eq('TR') & meta.cash_proxy.astype(bool)]
    aum = info.aum.loc[info.aum.index <= cutoff].ffill().iloc[-1].reindex(mmf)
    mmf = mmf[aum.ge(pcfg.mmf_min_aum_try).to_numpy()]
    if not len(mmf):
        return w
    ret12 = (weekly[mmf].iloc[-1]/weekly[mmf].iloc[0] - 1).sort_values(ascending=False, kind='stable')
    n = max(pcfg.mmf_count, math.ceil(sleeve/pcfg.asset_cap - 1e-12))
    left = sleeve
    ranked = list(ret12.index)
    while left > 1e-12 and ranked:
        batch, ranked = ranked[:n], ranked[n:]
        share = left/len(batch)
        for a in batch:
            room = max(pcfg.asset_cap - float(w.get(a, 0.0)), 0.0)
            add = min(share, room)
            w.loc[a] = float(w.get(a, 0.0)) + add
            left -= add
    w.loc['CASH:TRY'] = max(left, 0.0)
    return w

class PolicyBacktest(p3.Backtest):
    """Phase 3 simulator with the no-trade band applied to every target before trading."""

    def __init__(self, md, sim=p3.SimConfig(), pcfg=PolicyConfig()):
        super().__init__(md, sim)
        self.pcfg = pcfg
        self.band_log = []

    def _banded(self, t_dec, target, u, cash, usd):
        b = self.pcfg
        ref = t_dec - 1
        P, fxr = self.M[ref], self.FX[ref]
        fxv = np.where(self.is_us, fxr, 1.0)
        held = u > 0
        C = np.zeros(len(u)); C[held] = u[held]*P[held]*fxv[held]
        V = cash + usd*fxr + C.sum()
        cur = pd.Series(C/V, index=self.assets); cur = cur[cur > 0]
        tgt = target.drop(['CASH:TRY', 'CASH:USD'], errors='ignore')
        ids = tgt.index.union(cur.index)
        tgt, cur = tgt.reindex(ids, fill_value=0.0), cur.reindex(ids, fill_value=0.0)
        hold = ((tgt - cur).abs() < b.band) & (cur <= b.asset_cap)
        new = tgt.where(~hold, cur)
        market = self.md.meta.market.reindex(ids)
        for m in ['TR', 'US']:
            if b.sleeve_both_markets:
                ceiling = 1.0 - b.market_floor          # v2 rules: cash substitutes in both markets
            else:
                ceiling = 1.0 if (m == 'TR' and b.mmf_sleeve) else b.market_ceiling
            if not b.market_floor - 1e-10 <= new[market.eq(m)].sum() <= ceiling + 1e-10:
                new[market.eq(m)] = tgt[market.eq(m)]; hold[market.eq(m)] = False
        cash_w = 1.0 - new.sum()
        if cash_w < -1e-12:
            buys = (~hold) & (new > cur)
            extra = new[buys] - cur[buys]
            need = -cash_w
            if extra.sum() >= need:
                new[buys] = cur[buys] + extra*(1 - need/extra.sum())
            else:
                new, hold = tgt.copy(), hold & False
            cash_w = 1.0 - new.sum()
        new = new[new > 1e-12]
        new.loc['CASH:TRY'] = max(cash_w, 0.0); new.loc['CASH:USD'] = 0.0
        new = new/new.sum()
        self.band_log.append({'decision': self.days[t_dec].date().isoformat(), 'assets_held_by_band': int(hold.sum()),
                              'weight_not_traded': float((tgt - cur)[hold].abs().sum())})
        return new

    def _batch(self, t_dec, t_end, target, u, cash, usd):
        if self.pcfg.band > 0:
            target = self._banded(t_dec, target, u, cash, usd)
        return super()._batch(t_dec, t_end, target, u, cash, usd)
