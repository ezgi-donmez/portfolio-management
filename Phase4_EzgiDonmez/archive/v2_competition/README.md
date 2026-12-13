# Archived competition version: v2.0

Frozen on 28 November 2026 with the rule declared in `config_v2.json` before the step 4 runs.
`../v1.1_price_only` stays the price-only reference.

| Part | Rule |
|---|---|
| Selection | v1.1 score blended with an information rank (weight 0.25): TR 4-week net new money, US relative dollar volume. Liquidity floor: US median dollar volume $100k a day, TR fund value 100 million TRY |
| Market budgets | as v1.1: 20% to 50% of the portfolio per market in risky assets, set by price breadth |
| Cash sleeve | what the budgets leave over goes to the 3 eligible TRY money market funds with the best 12-week return (fund value at least 100 million TRY), 15% cap per fund |
| No-trade band | 2 percentage points against current holdings (applied by `PolicyBacktest` when trading) |
| Limits | each market at least 20% and at most 80% in total; 15% per asset; no short selling or borrowing |
| Evaluation | `phase3_backtest.SimConfig` defaults, TRY valuation, Monday 09:00 decision with data up to Friday |

How it was chosen: the Phase 3 walk-forward rule picked this candidate at every fold, and on all 13 weeks
(`../../results/step4_choice.json`). The USD switch sleeve never triggered in these weeks and gave the
same result; by the declared tie rule the TRY sleeve was kept.

| File | What it is |
|---|---|
| `competition_target.py` | Prints the target for one Monday: `python competition_target.py --project-root ../../../Phase1_EzgiDonmez --monday 2026-09-21` |
| `phase4_*.py`, `phase2_algorithm.py`, `phase3_backtest.py` | The code of this version (v1.1 parts unchanged) |
| `config_v2.json` | The declared rules, candidates and selection rule |
| `eligible_universe_by_decision.csv` | Assets passing the data checks and the liquidity floor at each historical decision |
| `MANIFEST.json` | All configs, evaluation rules, SHA-256 of code and input files, package versions |

The files here are never edited. New market data may enter the same weekly procedure; rules and
configuration stay as recorded in `MANIFEST.json`. Check: `competition_target.py` reproduces the
step 4 target of 21 September 2026 exactly.
