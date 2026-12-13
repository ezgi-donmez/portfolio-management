# Out-of-sample data (October and November 2026)

Copy of the Phase 1 pipeline with a new window: 2026-07-01 to 2026-11-27.
The original Phase1_EzgiDonmez folder is not changed.
With this window the backtest decides on 9 new Mondays: 28 Sep to 23 Nov 2026.
The algorithm settings stay frozen (v1.1 and v2.0 exactly as before).

1. TEFAS: export 4 new files into Data/Raw/tr/ (July to September are already copied):
   - 01.10.2026 to 31.10.2026, Borsa Yatırım Fonları   -> name contains "ekim_borsa"
   - 01.10.2026 to 31.10.2026, Menkul Kıymet Yatırım Fonları -> "ekim_menkul"
   - 01.11.2026 to 27.11.2026, Borsa Yatırım Fonları   -> "kasim_borsa"
   - 01.11.2026 to 27.11.2026, Menkul Kıymet Yatırım Fonları -> "kasim_menkul"
2. US ETFs: from this folder run  python abd_etf_download.py
   (.env sets the dates; output Data/Raw/us/us_etf_daily_2026-07-01_2026-11-27.csv; if Yahoo rate-limits, run it again)
3. Run phase1_preparation.ipynb from this folder (downloads USD/TRY, writes Data/Processed/).
