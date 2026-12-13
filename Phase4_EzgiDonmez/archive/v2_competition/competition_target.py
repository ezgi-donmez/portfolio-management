"""DS588 archived competition version v2.0: weekly target for one decision.

  python competition_target.py --project-root ../../../Phase1_EzgiDonmez --monday 2026-09-21

Rules (frozen, see MANIFEST.json and config_v2.json):
  selection  B_info_floor: v1.1 score blended with the information rank (weight 0.25),
             liquidity floor US $100k/day median dollar volume, TR fund value 100 million TRY
  sleeve     money left after the algorithm's 20%-50% market budgets goes to the 3 eligible
             TRY money market funds with the best 12-week return (fund value >= 100 million TRY)
  band       2 percentage points, applied against current holdings when trading (simulator)
Prints the target weights and market totals. The band needs current holdings, so it is applied
by PolicyBacktest during simulation, not here.
"""
import argparse, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd
import phase2_algorithm as p2
import phase3_backtest as p3
import phase4_signals as s4
import phase4_algorithm as a4
import phase4_policy as pol

FLOORS = dict(us_min_dollar_volume=100_000.0, tr_min_aum_try=100_000_000.0)
CFG, ICFG = p2.Config(), a4.InfoConfig(**FLOORS)
PCFG = pol.PolicyConfig(mmf_sleeve=True, band=0.02, sleeve_both_markets=True)
VERSION = 'v2.0-competition (B_info_floor | try sleeve | band 2pt)'

def target(md, info, monday, prev_selected=()):
    algo = a4.make_target_v2(md.prices, md.meta, p3.decision_time(monday), info, CFG, ICFG, md.no_trade, prev_selected)['target'].weight
    return pol.add_cash_sleeve(algo, md, monday, info, PCFG, 'try', CFG)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--project-root', required=True); ap.add_argument('--monday', required=True)
    a = ap.parse_args()
    md = p3.load_market_data(a.project_root); info = s4.InfoData(a.project_root, list(md.prices.columns))
    w = target(md, info, pd.Timestamp(a.monday))
    w = w[w > 0].sort_values(ascending=False)
    mk = md.meta.market.reindex(w.index).fillna('CASH')
    print(VERSION, '| decision', a.monday)
    print(pd.DataFrame({'weight': w.round(4), 'market': mk, 'name': md.meta.name.reindex(w.index)}).to_string())
    print('market totals:', {m: round(float(w[mk.eq(m)].sum()), 4) for m in ['TR', 'US', 'CASH']})
