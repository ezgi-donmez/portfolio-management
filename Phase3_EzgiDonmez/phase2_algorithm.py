"""DS588 Phase 2: price-only target weights for Turkish funds, US ETFs and cash.

The algorithm produces target weights only. It does not execute
trades and it is not a return backtest (that is Phase 3).

Only prices enter the decision: closing prices for returns, and for US ETFs the
daily open/high/low/close to detect days without real trading. Volume, fund size,
categories, news and macro data are never read.
"""
from dataclasses import dataclass, asdict, replace
from pathlib import Path
import json
import time
import tracemalloc
import numpy as np
import pandas as pd

# SECTION Configuration
@dataclass(frozen=True)
class Config:
    long_weeks: int = 12            # long momentum window (13 weekly prices)
    short_weeks: int = 4            # short momentum window
    assets_per_market: int = 6      # selected assets per market
    asset_cap: float = 0.15         # max weight of one asset in the whole portfolio
    market_floor: float = 0.20      # min weight of each market
    market_ceiling: float = 0.50    # max weight of each market
    annual_vol_floor: float = 0.05  # volatility floor for scoring and sizing
    correlation_penalty: float = 0.25
    jump_tr: float = 0.25           # one-day move treated as a data problem (TR)
    jump_us: float = 0.40           # one-day move treated as a data problem (US)
    stale_share_max: float = 0.50   # max share of flat-price days (US) in the window
    version: str = 'phase2-price-only-v1.1'

    def validate(self):
        numeric = [v for v in asdict(self).values() if isinstance(v, (int, float))]
        if not np.isfinite(numeric).all():
            raise ValueError('Configuration values must be finite')
        if not 1 <= self.short_weeks < self.long_weeks:
            raise ValueError('Require 1 <= short_weeks < long_weeks')
        if not all(isinstance(x, int) for x in [self.short_weeks, self.long_weeks, self.assets_per_market]):
            raise ValueError('Windows and seat count must be integers')
        if not 0 < self.market_floor <= self.market_ceiling <= .5:
            raise ValueError('Require 0 < market_floor <= market_ceiling <= .5')
        if self.assets_per_market < 2 or not 0 < self.asset_cap < self.market_floor:
            raise ValueError('At least two seats; 0 < asset_cap < market_floor')
        if self.assets_per_market * self.asset_cap < self.market_floor:
            raise ValueError('Selected capacity cannot satisfy market minimum')
        if self.annual_vol_floor <= 0 or not 0 <= self.correlation_penalty <= 1:
            raise ValueError('Invalid volatility floor or correlation penalty')
        if min(self.jump_tr, self.jump_us) <= 0:
            raise ValueError('Jump thresholds must be positive')
        if not 0 < self.stale_share_max < 1:
            raise ValueError('stale_share_max must be between 0 and 1')

class InfeasibleTarget(ValueError):
    """No target can satisfy the rules. This is not an instruction to sell everything."""

# SECTION Read permitted data
# Cash benchmarks are defined by a fixed name rule, the same way for every fund.
# They are only used as the hurdle a trend must beat; they are not chosen by return.
TR_CASH_PATTERN = r'PARA PİYASASI'
US_CASH_PATTERN = r'T-BILL|TREASURY BILL|0-3 MONTH TREASURY'

def cash_proxy_flags(meta):
    name = meta['name'].fillna('').str.upper()
    tr = meta.market.eq('TR') & name.str.contains(TR_CASH_PATTERN, regex=True)
    us = (meta.market.eq('US') & name.str.contains(US_CASH_PATTERN, regex=True)
          & ~name.str.contains('ENHANCED', regex=False))
    return tr | us

def load_raw_prices(project_root):
    """Read raw prices and the fixed access scope from the Phase 1 folder.

    Returns (prices, meta, no_trade):
      prices   date x asset price panel (US adj_close, TEFAS unit price, BYF bulletin price)
      meta     identifiers, market, currency, name, fund type, cash-benchmark flag
      no_trade date x asset True where a US ETF had open == high == low == close
               (no trade, or only one trade price all day)
    Volume, size, categories and Phase 1 eligibility columns are not read.
    """
    root = Path(project_root)
    cols = ['asset_id','market','symbol','name','fund_type','currency',
            'is_private','is_hedge_fund','is_leveraged_or_inverse']
    meta = pd.read_csv(root/'Data/Processed/instruments.csv', usecols=cols)
    truth = lambda s: s.astype(str).str.lower().eq('true')
    scope = ((meta.market.eq('TR') & ~truth(meta.is_private) & ~truth(meta.is_hedge_fund)) |
             (meta.market.eq('US') & ~truth(meta.is_leveraged_or_inverse)))
    meta = meta.loc[scope].set_index('asset_id').sort_index()
    if not meta.index.is_unique:
        raise ValueError('Duplicate instrument identifiers')
    meta['cash_proxy'] = cash_proxy_flags(meta)
    us_files = sorted((root/'Data/Raw/us').glob('us_etf_daily*.csv'))
    tr_files = sorted((root/'Data/Raw/tr').glob('*.csv'))
    if not us_files or not tr_files:
        raise FileNotFoundError('Raw TR and US CSV files are required (Phase 1 Data/Raw folder)')
    frames, flat_frames = [], []
    for path in us_files:
        d = pd.read_csv(path, usecols=['date','ticker','open','high','low','close','adj_close'])
        d['date'] = pd.to_datetime(d.date, format='%Y-%m-%d')
        d['asset_id'] = 'US:' + d.ticker.astype(str)
        d['price'] = pd.to_numeric(d.adj_close, errors='coerce')
        o, h, l, c = (pd.to_numeric(d[x], errors='coerce') for x in ['open','high','low','close'])
        d['no_trade'] = (h == l) & (o == c) & (h == c)
        frames.append(d[['date','asset_id','price']])
        flat_frames.append(d[['date','asset_id','no_trade']])
    for path in tr_files:
        name = path.stem.lower()
        kind = 'BYF' if 'borsa' in name else 'YAT' if 'menkul' in name else None
        if kind is None:
            continue
        with path.open(encoding='utf-8-sig') as stream:
            for skip, line in enumerate(stream):
                if line.startswith('Fon Kodu,'): break
            else: raise ValueError('Missing TEFAS header: ' + path.name)
        pc = 'Borsa Bülten Fiyatı' if kind == 'BYF' else 'Fiyat'
        d = pd.read_csv(path, skiprows=skip, dtype=str, usecols=['Fon Kodu','Tarih',pc])
        d['date'] = pd.to_datetime(d.Tarih, format='%d.%m.%Y')
        d['asset_id'] = 'TR:' + d['Fon Kodu']
        d['price'] = pd.to_numeric(d[pc].str.replace(',','.',regex=False), errors='coerce')
        frames.append(d[['date','asset_id','price']])
    rows = pd.concat(frames, ignore_index=True)
    rows = rows[rows.asset_id.isin(meta.index)].copy()
    rows.loc[~np.isfinite(rows.price) | rows.price.le(0), 'price'] = np.nan
    dupe = rows[rows.duplicated(['date','asset_id'],keep=False)]
    if len(dupe) and dupe.groupby(['date','asset_id']).price.nunique().gt(1).any():
        raise ValueError('Conflicting price snapshots: resolve explicitly')
    rows = rows.drop_duplicates(['date','asset_id'])
    prices = rows.pivot(index='date', columns='asset_id', values='price').sort_index()
    flat = pd.concat(flat_frames, ignore_index=True).drop_duplicates(['date','asset_id'])
    flat = flat[flat.asset_id.isin(prices.columns)]
    no_trade = (flat.pivot(index='date', columns='asset_id', values='no_trade').astype(bool)
                .reindex(index=prices.index, columns=prices.columns, fill_value=False))
    return prices, meta.reindex(prices.columns), no_trade

# SECTION Weekly information set
def friday_cutoff(decision_time):
    """Decision on Monday 09:00 Istanbul (06:00 UTC) uses prices up to the previous Friday."""
    t = pd.Timestamp(decision_time)
    if t.tzinfo is None: raise ValueError('Decision timestamp needs a time zone')
    t = t.tz_convert('UTC')
    if t.weekday() != 0 or t < t.normalize() + pd.Timedelta(hours=6):
        raise ValueError('Use a Monday at or after 06:00 UTC')
    return (t.normalize() - pd.Timedelta(days=3)).tz_localize(None)

def weekly_information(prices, meta, decision_time, cfg=Config(), no_trade=None):
    cfg.validate()
    if not prices.index.is_unique or not prices.columns.is_unique:
        raise ValueError('Dates and asset identifiers must be unique')
    if not prices.index.is_monotonic_increasing:
        raise ValueError('Prices must be sorted by date')
    if not prices.columns.isin(meta.index).all():
        raise ValueError('Every price column needs metadata')
    cutoff = friday_cutoff(decision_time)
    ends = pd.date_range(end=cutoff, periods=cfg.long_weeks+1, freq='W-FRI')
    start = ends[0] - pd.Timedelta(days=4)
    # Future rows are removed here, before any eligibility rule or signal is computed.
    h = prices.loc[(prices.index>=start) & (prices.index<=cutoff)].copy()
    h = h.where(np.isfinite(h) & h.gt(0))
    if h.empty: raise InfeasibleTarget('No observations before the cutoff')
    weekly = h.resample('W-FRI').last().reindex(ends)
    dates = pd.DataFrame(np.broadcast_to(h.index.to_numpy()[:,None],h.shape),
                         index=h.index,columns=h.columns).where(h.notna())
    sources = dates.resample('W-FRI').last().reindex(ends)
    complete = weekly.notna().all()
    jump = pd.Series(False,index=h.columns)
    for market, threshold in [('TR',cfg.jump_tr),('US',cfg.jump_us)]:
        cols = meta.index[meta.market.eq(market)].intersection(h.columns)
        local = h[cols].dropna(how='all')
        previous = local.ffill().shift(1)   # previous observed quote, used only for this check
        jump.loc[cols] = (local/previous-1).abs().gt(threshold).any()
    returns = weekly.pct_change(fill_method=None).iloc[1:]
    nonconstant = returns.std(ddof=1).gt(1e-12)
    stale_share = pd.Series(0.0, index=h.columns)
    if no_trade is not None:
        nt = no_trade.reindex(index=h.index, columns=h.columns, fill_value=False).astype(bool)
        observed = h.notna()
        days = observed.sum()
        stale_share = (nt & observed).sum().div(days.where(days > 0)).fillna(0.0)
    stale = stale_share.gt(cfg.stale_share_max)
    valid = complete & ~jump & nonconstant & ~stale
    audit = pd.DataFrame({'complete_weeks':complete,'jump_quarantine':jump,
                          'nonconstant_returns':nonconstant,'no_trade_share':stale_share,
                          'stale_quotes':stale,'eligible_now':valid})
    audit['market'] = meta.market
    audit['latest_price_date'] = sources.iloc[-1]
    return weekly.loc[:,valid], sources.loc[:,valid], audit, cutoff

def cash_hurdle(weekly, proxy_ids, cfg=Config()):
    """Median short and long return of the cash benchmarks available at this decision."""
    ids = [x for x in proxy_ids if x in weekly.columns]
    if not ids:
        return (0.0, 0.0), 0
    p = weekly[ids].to_numpy(dtype=float)
    short = np.median(p[-1]/p[-1-cfg.short_weeks]-1)
    long = np.median(p[-1]/p[0]-1)
    return (float(short), float(long)), len(ids)

# SECTION Price signals
def features_from_weekly(weekly, cfg=Config(), hurdle=(0.0, 0.0)):
    if len(weekly) != cfg.long_weeks+1: raise ValueError('Wrong lookback length')
    p = weekly.to_numpy(dtype=float)
    if not np.isfinite(p).all() or (p<=0).any():
        raise ValueError('Weekly prices must be complete, positive and finite')
    r = p[1:]/p[:-1]-1
    vol = r.std(axis=0,ddof=1)*np.sqrt(52)
    if (vol<=1e-12).any(): raise ValueError('Constant returns must be excluded')
    short = p[-1]/p[-1-cfg.short_weeks]-1
    long = p[-1]/p[0]-1
    risk = np.maximum(vol, cfg.annual_vol_floor)
    f = pd.DataFrame({'momentum_short':short,'momentum_long':long,'annual_vol':vol,
                      'excess_short':short-hurdle[0],'excess_long':long-hurdle[1]},index=weekly.columns)
    # Risk-adjusted momentum: return above the cash benchmark per unit of volatility.
    f['risk_adj_short'] = f.excess_short/risk
    f['risk_adj_long'] = f.excess_long/risk
    f['score'] = .5*(f.risk_adj_short.rank(method='average',pct=True)
                     + f.risk_adj_long.rank(method='average',pct=True))
    # Positive trend means beating cash on both horizons, not just rising.
    f['trend_positive'] = (f.excess_short>0)&(f.excess_long>0)
    return f,r

# SECTION Custom greedy selection
def greedy_diverse(ids, score, returns, k, penalty):
    """Pick k assets: highest score first, then penalise correlation with assets already picked.

    utility = score - penalty * (largest positive correlation with the selected set).
    One correlation vector per seat, so O(N W K) time and no N x N matrix.
    Ties are broken by asset ID so the input order never changes the result.
    """
    ids = np.asarray(ids); order = np.argsort(ids,kind='stable')
    ids,score,returns = ids[order],np.asarray(score)[order],np.asarray(returns)[:,order]
    z = returns-returns.mean(axis=0)
    norm = np.linalg.norm(z,axis=0)
    if (norm<=1e-14).any(): raise ValueError('Undefined correlation')
    z /= norm
    redundant = np.zeros(len(ids)); available=np.ones(len(ids),dtype=bool)
    selected=[]; trace=[]
    for seat in range(min(k,len(ids))):
        utility=score-penalty*redundant
        utility[~available]=-np.inf
        j=int(np.argmax(utility))
        trace.append({'seat':seat+1,'asset_id':ids[j],'score':float(score[j]),
            'max_positive_correlation':float(redundant[j]),'selection_utility':float(utility[j])})
        selected.append(ids[j]);available[j]=False
        corr=np.clip(z.T@z[:,j],-1,1)
        redundant=np.maximum(redundant,np.maximum(corr,0))
    return selected,pd.DataFrame(trace)

# SECTION Custom capped allocation
def capped_proportional(preferences,budget,cap):
    """Water filling: w_i = min(cap, lambda * a_i) with sum(w) = budget.

    Equivalent to minimising sum(w_i^2 / a_i) on the capped budget simplex.
    At most K passes, O(K^2) time, O(K) memory.
    """
    a=np.asarray(preferences,dtype=float)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all() or (a<=0).any():
        raise ValueError('Preferences must be a nonempty positive finite vector')
    if not np.isfinite([budget,cap]).all(): raise ValueError('Budget and cap must be finite')
    if budget<0 or cap<=0 or budget>len(a)*cap+1e-12:
        raise InfeasibleTarget('Budget exceeds capped capacity')
    w=np.zeros(len(a));active=np.ones(len(a),dtype=bool);remaining=float(budget)
    for _ in range(len(a)):
        idx=np.flatnonzero(active)
        if not len(idx):break
        scaled=a[idx]/a[idx].max()
        proposal=remaining*scaled/scaled.sum()
        saturated=proposal>cap+1e-14
        if not saturated.any():w[idx]=proposal;break
        fixed=idx[saturated];w[fixed]=cap;active[fixed]=False
        remaining=budget-float(w.sum())
    if abs(w.sum()-budget)>1e-10 or (w>cap+1e-10).any() or (w<-1e-12).any():
        raise ArithmeticError('Allocation failed numerical checks')
    return w

def market_target(weekly,cfg=Config(),hurdle=(0.0,0.0)):
    cfg.validate()
    n=weekly.shape[1];k=min(n,cfg.assets_per_market)
    if k*cfg.asset_cap<cfg.market_floor-1e-12:
        raise InfeasibleTarget(f'Only {n} eligible assets: cannot satisfy market minimum')
    f,r=features_from_weekly(weekly,cfg,hurdle)
    breadth=float(f.trend_positive.mean())  # over ALL eligible assets, before selection
    desired=cfg.market_floor+(cfg.market_ceiling-cfg.market_floor)*breadth
    budget=min(desired,k*cfg.asset_cap)
    chosen,trace=greedy_diverse(f.index,f.score.to_numpy(),r,k,cfg.correlation_penalty)
    a=1/np.maximum(f.loc[chosen,'annual_vol'].to_numpy(),cfg.annual_vol_floor)
    weights=pd.Series(capped_proportional(a,budget,cfg.asset_cap),index=chosen)
    stats={'eligible_assets':n,'selected_assets':k,'breadth':breadth,
           'hurdle_short':hurdle[0],'hurdle_long':hurdle[1],
           'desired_budget':desired,'actual_budget':budget,
           'capacity_clipped':bool(budget<desired-1e-12)}
    return weights,f,trace,stats

# SECTION Combined target and outputs
def make_target(prices,meta,decision_time,cfg=Config(),no_trade=None):
    weekly,sources,eligibility,cutoff=weekly_information(prices,meta,decision_time,cfg,no_trade)
    proxies = meta.index[meta['cash_proxy'].astype(bool)] if 'cash_proxy' in meta else []
    allocations=[];features=[];traces=[];stats={}
    for market in ['TR','US']:
        cols=weekly.columns.intersection(meta.index[meta.market.eq(market)])
        hurdle,n_proxy=cash_hurdle(weekly[cols],[x for x in proxies if x in cols],cfg)
        w,f,trace,stat=market_target(weekly[cols],cfg,hurdle)
        stat['cash_benchmarks']=n_proxy
        f['market']=market;trace['market']=market
        allocations.append(w);features.append(f);traces.append(trace);stats[market]=stat
    weights=pd.concat(allocations)
    weights.loc['CASH:TRY']=max(0.,1.-weights.sum());weights.loc['CASH:USD']=0.
    f=pd.concat(features)
    target=weights.rename('weight').to_frame();target.index.name='asset_id'
    target=target.join(meta[['market','currency','name','fund_type']])
    target=target.join(f[['momentum_short','momentum_long','annual_vol','score','trend_positive']])
    target['latest_price_date']=sources.iloc[-1].reindex(target.index)
    for currency in ['TRY','USD']:
        target.loc['CASH:'+currency,['market','currency','name','fund_type']]=['CASH',currency,'Uninvested cash','cash']
    if not np.isclose(target.weight.sum(),1) or target.weight.lt(-1e-12).any():
        raise ArithmeticError('Weights must be nonnegative and sum to one')
    if target.loc[target.market.isin(['TR','US']),'weight'].gt(cfg.asset_cap+1e-10).any():
        raise ArithmeticError('Asset cap violated')
    for market in ['TR','US']:
        total=target.loc[target.market.eq(market),'weight'].sum()
        if not cfg.market_floor-1e-10<=total<=cfg.market_ceiling+1e-10:
            raise ArithmeticError('Market limits violated')
    return {'target':target,'features':f,'eligibility':eligibility,
            'trace':pd.concat(traces,ignore_index=True),'market_stats':stats,
            'decision_time':pd.Timestamp(decision_time).isoformat(),'price_cutoff':str(cutoff.date()),
            'config':asdict(cfg)}

def save_target(result,output_dir):
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    for key in ['target','features','eligibility','trace']: result[key].to_csv(out/(key+'.csv'))
    summary={k:v for k,v in result.items() if not isinstance(v,pd.DataFrame)}
    (out/'decision.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')

# SECTION Computational experiments
def synthetic_weekly(n,weeks=12,seed=588):
    """Random positive prices, only to vary the input size for timing."""
    rng=np.random.default_rng(seed)
    r=rng.normal(.001,.015,(weeks,1))+rng.normal(.001,.02,(weeks,n))
    p=100*np.vstack([np.ones(n),np.cumprod(1+r,axis=0)])
    return pd.DataFrame(p,columns=[f'S:{j:06d}' for j in range(n)])

def benchmark_case(n,weeks=12,k=6,repeats=7):
    from threadpoolctl import threadpool_limits
    cfg=replace(Config(),long_weeks=weeks,assets_per_market=k)
    weekly=synthetic_weekly(n,weeks)
    with threadpool_limits(limits=1):
        market_target(weekly,cfg)
        times=[]
        for _ in range(repeats):
            t=time.perf_counter_ns();market_target(weekly,cfg)
            times.append((time.perf_counter_ns()-t)/1e6)
        tracemalloc.start();market_target(weekly,cfg)
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    return {'N':n,'W':weeks,'K':k,'repeats':repeats,'median_ms':float(np.median(times)),
            'min_ms':min(times),'p90_ms':float(np.percentile(times,90)),
            'peak_traced_MiB':peak/2**20,'runs_ms':json.dumps(times)}
