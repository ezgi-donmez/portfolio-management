# Change log

Dates are Europe/Istanbul. Every version stays in `archive/`; earlier results are never overwritten.

## Closing note (13 December 2026)

No real-time competition (Phase 5) took place and no common competition rules were announced, so
v2.0-competition was never changed after 28 November 2026 and no later version exists. After the freeze,
both archived versions were run unchanged with `Validation_OOS/run_validation_oos.py`, which changes only
the data folder, on two periods not used in design: 28 Sep to 27 Nov 2026 (TEFAS data downloaded on
30 Nov 2026) and the calendar year 2024 (requested by the instructor). The retrospective weekly
announcements and the holdings and performance record are in `Records/` of the submission folder.

## v2.0-competition (28 November 2026) — `archive/v2_competition/`

Compared with v1.1 (`archive/v1.1_price_only/`, frozen the same day before any change):

| Change | Where | Why | Effect on 13 historical weeks |
|---|---|---|---|
| Selection score blends in an information rank (weight 0.25): TR 4-week net new money, US relative dollar volume | `phase4_algorithm.py` | Phase 4 requires non-price information; both signals had positive rank IC among the assets the algorithm chooses from (`diagnostics/`) | with the floor below: +1.05 points; alone: about 0 |
| Liquidity floor: US $100k a day median dollar volume, TR fund value 100 million TRY | `phase4_algorithm.py` | realistic execution; avoids tiny and thinly traded assets | part of the +1.05 above |
| Idle TRY cash goes to the 3 best TRY money market funds (cash sleeve) | `phase4_policy.py` | Phase 3 showed 43% idle cash cost about 4 points | +4.58 points |
| No-trade band of 2 percentage points | `phase4_policy.py` | 79% weekly turnover in Phase 3 | +0.62 points |
| Market limits: at least 20% per market (unchanged), at most 80% in total (was 50%) | `config_v2.json` | the brief asks for minimum market allocations, not equal weights; needed for the cash sleeve | allows the sleeve |

Chosen by the walk-forward rule declared in `config_v2.json` among 12 candidates (4 selections x 3 sleeve
policies). Rejected candidates and why are in the Phase 4 README, step 4.

Open: the instructor's common competition limits and reporting currency are not announced yet; if they
differ, only `config_v2.json` values and `PolicyConfig` need to change, recorded here as a new version.

## v1.1 (4-5 November 2026) — Phase 2 and 3 submissions

Price-only algorithm (`phase2-price-only-v1.1`) and its Phase 3 validation.
