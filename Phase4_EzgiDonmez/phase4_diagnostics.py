"""DS588 Phase 4, step 1: do the non-price signals say anything before I build on them?

For each of the 13 Phase 3 decisions, on the assets that pass the v1.1 data checks:
  - signals known at the Friday cutoff (v1.1 score, flows, investors, fund size, dollar volume)
  - the next week's return (Friday cutoff to the following Friday, local currency)
Then, per market: weekly Spearman rank correlation (IC) between each signal and the next
week's return, on all eligible assets and on the top 100 by v1.1 score (the assets the
algorithm actually chooses from). Thirteen cross-sections are few, so this is a screen, not a test.

Run from Phase4_EzgiDonmez:  python phase4_diagnostics.py --project-root ../Phase1_EzgiDonmez
"""
import argparse, sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'archive/v1.1_price_only'))
import phase2_algorithm as p2
import phase3_backtest as p3
import phase4_signals as s4

def panel(md, info, cfg=p2.Config()):
    proxies = md.meta.index[md.meta.cash_proxy.astype(bool)]
    px = md.prices.ffill()
    rows = []
    for d in p3.decision_mondays(md.prices):
        t = p3.decision_time(d)
        weekly, _, _, cutoff = p2.weekly_information(md.prices, md.meta, t, cfg, md.no_trade)
        nxt = cutoff + pd.Timedelta(days=7)
        p0 = px.loc[px.index <= cutoff].iloc[-1]; p1 = px.loc[px.index <= nxt].iloc[-1]
        extra = s4.info_features(info, cutoff, cfg.short_weeks, cfg.long_weeks)
        for m in ['TR', 'US']:
            cols = weekly.columns.intersection(md.meta.index[md.meta.market.eq(m)])
            hurdle, _ = p2.cash_hurdle(weekly[cols], [x for x in proxies if x in cols], cfg)
            f, _ = p2.features_from_weekly(weekly[cols], cfg, hurdle)
            f = f[['score', 'trend_positive', 'annual_vol']].join(extra.reindex(cols))
            f['market'] = m; f['decision'] = pd.Timestamp(d).date().isoformat()
            f['next_week_return'] = (p1[cols]/p0[cols] - 1)
            f['cash_proxy'] = md.meta.cash_proxy.reindex(cols).astype(bool)
            rows.append(f)
    out = pd.concat(rows); out.index.name = 'asset_id'
    out['log_aum'] = np.log10(out.aum_try)
    out['log_investors'] = np.log10(out.investors + 1)
    out['log_dollar_volume'] = np.log10(out.median_dollar_volume + 1)
    return out.reset_index()

SIGNALS = {'TR': ['score', 'flow_short', 'flow_long', 'investor_growth', 'log_aum', 'log_investors'],
           'US': ['score', 'log_dollar_volume', 'relative_volume']}

def ic_table(df, top=None):
    rows = []
    for m, sigs in SIGNALS.items():
        for sig in sigs:
            ics = []
            for d, g in df[df.market.eq(m)].groupby('decision'):
                if top: g = g.nlargest(top, 'score')
                g = g[[sig, 'next_week_return']].dropna()
                if len(g) > 10: ics.append(g[sig].rank().corr(g.next_week_return.rank()))
            ics = pd.Series(ics)
            rows.append({'market': m, 'signal': sig, 'universe': f'top {top} by score' if top else 'all eligible',
                         'weeks': len(ics), 'mean_ic': ics.mean(), 't_stat': ics.mean()/ics.std(ddof=1)*np.sqrt(len(ics)),
                         'weeks_ic_positive': (ics > 0).mean()})
    return pd.DataFrame(rows)

def us_pick_liquidity(df, targets_path):
    t = pd.read_csv(targets_path)
    t = t[t.asset_id.str.startswith('US:')].merge(df[['asset_id', 'decision', 'median_dollar_volume', 'next_week_return']],
                                                  on=['asset_id', 'decision'], how='left')
    t['bucket'] = pd.cut(t.median_dollar_volume, [0, 1e5, 1e6, np.inf], labels=['< $100k', '$100k-1M', '>= $1M'])
    g = t.groupby('bucket', observed=True)
    return pd.DataFrame({'picks': g.size(), 'weight_share': g.weight.sum()/t.weight.sum(),
                         'mean_next_week_return': g.next_week_return.mean(),
                         'weighted_next_week_return': g.apply(lambda x: np.average(x.next_week_return, weights=x.weight))})

def category_flows(md, info, root):
    """Weekly net new money per TR category, as a share of the category's value a week earlier."""
    cat = pd.read_csv(Path(root)/'Data/Processed/instruments.csv', usecols=['asset_id', 'category']).set_index('asset_id').category
    fr = pd.date_range(info.shares.index.min(), info.shares.index.max(), freq='W-FRI')
    sh = info.shares.reindex(info.shares.index.union(fr)).ffill().reindex(fr)
    px = md.prices.reindex(columns=sh.columns)
    px = px.reindex(px.index.union(fr)).ffill().reindex(fr)
    aum = info.aum.reindex(info.aum.index.union(fr)).ffill().reindex(fr)
    flow_try = (sh - sh.shift(1))*px                      # new shares x price = net new money
    out = {}
    for c in ['money_market', 'equity_tr', 'gold', 'bond', 'participation', 'flexible']:
        ids = cat.index[cat.eq(c)].intersection(sh.columns)
        out[c] = flow_try[ids].sum(axis=1, min_count=1)/aum[ids].shift(1).sum(axis=1, min_count=1)
    out = pd.DataFrame(out).iloc[1:]
    fx = md.fx.reindex(md.fx.index.union(fr)).ffill().reindex(fr)
    out['usdtry_next_week'] = (fx.shift(-1)/fx - 1).reindex(out.index)
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root', default='../Phase1_EzgiDonmez')
    root = ap.parse_args().project_root
    out = HERE/'diagnostics'
    md = p3.load_market_data(root)
    info = s4.InfoData(root, list(md.prices.columns))
    df = panel(md, info)
    df.to_csv(out/'signal_panel.csv', index=False)
    ic = pd.concat([ic_table(df), ic_table(df, top=100)], ignore_index=True)
    ic.to_csv(out/'ic_summary.csv', index=False)
    liq = us_pick_liquidity(df, HERE.parent/'Phase3_EzgiDonmez/results/targets_base.csv')
    liq.to_csv(out/'us_picks_by_liquidity.csv')
    cf = category_flows(md, info, root)
    cf.to_csv(out/'category_flows_weekly.csv')
    pd.set_option('display.width', 200)
    print(ic.round(3).to_string(index=False)); print(); print(liq.round(4).to_string()); print()
    print(cf.round(4).to_string()); print()
    print('corr(next-week USD/TRY change, this week flow):'); print(cf.corr(method='spearman')['usdtry_next_week'].round(2).to_string())
