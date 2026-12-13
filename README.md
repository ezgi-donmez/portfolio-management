# DS588 Algorithmic Portfolio Management: Final Submission

**Ezgi Dönmez**, MSc Data Science, Ozyegin University. DS 588 Algorithms for Data Science, December 2026.

A Python tool that allocates one TRY budget each week across Turkish investment funds (TEFAS), US-listed
ETFs and cash. The price-only **algorithm** (v1.1, Phases 2-3) and the **improved algorithm**
(v2.0-competition, Phase 4) are both archived and evaluated on two periods never used in design.
The full write-up is `Final_Report/DS588_Final_Report_EzgiDonmez.pdf`.

> **No real-time competition took place (Phase 5).** In its place, both frozen versions were run unchanged
> on 28 Sep to 27 Nov 2026 (data downloaded after the freeze) and on the calendar year 2024. The weekly
> announcements in `Records/` are a retrospective record of the archived version on the 2026 period,
> not live submissions.

## Final submission checklist

| Brief requirement | Where |
|---|---|
| Python source code | `Phase1_*/abd_etf_download.py`, `phase1_preparation.ipynb`; `Phase2_EzgiDonmez/phase2_algorithm.py`; `Phase3_EzgiDonmez/phase3_backtest.py`, `run_phase3.py`; `Phase4_EzgiDonmez/*.py`; `Validation_OOS/*.py`; `Regime_Test/find_window.py`; `Records/make_records.py` |
| Dependency list | `requirements.txt` (this folder); each phase folder also keeps its own |
| Configuration files | `Phase2_EzgiDonmez/config.json`, `Phase4_EzgiDonmez/config_v2.json`, `Phase1_*/.env` (download dates only, no keys) |
| Instructions for reproducing the analysis | This README (below) and each folder's `README.md` |
| Data documentation | `Phase1_EzgiDonmez/DATA_DICTIONARY.md`, `Phase1_EzgiDonmez/README.md`, `Phase I Report.pdf`, `Phase1_*/Data/Processed/instruments.csv` (every instrument with its eligibility decision and reason) and `data_quality_report.csv` |
| Shareable data and retrieval instructions | TEFAS data in `Phase1_*/Data/Raw/tr/` and `Data/Processed/`; Yahoo Finance data rebuilt with `abd_etf_download.py` and `phase1_preparation.ipynb` (see *Data retrieval*); retrieval steps also in `Phase1_EzgiDonmez/README.md`, `Phase1_OOS/README.md`, `Phase1_2024/README.md` |
| Pseudocode | `Phase2_EzgiDonmez/02_Phase2_Pseudocode.docx`; report Algorithms 1-2 (Section 3.3), 3 (Section 4.1) and 4 (Section 5.3), each with complexity |
| Computational analysis | `Phase2_EzgiDonmez/04_Phase2_Computational_Analysis.docx`, `Phase2_EzgiDonmez/evidence/`, report Sections 3.3 and 3.5 |
| Historical validation results and benchmark comparisons | `Phase3_EzgiDonmez/results/`, `02_Phase3_Validation_Report.docx`, `Phase4_EzgiDonmez/results/`, report Sections 4-5 |
| Archived algorithm versions | `Phase4_EzgiDonmez/archive/v1.1_price_only/`, `Phase4_EzgiDonmez/archive/v2_competition/` (code, config, eligible universe per decision, SHA-256 manifest) |
| Weekly portfolio announcements | `Records/weekly_announcements.md` (readable) and `.csv` (retrospective, see note above) |
| Change log | `Phase4_EzgiDonmez/CHANGELOG.md` |
| Simulated holdings and performance record | `Records/holdings_record.csv`, `Records/performance_record.csv`, `Records/performance_summary.csv`; full trade lists in `Validation_OOS/results_oos/trades.csv` and `results_2024/trades.csv` |
| Final report | `Final_Report/DS588_Final_Report_EzgiDonmez.pdf` |
| Presentation materials | `Presentation/DS588_Final_Presentation_EzgiDonmez.html` (single file, opens offline in any browser; press P to present, Q for the question list) |

## Folder structure

```
Phase1_EzgiDonmez/   data pipeline and development dataset documentation (Apr to Oct 2026)
Phase1_OOS/          same pipeline, dates changed: unseen 2026 data (Jul to Nov 2026)
Phase1_2024/         same pipeline, dates changed: 2024 data (Oct 2023 to Dec 2024)
Phase2_EzgiDonmez/   price-only algorithm, pseudocode, portfolio rules, computational analysis
Phase3_EzgiDonmez/   simulator, benchmarks, rolling validation, sensitivity
Phase4_EzgiDonmez/   signals, diagnostics, improved algorithm, change log, archived versions
Validation_OOS/      frozen versions on unseen data (Oct-Nov 2026 and 2024), market split, quarters
Regime_Test/         fixed market-return rule used to look for a period in which both markets rose
Records/             weekly announcements, holdings and performance record (built from the results)
Final_Report/        final report (PDF)
Presentation/        final presentation (one self-contained HTML file)
```

## Setup

Python 3.12 or 3.13. From this folder:

```
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

## Data retrieval

**What this public repository contains.** The Turkish fund data is included: each `Phase1_*` folder holds its TEFAS
monthly exports in `Data/Raw/tr/`, and `Data/Processed/` holds `instruments.csv` (every instrument with its eligibility
decision and reason), `data_quality_report.csv` and `universe.csv`. Every column is defined in
`Phase1_EzgiDonmez/DATA_DICTIONARY.md`.

**What is not included.** Data from Yahoo Finance (US ETF prices and USD/TRY) is not redistributed here, so
`Data/Raw/us/`, `Data/Raw/fx/` and the processed files built from them (`prices_long.csv`, `universe_prices_wide.csv`,
`fx_usdtry.csv`) are missing. The complete dataset was submitted with the course project. To rebuild the missing
files, for each `Phase1_*` folder:

1. **US ETFs:** `python abd_etf_download.py` (dates in the folder's `.env`; no API key needed). It writes
   `Data/Raw/us/`.
2. **USD/TRY and processed files:** run `phase1_preparation.ipynb`. It downloads USD/TRY into `Data/Raw/fx/`, writes
   `Data/Processed/`, and stops if any of its nine checks fails.

Yahoo Finance may revise adjusted prices after the original download, so rebuilt files can differ slightly from the
originals and the results can differ in the last digits.

**Turkish funds from scratch (optional):** export each month by hand from tefas.gov.tr, once for *Borsa Yatırım
Fonları* and once for *Menkul Kıymet Yatırım Fonları*, and save the CSV files in `Data/Raw/tr/` (the folder README
lists the files).

## Reproducing the analysis

Run each command from its own folder, in this order:

```
# Phase 2: correctness checks and runtime scaling
python verify_and_measure.py --project-root ../Phase1_EzgiDonmez
# Phase 3: simulator, benchmarks, rolling validation, sensitivity
python run_phase3.py --project-root ../Phase1_EzgiDonmez
# Phase 4: signal screen, extension, policy steps, declared candidates
python phase4_diagnostics.py
python run_phase4.py
python run_phase4_step3.py
python run_phase4_step4.py
# Unseen data, frozen versions (from Validation_OOS)
python run_validation_oos.py --project-root ../Phase1_OOS  --out results_oos
python run_validation_oos.py --project-root ../Phase1_2024 --out results_2024
python regime_split.py --project-root ../Phase1_2024 --results results_2024
python weekly_state.py
python benchmark_market_split.py
# Records (from Records)
python make_records.py
```

`run_validation_oos.py --project-root ../Phase1_EzgiDonmez` reproduces the Phase 4 results exactly
(reproduction check). The runners stop if a check fails: no future data in any decision, all targets
within the rules, cash never negative, and the daily accounting identity.

*(Run on the full submitted dataset, before the Yahoo Finance files were removed from this public copy.)* **Reproduction test (13 December 2026).** A copy of this folder exactly as submitted, with a new virtual
environment built from `requirements.txt`, was run from the start. The three Phase 1 notebooks rebuilt all 18
processed data files from `Data/Raw/` identically (nine checks passed in each), and every command above ran
without error. Of the 77 result CSV files, 73 matched exactly; the others differ only by machine timing (runtime
measurements), by 1.4e-9 TRY (2024 daily values) and by floating-point dust (weights below 1e-17 in two 2024
target and trade lists). `run_validation_oos.py --project-root ../Phase1_EzgiDonmez` matched all 16 Phase 4
portfolios exactly.

## Left out of this folder

- Working files: earlier phase zips, editor settings, virtual environment, Python caches and the 30 November interim
  presentation (the final presentation adds the 2024 test and the Phase 6 conclusions).

## Use of generative AI

Claude was used as a support tool for drafting and reviewing code and text. The design decisions
and final content are the author's; all code was run by the author and the results were checked against the
output files.
