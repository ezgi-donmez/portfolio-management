# DS588 Phase 1: Data Dictionary

All processed files are written by `phase1_preparation.ipynb` to `Data/Processed/`.

## Dataset summary

| Item | Value |
|---|---|
| Observation period | 2026-04-01 to 2026-10-01 (both included) |
| Frequency | Daily, each market on its own trading days (no gap filling) |
| Trading days | TR 125, US 127, union 132, common 120 |
| Assets seen | 7,831 (2,085 TEFAS funds + 5,746 US ETFs) |
| Eligible universe | 4,908 (707 TEFAS funds + 4,201 US ETFs) |
| Identifier | `asset_id` = `<market>:<symbol>`, e.g. `TR:TI1`, `US:SPY` |
| Currencies | TEFAS funds in TRY, US ETFs in USD; USD/TRY in `fx_usdtry.csv` |
| Sources | TEFAS (manual monthly exports), Yahoo Finance via `yfinance` (US ETFs, USD/TRY), Nasdaq Trader symbol lists (US ETF universe) |

Missing values are left empty. A missing price on a date means the asset (or its market) did not trade or did not publish a price that day.

## `prices_long.csv`

One row per (date, asset), eligible assets only.

| Column | Type | Description |
|---|---|---|
| `date` | date (YYYY-MM-DD) | Trading day |
| `asset_id` | text | `<market>:<symbol>`, unique asset identifier |
| `market` | text | `TR` or `US` |
| `symbol` | text | TEFAS fund code or US ticker (Yahoo format, `.` replaced by `-`) |
| `currency` | text | `TRY` or `USD` |
| `price` | number | Price used in the project, in `currency` (see `price_type`) |
| `price_type` | text | `tefas_unit_price` (mutual fund NAV per unit), `bist_bulletin_close` (BYF Borsa Istanbul bulletin price), `yahoo_adj_close_total_return` (US adjusted close: dividends and splits included, so do not add dividends again) |

## `universe_prices_wide.csv`

Same prices as a table: one row per `date` (all 132 dates of either market), one column per `asset_id`. Empty cell = no price that day (usually a holiday in that market). Local currency.

## `universe.csv`

The eligible universe, one row per asset: `asset_id`, `market`, `symbol`, `name`, `category`, `currency` (same meaning as in `instruments.csv`).

## `instruments.csv`

One row per asset seen in the raw data (eligible or not), with metadata, quality flags and the reason for exclusion. Columns marked TR or US are empty for the other market.

| Column | Market | Type | Description |
|---|---|---|---|
| `asset_id` | both | text | `<market>:<symbol>` |
| `market` | both | text | `TR` or `US` |
| `symbol` | both | text | TEFAS fund code or US ticker |
| `name` | both | text | Fund name (TEFAS name on the last date seen; Nasdaq security name) |
| `fund_type` | both | text | `YAT` (TEFAS securities investment fund), `BYF` (Borsa Istanbul exchange-traded fund), `US_ETF` |
| `category` | both | text | TR: label from the fund name: `money_market`, `gold`, `participation`, `equity_foreign`, `equity_tr`, `bond`, `flexible`, `fund_of_funds`, `mixed`, `other`; BYFs get a `byf_` prefix. US: always `us_etf`. Description only, not used for selection |
| `currency` | both | text | `TRY` or `USD` |
| `eligible` | both | true/false | Passed every eligibility rule |
| `excluded_by` | both | text | First rule the asset failed; empty if eligible |
| `in_universe` | both | true/false | In the eligible universe (same as `eligible`) |
| `first_date` | both | date | First date with a valid price |
| `last_date` | both | date | Last date with a valid price |
| `n_obs` | both | integer | Number of dates with a valid price |
| `coverage` | both | 0 to 1 | `n_obs` / trading days of the asset's market (TR 125, US 127) |
| `max_abs_daily_return` | both | number | Largest absolute daily return, computed on the asset's own trading days (0.25 = 25%) |
| `trading_venue` | both | text | `TEFAS order, forward pricing`, `Borsa Istanbul exchange` or `NYSE/Nasdaq exchange` |
| `settlement_assumption` | both | text | US ETF T+1; BYF T+2; TEFAS fund: varies by fund (often T+0 to T+3), to verify on TEFAS/KAP |
| `fund_size_tl_at_start` | TR | number (TRY) | Total fund value on 2026-04-01; empty if the fund had no price that day. Description only |
| `is_private` | TR | true/false | Private fund (`ÖZEL FON`); `ÖZEL SEKTÖR` (private-sector bonds) is not counted |
| `is_hedge_fund` | TR | true/false | Hedge fund (`SERBEST`) |
| `had_invalid_price` | TR | true/false | Had at least one missing, zero or negative price in the raw export |
| `suspicious_jump` | both | true/false | `max_abs_daily_return` above 25% (TR) or 40% (US) |
| `n_dividends` | US | integer | Number of days with a dividend in the window (documentation only; already inside `adj_close`) |
| `traded_share_start` | US | 0 to 1 | Share of the first 20 trading days with volume above zero |
| `median_dollar_volume_start` | US | number (USD) | Median of close x volume over the first 20 trading days. Documentation only, not a filter |
| `is_leveraged_or_inverse` | US | true/false | Leveraged or inverse ETF, detected from the fund name |

### Eligibility rules (`excluded_by` values, applied in this order)

| Market | Rule | Reason |
|---|---|---|
| TR | `not a private fund (ÖZEL)` | Access: only for the investors named in the fund's rules |
| TR | `not a hedge fund (SERBEST)` | Access: only for qualified investors |
| TR, US | `coverage >= 98%` | Data: not enough prices to simulate over the window |
| TR | `no zero/invalid prices` | Data: a zero or missing price is not a real price |
| TR | `no daily jump > 25%` | Data: almost always a price error or reset |
| US | `not leveraged / inverse` | Project rule: no short selling or borrowing |
| US | `no daily jump > 40%` | Data: almost always a price error or split |
| US | `traded on all of the first 20 days` | Tradability: with zero volume the close is not an executable price |

## `fx_usdtry.csv`

| Column | Type | Description |
|---|---|---|
| `date` | date | Day of the rate (all weekdays in the window, 132 rows) |
| `usdtry` | number | Turkish lira per one US dollar, Yahoo Finance daily close (`USDTRY=X`) |
| `source` | text | Data source |
| `retrieved_at_utc` | timestamp | When the rate was downloaded |

Timing: the Yahoo daily close is taken later in the day than TEFAS prices are set, so the two are close but not simultaneous.

## `data_quality_report.csv`

Two tables stacked, told apart by the `section` column.

- `section = tr_file_coverage`: one row per TEFAS export file: `fund_type`, `source_file`, `first_date`, `last_date`, `trading_days`, `funds`, `rows`, `looks_incomplete` (true if the file has less than half the usual number of funds).
- `section = eligibility_funnel`: one row per rule: `market`, `step`, `reason`, `removed` (assets removed by this step), `remaining` (assets left after it).

## Raw inputs (`Data/Raw/`)

**`tr/Fon_Verileri_CSV_Tum_Veri_<export date>_<month>_<borsa|menkul>.csv`**: TEFAS exports, a few info lines followed by the table. Decimal comma, dates `DD.MM.YYYY`.

| TEFAS column | Renamed to | Meaning |
|---|---|---|
| `Tarih` | `date` | Date |
| `Fon Kodu` | `symbol` | Fund code |
| `Fon Adı` | `name` | Fund name |
| `Fiyat` | `nav` | Unit price (net asset value per unit), TRY |
| `Tedavüldeki Pay Sayısı` | `shares_outstanding` | Units outstanding |
| `Kişi Sayısı` | `investors` | Number of investors |
| `Fon Toplam Değer` | `fund_size_tl` | Total fund value, TRY |
| `Borsa Bülten Fiyatı` | `bulletin_price` | Borsa Istanbul bulletin price (BYFs), TRY |

**`us/us_etf_daily_2026-04-01_2026-10-01.csv`**: written by `abd_etf_download.py`. Columns: `date`, `ticker`, `nasdaq_symbol`, `fund_name`, `market`, `currency`, `source`, `retrieved_at_utc`, `open`, `high`, `low`, `close`, `adj_close`, `volume`, `dividends`, `stock_splits`, `capital_gains` (prices in USD; Yahoo's `close` is adjusted for splits only, `adj_close` for splits and dividends).

**`fx/usdtry_daily_2026-04-01_2026-10-01.csv`**: saved USD/TRY download (same columns as `fx_usdtry.csv`).
