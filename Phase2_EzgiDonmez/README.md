# DS588 Phase 2: Price-Only Algorithm

Ezgi Dönmez

My Phase 2 algorithm turns past prices into weekly target weights for Turkish funds (TEFAS), US ETFs and TRY cash. It uses prices only: no volume, fund size, news or macro data.

## Files

| File | What it is |
|---|---|
| `01_Phase2_Working_Algorithm.ipynb` | The working algorithm with explanations, an example decision, a future-data test and a runtime experiment |
| `02_Phase2_Pseudocode.docx` | Pseudocode of the decision, the selection and the allocation, with worked examples |
| `03_Phase2_Portfolio_Rules.docx` | All portfolio rules and the reasons behind them, and the example portfolio |
| `04_Phase2_Computational_Analysis.docx` | Complexity, measured runtimes and verification results |
| `phase2_algorithm.py` | The same code as the notebook, as an importable module |
| `verify_and_measure.py` | Runs all correctness checks and the runtime experiment |
| `config.json` | The settings used |
| `evidence/`, `example/` | Output of `verify_and_measure.py` |

## How to run

Put this folder next to the Phase 1 folder:

```
DS588_project/
├── Phase1_EzgiDonmez/
│   └── Data/   (Raw/tr, Raw/us, Processed/instruments.csv)
└── Phase2_EzgiDonmez/
```

Then, from `Phase2_EzgiDonmez`:

```bash
python -m pip install -r requirements.txt
python verify_and_measure.py --project-root ../Phase1_EzgiDonmez
```

This writes `evidence/` (15 checks, runtimes, environment, input file hashes) and `example/` (the 28 September 2026 decision). The notebook can be run top to bottom in the same environment; it finds `../Phase1_EzgiDonmez/Data` by itself.

## The rules in short

- Decision every Monday 09:00 Istanbul, using prices up to the previous Friday.
- Eligible: price in all 13 weeks, no one-day jump above 25% (TR) or 40% (US), non-constant returns, and (US) at most half of the days with a flat price (open = high = low = close).
- Score: 4-week and 12-week return above cash, divided by volatility, ranked within each market.
- Market budget: 20% + 30% × share of assets beating cash, so between 20% and 50%.
- Selection: up to 6 assets per market, with a penalty for correlation with assets already chosen.
- Sizing: inverse volatility with a 15% cap per asset; the rest is TRY cash.

The 20% to 50% market limits and the 15% cap are my proposals and will be adjusted to the instructor's common competition limits.

## AI use

I used ChatGPT and Claude as support tools for drafting and reviewing code and text. The design decisions and the final content are mine; I ran all the code myself and checked the results.
