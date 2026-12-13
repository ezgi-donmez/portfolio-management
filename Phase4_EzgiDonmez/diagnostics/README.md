# Phase 4, step 1: signal screen (28 November 2026)

Produced by `../phase4_diagnostics.py`. Same 13 weekly decisions as Phase 3 (29 Jun to 21 Sep 2026),
assets that pass the v1.1 data checks. IC = Spearman rank correlation between a signal known at the
Friday cutoff and the next week's return, computed per week and per market, then averaged.
With 13 weeks this is a screen, not a test, and it uses the same weeks as the Phase 4 comparison,
so the Phase 4 results are development evidence, not an untouched test.

## What the screen showed

| Market | Signal | Pool | Mean IC | t | Weeks IC > 0 |
|---|---|---|---|---|---|
| TR | net new money, 4 weeks (`flow_short`) | top 100 by v1.1 score, money market funds excluded | 0.133 | 4.2 | |
| TR | net new money, 4 weeks | top 100 by v1.1 score | 0.066 | 1.7 | 62% |
| TR | investor growth, 4 weeks | top 100, money market funds excluded | 0.103 | 2.5 | |
| TR | number of investors (log) | top 100 | -0.079 | -3.3 | 15% |
| US | relative dollar volume (last 4 weeks / 12 weeks) | top 100 by v1.1 score | 0.107 | 2.1 | 77% |
| US | median dollar volume (log) | top 100 | 0.037 | 0.8 | 69% |
| both | any signal | all eligible assets | below 0.09, t below 1.6 | | |

Full table: `ic_summary.csv`. Row-level data: `signal_panel.csv`.

- Among the assets the algorithm actually chooses from, money flowing into a Turkish fund and rising
  trading activity in a US ETF went with a better next week. Both have low rank correlation with the
  v1.1 score (0.18 and 0.19), so they add information the price score does not have.
- Liquidity level did not predict returns. Phase 3 US picks trading at least $1M a day did worse the
  next week (-0.95% on average) than picks under $100k (-0.23%) (`us_picks_by_liquidity.csv`).
  So a liquidity floor is justified by execution realism, not by expected return.
- Category flows (money market, equity, gold, ...) had no relation with the next week's USD/TRY change
  (|Spearman| at most 0.15 over 24 weeks, `category_flows_weekly.csv`); USD/TRY rose by a steady
  0.3% to 0.5% a week. I drop the category-flow idea.
- Example: TR:PTO kept a top price score until 17 August, but 4-week net flows had turned to -45% on
  the 3 August decision, three weeks before the price signal dropped it.

## Decision for step 2 (declared before running any Phase 4 backtest)

- TR: add the rank of 4-week net new money. US: add the rank of relative dollar volume.
- New score = 0.75 x v1.1 score + 0.25 x information rank. 0.5 is run only as a sensitivity check.
- Market budgets (breadth) stay price-based, so the extension changes which assets are chosen
  and nothing else.
- Liquidity floor (US median dollar volume at least $100k, TR fund value at least 100 million TRY)
  is a separate realism variant, reported on its own.
- Not used: investor count level (negative IC, would favour tiny funds), category flows.
