# Regime test data: 2024 (decisions Jan 2024 to Dec 2024)

Copy of the Phase 1 pipeline with a new window: 2023-10-01 to 2024-12-31
(October to December 2023 are the warm-up for the 12-week lookback).
The algorithm settings stay frozen; only the data changes.

## 1. TEFAS exports (manual, 15 months x 2 fund types = 30 files)

On tefas.gov.tr, historical data page ("Tarihsel Veriler"), for every row below:

1. Fund type **Borsa Yatırım Fonları**, date range as in the table, **Tümünü seç**, export CSV.
2. Same dates, fund type **Menkul Kıymet Yatırım Fonları**, **Tümünü seç**, export CSV.
3. Do NOT export Emeklilik (BES) funds.
4. Save into `Data/Raw/tr/` and add the month and type to the end of the name, for example
   `Fon_Verileri_CSV_Tum_Veri_2026-12-10_2024-03_borsa.csv`. The notebook only needs
   `borsa` or `menkul` in the name; the month is for you.

| # | Month | From | To | Borsa file | Menkul file | B | M |
|---|---|---|---|---|---|---|---|
| 1 | Ekim 2023 | 01.10.2023 | 31.10.2023 | `..._2023-10_borsa.csv` | `..._2023-10_menkul.csv` | ☐ | ☐ |
| 2 | Kasım 2023 | 01.11.2023 | 30.11.2023 | `..._2023-11_borsa.csv` | `..._2023-11_menkul.csv` | ☐ | ☐ |
| 3 | Aralık 2023 | 01.12.2023 | 31.12.2023 | `..._2023-12_borsa.csv` | `..._2023-12_menkul.csv` | ☐ | ☐ |
| 4 | Ocak 2024 | 01.01.2024 | 31.01.2024 | `..._2024-01_borsa.csv` | `..._2024-01_menkul.csv` | ☐ | ☐ |
| 5 | Şubat 2024 | 01.02.2024 | 29.02.2024 | `..._2024-02_borsa.csv` | `..._2024-02_menkul.csv` | ☐ | ☐ |
| 6 | Mart 2024 | 01.03.2024 | 31.03.2024 | `..._2024-03_borsa.csv` | `..._2024-03_menkul.csv` | ☐ | ☐ |
| 7 | Nisan 2024 | 01.04.2024 | 30.04.2024 | `..._2024-04_borsa.csv` | `..._2024-04_menkul.csv` | ☐ | ☐ |
| 8 | Mayıs 2024 | 01.05.2024 | 31.05.2024 | `..._2024-05_borsa.csv` | `..._2024-05_menkul.csv` | ☐ | ☐ |
| 9 | Haziran 2024 | 01.06.2024 | 30.06.2024 | `..._2024-06_borsa.csv` | `..._2024-06_menkul.csv` | ☐ | ☐ |
| 10 | Temmuz 2024 | 01.07.2024 | 31.07.2024 | `..._2024-07_borsa.csv` | `..._2024-07_menkul.csv` | ☐ | ☐ |
| 11 | Ağustos 2024 | 01.08.2024 | 31.08.2024 | `..._2024-08_borsa.csv` | `..._2024-08_menkul.csv` | ☐ | ☐ |
| 12 | Eylül 2024 | 01.09.2024 | 30.09.2024 | `..._2024-09_borsa.csv` | `..._2024-09_menkul.csv` | ☐ | ☐ |
| 13 | Ekim 2024 | 01.10.2024 | 31.10.2024 | `..._2024-10_borsa.csv` | `..._2024-10_menkul.csv` | ☐ | ☐ |
| 14 | Kasım 2024 | 01.11.2024 | 30.11.2024 | `..._2024-11_borsa.csv` | `..._2024-11_menkul.csv` | ☐ | ☐ |
| 15 | Aralık 2024 | 01.12.2024 | 31.12.2024 | `..._2024-12_borsa.csv` | `..._2024-12_menkul.csv` | ☐ | ☐ |

### Check each file right after saving

- The first lines say `Dışa Aktarım Tarihi` and `Toplam Kayıt Sayısı`; the record count should not be suspiciously small.
- The `Tarih` column starts at the first and ends at the last business day of that month.
- The number of funds is similar from month to month. A month with far fewer funds usually means a filter was left on: export it again.
- Step 1 of the notebook prints a table per file (first/last date, trading days, funds, `looks_incomplete`); check it before going further.

## 2. US ETFs

From this folder: `python abd_etf_download.py` (dates come from `.env`).
Output: `Data/Raw/us/us_etf_daily_2023-10-01_2024-12-31.csv`. If Yahoo rate-limits, run it again; it continues.

## 3. Prepare

Run `phase1_preparation.ipynb` from this folder (downloads USD/TRY, writes `Data/Processed/`).

## 4. Run the frozen algorithms

From `../Validation_OOS`:

```
python run_validation_oos.py --project-root ../Phase1_2024 --out results_2024
```

## Known limitations

- The ETF list is today's Nasdaq list, so ETFs that closed after 2023 are missing (survivorship bias).
- The 100 million TRY fund size floor is nominal, so it is stricter in 2024 than in 2026; report how many funds pass each week.
