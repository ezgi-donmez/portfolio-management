# Out-of-sample validation (28 Sep to 27 Nov 2026)

Frozen algorithms, new data only. Code, settings, costs and simulator imported unchanged from
Phase3/Phase4; data from ../Phase1_OOS (1 Jul to 27 Nov 2026). Earlier results folders not touched.

Reproduction check: the same runner on ../Phase1_EzgiDonmez gives the Phase 4 step 4 results exactly
(max difference in cumulative return 0.0 over 16 portfolios).

9 new decision Mondays: 28 Sep, 5/12/19/26 Oct, 2/9/16/23 Nov. Returns after costs, in TRY.

| Portfolio | 9 weeks (new) | 13 weeks (old) |
|---|---|---|
| v1.1 (Phases 2-3) | -0.38% | +1.58% |
| v1.1 + cash sleeve + band | +3.26% | +6.78% |
| v2.0-competition | +3.07% | +7.84% |
| Equal weight, weekly | -2.35% | +6.30% |
| Buy and hold | -1.99% | +6.44% |
| Money market only | -0.52% | +9.47% |
| Money market without 6 crashed funds (hindsight, sensitivity) | +4.70% | n/a |

Data events: 6 Turkish money market funds (AC4, BPZ, PAB, HYV, HPH, PPT) and one equity fund (KHA)
fell more than 25% in one day (tr_jump_events.csv). Neither version held any of them when they fell. v2.0 held TR:BPZ in its first week (5.6% target, bought 29 Sep) and sold it on 6 Oct, three days before its fall; v1.1 never held any of them (trades.csv).
The equal-weight money market benchmark lost about 5 points from them.

Files: run_validation_oos.py, sensitivity_money_market.py, results_oos/ (summary, weekly returns,
daily values, trades, targets, band and sleeve logs, jump events).

## Market split of the benchmarks (added 30 Nov 2026)

The brief asks to state the market allocations of the two required benchmarks.
`python benchmark_market_split.py` reruns the two benchmarks and the improved algorithm with the
same code, data and simulator (no re-tuning, no earlier file changed) and writes `results_market_split/`:
`weekly_market_split.csv` (Friday weights TR / US / cash), `summary_market_split.csv`,
`eligible_counts.csv` and `improved_target_split.csv` (target split: TR money market / other TR / US).

| Period | Portfolio | Türkiye | US | Cash |
| --- | --- | --- | --- | --- |
| Historical (13 weeks) | Equal weight, weekly | 14.7% | 85.3% | 0% |
| Historical (13 weeks) | Buy and hold | 14.7% | 85.3% | 0% |
| Historical (13 weeks) | Improved algorithm | 66.7% | 31.1% | 2.2% |
| Validation (9 weeks) | Equal weight, weekly | 14.7% | 85.3% | 0% |
| Validation (9 weeks) | Buy and hold | 14.6% | 85.4% | 0% |
| Validation (9 weeks) | Improved algorithm | 72.4% | 23.7% | 4.0% |

Averages of Friday weights. The benchmarks are about 15% Türkiye and 85% US because equal weights
follow the number of eligible assets (about 710 to 740 Turkish funds and 4,090 to 4,320 US ETFs).
In the improved algorithm the Türkiye share includes the money market sleeve (target averages:
historical 49.8% money market funds, 17.8% other Turkish funds, 32.4% US; validation 62.8%, 12.5%, 24.8%).

`python weekly_state.py` writes `results_market_split/weekly_state.csv`: for every Friday the portfolio
value in TRY (from 1,000,000), the weekly return, actual Türkiye / US weights and idle cash in TRY and
USD (actual holdings after execution delays and price moves, not targets), for the improved algorithm,
the algorithm and both benchmarks. Final values reproduce the published returns exactly.
