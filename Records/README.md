# Records: announcements, holdings and performance

The Phase 5 real-time competition did not take place. These files rebuild, from results the frozen
algorithms already produced, the records the brief asks the competition to keep. Nothing is re-simulated.
Rebuild with `python make_records.py` from this folder.

| File | Contents |
|---|---|
| `weekly_announcements.md` | The nine weekly announcements of the archived improved algorithm (v2.0-competition) for the unseen period 28 Sep to 27 Nov 2026, in the brief's format: data cutoff, effective window, version, every holding with its market and target weight, Turkish and US totals, cash by currency, and the signals and changes behind the week. Each ends with the realised return, recorded after the week. |
| `weekly_announcements.csv` | The same announcements in long format (one row per holding, plus TOTAL_TR, TOTAL_US, CASH_TRY, CASH_USD rows). |
| `holdings_record.csv` | Units held after each decision's trades, for the improved and the price-only algorithm, in both unseen periods (cumulative signed units from `Validation_OOS/results_*/trades.csv`). |
| `performance_record.csv` | Weekly Friday value (TRY, from 1,000,000), weekly and cumulative net return, drawdown from the previous peak, traded value and costs of the week, for the two algorithms and three benchmarks in all three periods (development 2026, unseen Oct to Nov 2026, unseen 2024). Traded value and costs are left empty for the development period; its turnover and total costs are in `performance_summary.csv`. |
| `performance_summary.csv` | One row per period and portfolio: net return, annualised volatility, largest daily fall, worst week, average weekly turnover, costs as a share of capital, average market weights and the return split into Turkish assets, US assets in USD, USD/TRY and costs (copied from the `summary.csv` files). |

Weights in the announcements are targets. Actual holdings differ because of execution prices, the 2-point
no-trade band and price drift; actual weekly market weights are in
`Validation_OOS/results_market_split/weekly_state.csv`.
