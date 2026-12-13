"""DS588 Phase 4: additional (non-price) information.

Two sources, both already in the Phase 1 raw files:

TEFAS (Turkish funds), reported by TEFAS for each fund and each pricing day, in the same
row as the unit price:
  shares     Tedavüldeki Pay Sayısı  units in circulation (changes only when investors buy or redeem)
  investors  Kişi Sayısı             number of investors (0 for exchange-traded BYFs, which are held via MKK)
  aum        Fon Toplam Değer        total fund value in TRY

Yahoo Finance (US ETFs), per trading day:
  dollar_volume = close x volume     value traded on the exchange that day, in USD

Availability: all of these are published with the day's price (TEFAS in the evening of the
pricing day, Yahoo after the US close), so a value dated on or before the Friday cutoff is
known at the Monday 09:00 decision. The functions below only ever look at rows dated on or
before the cutoff. Revisions: I have one snapshot of each source (TEFAS exported 9-10 Oct 2026,
Yahoo retrieved_at_utc in the file) and have not checked whether TEFAS later revises shares,
investors or fund value. Yahoo volume can be corrected slightly in the days after a trade (late
prints). So a value used for a past decision may differ slightly from what was published at the
time; this is a stated limitation of the Phase 4 results.

Volume, shares, investors and fund value are never used in Phase 2 (v1.1).
"""
from pathlib import Path
import numpy as np
import pandas as pd

def _tr_number(s):
    """TEFAS mixes formats: '3,465327' (decimal comma) and '619148838.00' (decimal point)."""
    s = s.astype(str).str.strip()
    comma = s.str.contains(',', regex=False)
    out = pd.to_numeric(s.where(~comma), errors='coerce')
    out[comma] = pd.to_numeric(s[comma].str.replace('.', '', regex=False)
                               .str.replace(',', '.', regex=False), errors='coerce')
    return out

def load_tr_fund_info(project_root, assets=None):
    """Date x asset panels of shares, investors and aum from the raw TEFAS exports."""
    root = Path(project_root)
    frames = []
    for path in sorted((root/'Data/Raw/tr').glob('*.csv')):
        name = path.stem.lower()
        if 'borsa' not in name and 'menkul' not in name:
            continue
        with path.open(encoding='utf-8-sig') as stream:
            for skip, line in enumerate(stream):
                if line.startswith('Fon Kodu,'): break
            else: raise ValueError('Missing TEFAS header: ' + path.name)
        d = pd.read_csv(path, skiprows=skip, dtype=str,
                        usecols=['Fon Kodu', 'Tarih', 'Tedavüldeki Pay Sayısı', 'Kişi Sayısı', 'Fon Toplam Değer'])
        out = pd.DataFrame({'date': pd.to_datetime(d.Tarih, format='%d.%m.%Y'),
                            'asset_id': 'TR:' + d['Fon Kodu'],
                            'shares': _tr_number(d['Tedavüldeki Pay Sayısı']),
                            'investors': _tr_number(d['Kişi Sayısı']),
                            'aum': _tr_number(d['Fon Toplam Değer'])})
        frames.append(out)
    rows = pd.concat(frames, ignore_index=True).drop_duplicates(['date', 'asset_id'])
    if assets is not None:
        rows = rows[rows.asset_id.isin(assets)]
    for c in ['shares', 'aum']:
        rows.loc[~(rows[c] > 0), c] = np.nan
    rows.loc[~(rows.investors >= 0), 'investors'] = np.nan
    return {c: rows.pivot(index='date', columns='asset_id', values=c).sort_index()
            for c in ['shares', 'investors', 'aum']}

def load_us_dollar_volume(project_root, assets=None):
    root = Path(project_root)
    frames = []
    for path in sorted((root/'Data/Raw/us').glob('us_etf_daily*.csv')):
        d = pd.read_csv(path, usecols=['date', 'ticker', 'close', 'volume'])
        d['date'] = pd.to_datetime(d.date, format='%Y-%m-%d')
        d['asset_id'] = 'US:' + d.ticker.astype(str)
        d['dollar_volume'] = pd.to_numeric(d.close, errors='coerce')*pd.to_numeric(d.volume, errors='coerce')
        frames.append(d[['date', 'asset_id', 'dollar_volume']])
    rows = pd.concat(frames, ignore_index=True).drop_duplicates(['date', 'asset_id'])
    if assets is not None:
        rows = rows[rows.asset_id.isin(assets)]
    rows.loc[~(rows.dollar_volume >= 0), 'dollar_volume'] = np.nan
    return rows.pivot(index='date', columns='asset_id', values='dollar_volume').sort_index()

class InfoData:
    """All non-price panels, loaded once."""
    def __init__(self, project_root, assets=None):
        tr = load_tr_fund_info(project_root, assets)
        self.shares, self.investors, self.aum = tr['shares'], tr['investors'], tr['aum']
        self.dollar_volume = load_us_dollar_volume(project_root, assets)

def _asof(panel, when):
    """Last value on or before `when` for every column (no later rows can enter)."""
    p = panel.loc[panel.index <= when]
    return p.ffill().iloc[-1] if len(p) else pd.Series(np.nan, index=panel.columns)

def info_features(info, cutoff, short_weeks=4, long_weeks=12):
    """Non-price features known at the Friday cutoff, one row per asset.

    TR funds
      aum_try          fund value at the cutoff
      investors        investor count at the cutoff (0 for BYFs)
      flow_short       net new money over `short_weeks`: shares now / shares then - 1.
                       Share count changes only through purchases and redemptions, so price moves
                       do not enter this measure.
      flow_long        the same over `long_weeks`
      investor_growth  investors now / investors `short_weeks` ago - 1
    US ETFs
      median_dollar_volume  median daily close x volume over the `long_weeks` window
      relative_volume       mean daily dollar volume of the last `short_weeks` / of the whole window
    """
    cutoff = pd.Timestamp(cutoff)
    t_short = cutoff - pd.Timedelta(weeks=short_weeks)
    t_long = cutoff - pd.Timedelta(weeks=long_weeks)
    sh_now, sh_s, sh_l = (_asof(info.shares, t) for t in (cutoff, t_short, t_long))
    inv_now, inv_s = _asof(info.investors, cutoff), _asof(info.investors, t_short)
    tr = pd.DataFrame({'aum_try': _asof(info.aum, cutoff), 'investors': inv_now,
                       'flow_short': sh_now/sh_s - 1, 'flow_long': sh_now/sh_l - 1,
                       'investor_growth': (inv_now/inv_s.where(inv_s > 0)) - 1})
    dv = info.dollar_volume
    w = dv.loc[(dv.index > t_long) & (dv.index <= cutoff)]
    recent = w.loc[w.index > t_short]
    us = pd.DataFrame({'median_dollar_volume': w.median(),
                       'relative_volume': recent.mean()/w.mean().where(w.mean() > 0)})
    return pd.concat([tr, us], axis=0).replace([np.inf, -np.inf], np.nan)
