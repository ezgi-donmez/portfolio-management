# DS588 Phase 3: Historical Validation Against Benchmarks

Ezgi Dönmez

I test my Phase 2 algorithm week by week on past data (13 weekly decisions, 29 June to 21 September 2026), with execution delays, trading and currency costs and a portfolio valued in TRY, and compare it with two equal-weight benchmarks and two extra reference portfolios (50% Türkiye / 50% US equal weight, and money market funds only).

## Files

| File | What it is |
|---|---|
| `01_Phase3_Historical_Validation.ipynb` | The full validation with explanations: simulation, benchmarks, walk-forward choice, results, sensitivity, checks, discussion |
| `02_Phase3_Validation_Report.docx` | Short report: method, results, sensitivity and critical discussion |
| `phase2_algorithm.py` | My Phase 2 algorithm, copied unchanged from `Phase2_EzgiDonmez` |
| `phase3_backtest.py` | Simulator (units, TRY and USD cash, costs, USD/TRY), benchmarks and references, walk-forward choice, metrics |
| `run_phase3.py` | Runs every comparison, sensitivity run and check from the command line |
| `results/` | Output of `run_phase3.py` on my laptop (tables, trades, figures, checks, input file hashes) |

## How to run

```
DS588_project/
├── Phase1_EzgiDonmez/   (Data/Raw, Data/Processed/instruments.csv, Data/Processed/fx_usdtry.csv)
├── Phase2_EzgiDonmez/
└── Phase3_EzgiDonmez/
```

From `Phase3_EzgiDonmez`:

```
python -m pip install -r requirements.txt
python run_phase3.py --project-root ../Phase1_EzgiDonmez
```

Nothing is downloaded; it takes about half a minute. The notebook runs the same steps and finds `../Phase1_EzgiDonmez/Data` by itself.

## Main assumptions

- Decision Monday 09:00 Istanbul with prices up to Friday; US ETFs and BYFs trade at Monday's close, TEFAS funds at the next unit price.
- Initial capital 1,000,000 TRY; costs 0.10% (US ETF, BYF), 0% (TEFAS fund), 0.20% per USD/TRY conversion; TRY cash earns nothing (a variant earns the money market return); a second variant prices TEFAS funds one day later.
- All of these are in `SimConfig` in `phase3_backtest.py` and will be replaced by the instructor's common rules when they are announced.

## AI use

I used ChatGPT and Claude as support tools for drafting and reviewing code and text. The design decisions and the final content are mine; I ran all the code myself and checked the results.
