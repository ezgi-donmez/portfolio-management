# DS588 Phase 4: Extension with additional information

Ezgi Dönmez · 28 November 2026 · report: `02_Phase4_Report.docx` (exported from the report document)

## Files

| File | What it is |
|---|---|
| `archive/v1.1_price_only/` | Step 0: the price-only version frozen before any Phase 4 change (code, config, eligible universe per decision, SHA-256 manifest) |
| `phase4_signals.py` | Loads the non-price information (TEFAS shares, investors, fund value; US dollar volume) and builds features known at the Friday cutoff |
| `phase4_diagnostics.py`, `diagnostics/` | Step 1: signal screen (rank IC with the next week's return), results and the decision it led to |
| `phase4_algorithm.py` | Step 2: v2 = v1.1 with a blended selection score and an optional liquidity floor |
| `run_phase4.py`, `results/` | Step 2: first controlled comparison with v1.1 and the benchmarks, plus checks |
| `phase4_policy.py` | Step 3: money market sleeve for idle cash and no-trade band (policy changes, no new information) |
| `run_phase4_step3.py`, `results/step3_*` | Step 3: policy changes on top of v1.1 and v2, same 13 weeks, plus checks |
| `config_v2.json` | Step 4: v2 limits, cash sleeve policies, the four selection candidates and the selection rule, declared before the runs |
| `run_phase4_step4.py`, `results/step4_*` | Step 4: 4 selection candidates x 3 sleeve policies, walk-forward choice, checks |
| `archive/v2_competition/` | The chosen competition version, frozen (code, config, universe, manifest, `competition_target.py`) |
| `CHANGELOG.md` | What changed from v1.1 to v2 and why |
| `requirements.txt` | Package versions used for the results |

## How to run

```
DS588_project/
├── Phase1_EzgiDonmez/   (Data/Raw, Data/Processed)
├── Phase3_EzgiDonmez/   (results/targets_base.csv, used by the diagnostics)
└── Phase4_EzgiDonmez/
```

From `Phase4_EzgiDonmez`: `python phase4_diagnostics.py`, `python run_phase4.py`, `python run_phase4_step3.py`, then `python run_phase4_step4.py`
(both take `--project-root ../Phase1_EzgiDonmez`; about two minutes in total, nothing is downloaded).

## Information added and when it is known

| Signal | Source | Published | Used as |
|---|---|---|---|
| Net new money, 4 weeks = shares now / shares 4 weeks ago - 1 | TEFAS `Tedavüldeki Pay Sayısı` | with the day's price, evening of the pricing day | TR selection score |
| Relative dollar volume = mean close x volume of the last 4 weeks / of 12 weeks | Yahoo Finance | after the US close | US selection score |
| Fund value, median dollar volume | TEFAS `Fon Toplam Değer`, Yahoo | same as above | optional liquidity floor |

Only rows dated on or before the Friday cutoff are read. My files are one snapshot of each source
(TEFAS exported 9-10 October 2026), and I have not checked whether TEFAS revises these fields later;
Yahoo volume can be corrected slightly after a trading day. So the values used for past decisions may
differ slightly from what was published at the time (a stated limitation).

## First results (13 decisions, 29 Jun to 21 Sep 2026, after costs, TRY)

| Portfolio | Return | Volatility | Max drawdown | Turnover / week | Cash |
|---|---|---|---|---|---|
| v1.1 price only | +1.58% | 2.0% | -0.6% | 79% | 43% |
| v2 information (weight 0.25) | +2.18% | 2.6% | -1.4% | 81% | 43% |
| v2 information (weight 0.5) | +2.28% | 2.2% | -0.9% | 77% | 43% |
| Liquidity floor only | +2.55% | 1.7% | -0.6% | 77% | 42% |
| v2 information + floor | +2.38% | 2.2% | -1.0% | 76% | 42% |
| Equal weight, weekly | +6.30% | 6.0% | -1.6% | 2% | 0% |
| Equal weight, buy and hold | +6.44% | 5.8% | -1.5% | 0% | 0% |
| Money market funds only | +9.47% | 0.9% | 0.0% | 1% | 0% |

The v1.1 and benchmark rows reproduce the Phase 3 numbers exactly.

Bridge from v1.1 to v2 (weight 0.25), `results/bridge_vs_v1.1.csv`:
US selection +1.34 points, TR selection -0.75, everything else about 0. Total +0.60.

- Rising US trading activity helped: US ETFs that v2 added returned +1.0% in their holding week on
  average, the ones it dropped -0.4%.
- Turkish flows hurt at the six-fund level, although their rank IC was positive among the top 100:
  funds v2 added returned -0.4%, the ones it dropped +0.2%. The worst cases were funds with explosive
  inflows (TR:THF, +1,495% in 4 weeks, then -21% the next week), which fits the literature on flow-driven
  price pressure that later reverses.
- The gain is not stable across folds: most of it comes from the first four weeks; in the last fold
  v2 is behind v1.1.
- None of these changes touches the main gap with the benchmarks: cash stays at 42-43% and earns
  nothing (about 4 points of the gap, see the Phase 3 bridge).

Checks (`results/verification.csv`): info weight 0 reproduces v1.1 exactly; future prices and future
non-price data cannot change a decision; all 65 targets respect the portfolio rules; accounting identity holds.

Caveat: the signals were screened on the same 13 weeks they are evaluated on. These are development
results, not an untouched test.

## Step 3: cash policy and no-trade band

Two policy changes, declared before the first step 3 run, reported apart from the information extension:

- **Money market sleeve.** The TRY cash the algorithm leaves over is invested in the 3 eligible money
  market funds (fund value at least 100 million TRY) with the best 12-week return, never above the 15%
  asset cap. The algorithm's own target keeps the 20%-50% market limits; the sleeve sits on top as a
  cash substitute, so the Turkish total can exceed 50%. **This must be checked against the instructor's
  competition limits.**
- **No-trade band, 2 percentage points** (1 point as a sensitivity check). An asset whose target is within
  2 points of its current drifted weight is not traded.

| Portfolio | Return | Volatility | Max drawdown | Turnover / week | Costs |
|---|---|---|---|---|---|
| v1.1 | +1.58% | 2.0% | -0.6% | 79% | 0.85% |
| v1.1 + sleeve | +6.16% | 2.4% | -0.3% | 88% | 0.86% |
| v1.1 + band 2pt | +1.89% | 2.0% | -0.6% | 73% | 0.83% |
| v1.1 + sleeve + band 2pt | +6.78% | 2.1% | -0.3% | 79% | 0.83% |
| v1.1 + sleeve + band 1pt | +6.18% | 2.5% | -0.3% | 84% | 0.86% |
| v2 + sleeve + band 2pt | +6.64% | 2.7% | -0.5% | 77% | 0.82% |
| **v2 + floor + sleeve + band 2pt** | **+7.84%** | **2.0%** | **-0.3%** | **72%** | **0.68%** |
| Floor only + sleeve + band 2pt (added after the first run) | +7.28% | 2.4% | -0.5% | 76% | 0.80% |
| v2 US information only (post hoc) | +2.95% | 1.9% | -0.7% | 78% | 0.84% |
| v2 US information only + sleeve + band 2pt (post hoc) | +6.85% | 2.6% | -0.4% | 77% | 0.85% |
| Equal weight, weekly | +6.30% | 6.0% | -1.6% | 2% | 0.28% |
| Equal weight, buy and hold | +6.44% | 5.8% | -1.5% | 0% | 0.26% |
| Money market funds only | +9.47% | 0.9% | 0.0% | 1% | 0.00% |

From v1.1 to the best declared variant: sleeve +4.58 points, band +0.62, information with floor +1.05
(1.581 + 4.584 + 0.617 + 1.053 = 7.835, shown rounded).

- The sleeve closes the gap with both benchmarks; most of it is the money market return on cash that
  used to earn nothing. The return is now above both benchmarks with about a third of their
  volatility, but still below simply holding money market funds, which beat every risky
  portfolio in this period of high TRY rates.
- The band adds about 0.6 points; 1 point is too tight to matter. Turnover stays above 70% a week because
  most trading comes from changes in which assets are selected, not from small re-weightings.
- With sleeve and band in place, information alone is slightly negative (-0.14), the floor alone helps
  (+0.50), and both together help most (+1.05). With 13 weeks these differences are of the same size
  as the noise; the information extension is not clearly better than the price-only version.
- By block, the best variant beats v1.1 in all four blocks and both benchmarks in two of four
  (development and fold 3); it trails them in fold 1 (+2.6% vs +4.4%) and is level in fold 2.

Checks (`results/step3_verification.csv`): all 130 targets respect the rules; the policy simulator with
both changes off reproduces v1.1 exactly; cash never goes below zero; accounting identity holds.

Open points: the sleeve depends on the competition's market limits; TEFAS settlement is netted within
the week (a Monday US purchase can be funded by a money market sale that settles the next day);
selection churn could be reduced by keeping a held asset until it drops clearly out of the top six.

## Step 4: choosing the competition version

Declared in `config_v2.json` before the runs. New limits (v2): each market at least 20% and at most 80%
in total; the algorithm's risky budget stays 20%-50% per market; money left over goes to cash
substitutes (TRY money market funds count as Türkiye, US T-bill ETFs as the US). All candidates use
the 2-point no-trade band.

| Selection \ cash sleeve | TRY money market | Switch to USD T-bills by rule | 70% TRY / 30% USD |
|---|---|---|---|
| A: v1.1 | +6.78% | +6.78% | +6.14% |
| **B: information + liquidity floor** | **+7.84%** | +7.84% | +6.98% |
| C: 2-week short window | +7.67% | +7.67% | +6.87% |
| D: buffer (held asset kept while in top 9) | +6.04% | +6.04% | +5.48% |

| Portfolio | Return | Volatility | Max drawdown | Turnover / week | Costs | TR / US average |
|---|---|---|---|---|---|---|
| **Chosen: B, TRY sleeve** | **+7.84%** | **2.0%** | **-0.3%** | **72%** | **0.68%** | **67% / 31%** |
| Walk-forward (A for 4 weeks, then B) | +7.05% | 1.8% | -0.2% | 77% | 0.74% | 66% / 31% |
| v1.1 without sleeve or band | +1.58% | 2.0% | -0.6% | 79% | 0.85% | 25% / 33% |
| Equal weight, weekly | +6.30% | 6.0% | -1.6% | 2% | 0.28% | 15% / 85% |
| Equal weight, buy and hold | +6.44% | 5.8% | -1.5% | 0% | 0.26% | 15% / 85% |
| Money market funds only | +9.47% | 0.9% | 0.0% | 1% | 0.00% | 100% / 0% |

- **Choice.** The walk-forward rule picked B with the TRY sleeve at all three folds, and on all 13 weeks.
  The walk-forward portfolio, which only ever used past results, returned +7.05%, above v1.1 with the
  same sleeve and band (+6.78%) and above both benchmarks, with a third of their volatility.
- **Sleeve currency.** The switch rule never triggered: over every 4-week window TRY money market funds
  beat T-bill ETFs measured in TRY by 1.1 to 1.7 points, and USD/TRY never rose more than 0.9% in a week
  (`results/step4_sleeve_log.csv`). So the switch equals the TRY sleeve here; it is insurance that was
  never needed in this sample. The fixed 30% USD share cost 0.6 to 0.9 points.
- **2-week window** helped returns (+0.9 points over A) but raised turnover to 86%.
- **Buffer** cut turnover to 68% but lost 0.7 points, mostly in the last fold, by holding on to fading assets.

Checks (`results/step4_verification.csv`): all 156 targets respect the v2 limits; A with the TRY sleeve
matches step 3 exactly; the switch rule's inputs do not change when later exchange rates change; no
borrowing; accounting identity holds. `archive/v2_competition/competition_target.py` reproduces the
21 September target exactly.

## AI use

I used Claude as a support tool for drafting and reviewing code and text. The design decisions
and the final content are mine; I ran the code and checked the results.
