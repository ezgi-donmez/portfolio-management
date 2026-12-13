"""Sensitivity only (uses hindsight): money market benchmark without the 6 money market funds
whose price fell more than 25% in one day during the test window (see results_oos/tr_jump_events.csv)."""
import sys; from pathlib import Path
P4 = Path(__file__).resolve().parent.parent/'Phase4_EzgiDonmez'
sys.path.insert(0, str(P4)); sys.path.insert(0, str(P4/'archive/v1.1_price_only'))
import phase3_backtest as p3, pandas as pd
md = p3.load_market_data('../Phase1_OOS'); dec = p3.decision_mondays(md.prices)
ev = pd.read_csv('results_oos/tr_jump_events.csv'); bad = set(ev.loc[ev.mmf, 'asset_id'])
def mm_clean(d):
    w = p3.money_market_target(md, d).drop(list(bad), errors='ignore'); a = w.drop(['CASH:TRY', 'CASH:USD'])
    w[a.index] = 1/len(a); return w
r = p3.Backtest(md, p3.SimConfig()).run(dec, mm_clean, 'money_market_excl_jumps')
wk = r.weekly()['return']; s = p3.summarize(r, p3.SimConfig().initial_capital_try)
pd.DataFrame([s]).to_csv('results_oos/sensitivity_money_market.csv', index=False)
wk.to_frame('money_market_excl_jumps').to_csv('results_oos/sensitivity_money_market_weekly.csv')
print('excluded', sorted(bad)); print('cum', round(s['cumulative_return'], 5)); print(wk.round(4).to_string())
