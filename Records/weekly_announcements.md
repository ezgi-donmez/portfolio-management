# Weekly portfolio announcements, 28 September to 27 November 2026

Developer: Ezgi Dönmez. Algorithm version: **v2.0-competition** (`Phase4_EzgiDonmez/archive/v2_competition/`, `config_v2.json`), frozen on 28 November 2026.

> **Retrospective record.** The Phase 5 real-time competition did not take place, so these announcements were not submitted live. They are the targets the archived algorithm produced for the nine decisions of the unseen period, whose TEFAS data was downloaded on 30 November 2026, after the freeze (`Validation_OOS/run_validation_oos.py`). The announcement text was generated on 13 December 2026 by `Records/make_records.py`; weights, cutoffs and sleeve values are copied from `Validation_OOS/results_oos/`. Weights are target weights; actual holdings differ because of execution prices, the no-trade band and price drift (see `holdings_record.csv`).

Execution rule: US ETFs and BYFs at Monday's close, TEFAS mutual funds at the next unit price; costs 0.10% (US ETFs, BYFs), 0% (TEFAS mutual funds), 0.20% per USD/TRY conversion.


## Announcement 1: decision Monday 2026-09-28

- Latest available data: Friday 2026-09-25 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-09-28 to 2026-10-02
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:MKTN | Federated Hermes MDT Market Neutral ETF | US-listed ETF | United States | 8.51% |
| US:IALT | iShares Systematic Alternatives Active ETF | US-listed ETF | United States | 8.51% |
| US:NSEP | Innovator Growth-100 Power Buffer ETF - September | US-listed ETF | United States | 8.51% |
| US:GSG | iShares GSCI Commodity-Indexed Trust Fund | US-listed ETF | United States | 1.76% |
| US:LTCC | Canary Litecoin ETF | US-listed ETF | United States | 0.67% |
| US:ZCSH | The Zcash ETF Shares | US-listed ETF | United States | 0.33% |
| TR:KIE | TRIVE PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 15.00% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 12.14% |
| TR:PNU | PUSULA PORTFÖY İKİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 12.14% |
| TR:PRY | PUSULA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 12.14% |
| TR:BPZ | BULLS PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 5.59% |
| TR:ZTR | ZİRAAT PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 5.05% |
| TR:BRR | AK PORTFÖY İKİNCİ KISA VADELİ BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 5.05% |
| TR:OVD | QNB PORTFÖY EMTİA FON SEPETİ FONU | Fund of funds | Türkiye | 1.97% |
| TR:SGT | GARANTİ PORTFÖY SİBER GÜVENLİK TEKNOLOJİLERİ DEĞİŞKEN FON | Flexible fund | Türkiye | 0.96% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 0.55% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 0.55% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.55% |
| **Türkiye total** | | | | **71.70%** |
| **United States total** | | | | **28.30%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 12 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 48.58% of the portfolio; median TRY money market 4-week return at the cutoff 2.79%. No-trade band: 8 positions left unchanged because their target was within 2 points of the drifted weight (7.34% of the portfolio not traded). First decision of the period: portfolio built from cash. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.30% against 0.11% for the weekly equal-weight benchmark.

## Announcement 2: decision Monday 2026-10-05

- Latest available data: Friday 2026-10-02 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-10-05 to 2026-10-09
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:IALT | iShares Systematic Alternatives Active ETF | US-listed ETF | United States | 7.87% |
| US:BOCT | Innovator U.S. Equity Buffer ETF - October | US-listed ETF | United States | 7.87% |
| US:RISR | FolioBeyond Alternative Income and Interest Rate Hedge ETF | US-listed ETF | United States | 7.87% |
| US:SEA | U.S. Global Sea to Sky Cargo ETF | US-listed ETF | United States | 1.83% |
| US:LTCC | Canary Litecoin ETF | US-listed ETF | United States | 0.60% |
| US:ZCSH | The Zcash ETF Shares | US-listed ETF | United States | 0.28% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 15.00% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 12.63% |
| TR:KIE | TRIVE PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 12.63% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 12.63% |
| TR:ZTR | ZİRAAT PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 5.58% |
| TR:BRR | AK PORTFÖY İKİNCİ KISA VADELİ BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 5.58% |
| TR:TMC | İŞ PORTFÖY TEMA DEĞİŞKEN FON | Flexible fund | Türkiye | 4.66% |
| TR:SGT | GARANTİ PORTFÖY SİBER GÜVENLİK TEKNOLOJİLERİ DEĞİŞKEN FON | Flexible fund | Türkiye | 1.06% |
| TR:PNU | PUSULA PORTFÖY İKİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.80% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.80% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.80% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.80% |
| TR:AES | AK PORTFÖY PETROL YABANCI BYF FON SEPETİ FONU | Fund of funds | Türkiye | 0.70% |
| **Türkiye total** | | | | **73.68%** |
| **United States total** | | | | **26.32%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 13 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 50.54% of the portfolio; median TRY money market 4-week return at the cutoff 2.75%. No-trade band: 11 positions left unchanged because their target was within 2 points of the drifted weight (8.65% of the portfolio not traded). Changes against the previous week: added TR:AES, TR:HVT, TR:PRD, TR:TMC, US:BOCT, US:RISR, US:SEA; removed TR:BPZ, TR:OVD, TR:PRY, US:GSG, US:MKTN, US:NSEP. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.64% against 0.50% for the weekly equal-weight benchmark.

## Announcement 3: decision Monday 2026-10-12

- Latest available data: Friday 2026-10-09 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-10-12 to 2026-10-16
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:IALT | iShares Systematic Alternatives Active ETF | US-listed ETF | United States | 12.12% |
| US:QSPT | FT Vest Nasdaq-100 Buffer ETF - September | US-listed ETF | United States | 11.33% |
| US:SEA | U.S. Global Sea to Sky Cargo ETF | US-listed ETF | United States | 2.81% |
| US:PFIX | Simplify Interest Rate Hedge ETF | US-listed ETF | United States | 1.53% |
| US:EWZS | iShares MSCI Brazil Small-Cap ETF | US-listed ETF | United States | 1.06% |
| US:LTCC | Canary Litecoin ETF | US-listed ETF | United States | 0.87% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 15.00% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 11.68% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 11.68% |
| TR:KIE | TRIVE PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 11.68% |
| TR:EIL | ASTRA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 5.99% |
| TR:PTP | AHLATCI PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 5.46% |
| TR:ZTR | ZİRAAT PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 5.46% |
| TR:SGT | GARANTİ PORTFÖY SİBER GÜVENLİK TEKNOLOJİLERİ DEĞİŞKEN FON | Flexible fund | Türkiye | 1.04% |
| TR:AES | AK PORTFÖY PETROL YABANCI BYF FON SEPETİ FONU | Fund of funds | Türkiye | 0.71% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.53% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.53% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.53% |
| **Türkiye total** | | | | **70.28%** |
| **United States total** | | | | **29.72%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 12 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 46.70% of the portfolio; median TRY money market 4-week return at the cutoff 2.75%. No-trade band: 13 positions left unchanged because their target was within 2 points of the drifted weight (10.79% of the portfolio not traded). Changes against the previous week: added TR:EIL, TR:PTP, US:EWZS, US:PFIX, US:QSPT; removed TR:BRR, TR:PNU, TR:TMC, US:BOCT, US:RISR, US:ZCSH. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return -0.10% against -0.98% for the weekly equal-weight benchmark.

## Announcement 4: decision Monday 2026-10-19

- Latest available data: Friday 2026-10-16 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-10-19 to 2026-10-23
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:FOCT | FT Vest U.S. Equity Buffer ETF - October | US-listed ETF | United States | 8.59% |
| US:MKTN | Federated Hermes MDT Market Neutral ETF | US-listed ETF | United States | 8.59% |
| US:SDMF | Simplify DBi CTA Managed Futures Index ETF | US-listed ETF | United States | 5.84% |
| US:PXE | Invesco Energy Exploration & Production ETF | US-listed ETF | United States | 1.45% |
| US:EWZS | iShares MSCI Brazil Small-Cap ETF | US-listed ETF | United States | 0.71% |
| US:VAVX | VanEck Avalanche ETF | US-listed ETF | United States | 0.65% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 15.00% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 12.68% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 12.68% |
| TR:KIE | TRIVE PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 12.68% |
| TR:EIL | ASTRA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 5.14% |
| TR:TI6 | İŞ PORTFÖY BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 4.57% |
| TR:NBS | NUROL PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 4.57% |
| TR:TMC | İŞ PORTFÖY TEMA DEĞİŞKEN FON | Flexible fund | Türkiye | 4.49% |
| TR:AES | AK PORTFÖY PETROL YABANCI BYF FON SEPETİ FONU | Fund of funds | Türkiye | 0.65% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.56% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.56% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.56% |
| **Türkiye total** | | | | **74.17%** |
| **United States total** | | | | **25.83%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 12 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 50.74% of the portfolio; median TRY money market 4-week return at the cutoff 2.78%. No-trade band: 11 positions left unchanged because their target was within 2 points of the drifted weight (6.91% of the portfolio not traded). Changes against the previous week: added TR:NBS, TR:TI6, TR:TMC, US:FOCT, US:MKTN, US:PXE, US:SDMF, US:VAVX; removed TR:PTP, TR:SGT, TR:ZTR, US:IALT, US:LTCC, US:PFIX, US:QSPT, US:SEA. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.39% against -0.17% for the weekly equal-weight benchmark.

## Announcement 5: decision Monday 2026-10-26

- Latest available data: Friday 2026-10-23 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-10-26 to 2026-10-30
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:MKTN | Federated Hermes MDT Market Neutral ETF | US-listed ETF | United States | 13.16% |
| US:RSPH | Invesco S&P 500 Equal Weight Health Care ETF | US-listed ETF | United States | 3.87% |
| US:CANE | Teucrium Sugar Fund ETV | US-listed ETF | United States | 2.49% |
| US:PXE | Invesco Energy Exploration & Production ETF | US-listed ETF | United States | 2.21% |
| US:WCBR | WisdomTree Cybersecurity Fund | US-listed ETF | United States | 1.21% |
| US:EWZS | iShares MSCI Brazil Small-Cap ETF | US-listed ETF | United States | 1.08% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 15.00% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.20% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.20% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 13.20% |
| TR:EIL | ASTRA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 5.17% |
| TR:TI6 | İŞ PORTFÖY BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 4.50% |
| TR:NBS | NUROL PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 4.50% |
| TR:FYO | QNB PORTFÖY ÖZEL SEKTÖR BORÇLANMA ARAÇLARI FONU | Bond fund | Türkiye | 4.50% |
| TR:AES | AK PORTFÖY PETROL YABANCI BYF FON SEPETİ FONU | Fund of funds | Türkiye | 0.71% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.67% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.67% |
| TR:SPP | SPARTA PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.67% |
| **Türkiye total** | | | | **75.98%** |
| **United States total** | | | | **24.02%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 12 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 52.79% of the portfolio; median TRY money market 4-week return at the cutoff 2.76%. No-trade band: 13 positions left unchanged because their target was within 2 points of the drifted weight (7.75% of the portfolio not traded). Changes against the previous week: added TR:FYO, TR:SPP, US:CANE, US:RSPH, US:WCBR; removed TR:KIE, TR:TMC, US:FOCT, US:SDMF, US:VAVX. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.54% against 0.02% for the weekly equal-weight benchmark.

## Announcement 6: decision Monday 2026-11-02

- Latest available data: Friday 2026-10-30 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-11-02 to 2026-11-06
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:MKTN | Federated Hermes MDT Market Neutral ETF | US-listed ETF | United States | 7.43% |
| US:JELH | Janus Henderson Equity Linked High Income ETF | US-listed ETF | United States | 7.43% |
| US:QVAL | Alpha Architect U.S. Quantitative Value ETF | US-listed ETF | United States | 2.99% |
| US:BTAL | AGF U.S. Market Neutral Anti-Beta Fund | US-listed ETF | United States | 1.92% |
| US:USL | United States 12 Month Oil | US-listed ETF | United States | 1.86% |
| US:HTEC | ROBO Global Healthcare Technology and Innovation ETF | US-listed ETF | United States | 1.58% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.40% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.40% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.40% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 13.40% |
| TR:BRR | AK PORTFÖY İKİNCİ KISA VADELİ BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 6.29% |
| TR:EIL | ASTRA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 6.29% |
| TR:SPP | SPARTA PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 6.29% |
| TR:AFS | AK PORTFÖY SAĞLIK SEKTÖRÜ YABANCI HİSSE SENEDİ FONU | Foreign equity fund | Türkiye | 1.87% |
| TR:AES | AK PORTFÖY PETROL YABANCI BYF FON SEPETİ FONU | Fund of funds | Türkiye | 1.25% |
| TR:SGT | GARANTİ PORTFÖY SİBER GÜVENLİK TEKNOLOJİLERİ DEĞİŞKEN FON | Flexible fund | Türkiye | 1.19% |
| **Türkiye total** | | | | **76.78%** |
| **United States total** | | | | **23.22%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 10 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 53.62% of the portfolio; median TRY money market 4-week return at the cutoff 2.74%. No-trade band: 9 positions left unchanged because their target was within 2 points of the drifted weight (8.38% of the portfolio not traded). Changes against the previous week: added TR:AFS, TR:BRR, TR:SGT, US:BTAL, US:HTEC, US:JELH, US:QVAL, US:USL; removed TR:FYO, TR:NBS, TR:PRD, TR:RBP, TR:TI6, US:CANE, US:EWZS, US:PXE, US:RSPH, US:WCBR. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.11% against -0.85% for the weekly equal-weight benchmark.

## Announcement 7: decision Monday 2026-11-09

- Latest available data: Friday 2026-11-06 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-11-09 to 2026-11-13
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:ILS | Brookmont Catastrophic Bond ETF | US-listed ETF | United States | 7.26% |
| US:FLSP | Franklin Systematic Style Premia ETF | US-listed ETF | United States | 7.26% |
| US:MVFD | Monarch Volume Factor Dividend Tree Index ETF | US-listed ETF | United States | 2.94% |
| US:MSFY | Kurv Yield Premium Strategy Microsoft (MSFT) ETF | US-listed ETF | United States | 1.64% |
| US:PBPH | Portfolio Building Block World Pharma and Biotech Index ETF | US-listed ETF | United States | 1.54% |
| US:VIXY | VIX Short-Term Futures ETF | US-listed ETF | United States | 0.93% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 15.00% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.83% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.83% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 13.83% |
| TR:NBS | NUROL PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 4.40% |
| TR:PPP | PERFORM PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 4.40% |
| TR:BRR | AK PORTFÖY İKİNCİ KISA VADELİ BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 4.40% |
| TR:FYO | QNB PORTFÖY ÖZEL SEKTÖR BORÇLANMA ARAÇLARI FONU | Bond fund | Türkiye | 4.40% |
| TR:AFS | AK PORTFÖY SAĞLIK SEKTÖRÜ YABANCI HİSSE SENEDİ FONU | Foreign equity fund | Türkiye | 1.09% |
| TR:DAP | DESTEK PORTFÖY PARA PİYASASI FONU | Money market fund | Türkiye | 0.81% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.81% |
| TR:GOP | GOLDEN GLOBAL PORTFÖY PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 0.81% |
| TR:SPP | SPARTA PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.81% |
| **Türkiye total** | | | | **78.42%** |
| **United States total** | | | | **21.58%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 13 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 55.32% of the portfolio; median TRY money market 4-week return at the cutoff 2.72%. No-trade band: 14 positions left unchanged because their target was within 2 points of the drifted weight (17.26% of the portfolio not traded). Changes against the previous week: added TR:DAP, TR:FYO, TR:NBS, TR:PPP, TR:PRD, TR:RBP, US:FLSP, US:ILS, US:MSFY, US:MVFD, US:PBPH, US:VIXY; removed TR:AES, TR:EIL, TR:SGT, US:BTAL, US:HTEC, US:JELH, US:MKTN, US:QVAL, US:USL. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.51% against 1.07% for the weekly equal-weight benchmark.

## Announcement 8: decision Monday 2026-11-16

- Latest available data: Friday 2026-11-13 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-11-16 to 2026-11-20
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:ILS | Brookmont Catastrophic Bond ETF | US-listed ETF | United States | 9.64% |
| US:MVFD | Monarch Volume Factor Dividend Tree Index ETF | US-listed ETF | United States | 3.80% |
| US:BRKW | Roundhill BRKB WeeklyPay ETF | US-listed ETF | United States | 2.91% |
| US:TOLL | Tema Monopolies and Oligopolies ETF | US-listed ETF | United States | 2.61% |
| US:PBPH | Portfolio Building Block World Pharma and Biotech Index ETF | US-listed ETF | United States | 2.39% |
| US:QAT | iShares MSCI Qatar ETF | US-listed ETF | United States | 1.79% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 15.00% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.47% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 13.47% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 13.47% |
| TR:NBS | NUROL PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 4.77% |
| TR:BRR | AK PORTFÖY İKİNCİ KISA VADELİ BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 4.77% |
| TR:PRR | INVEO PORTFÖY PARA PİYASASI KATILIM (TL) FONU | Money market fund | Türkiye | 4.77% |
| TR:TMC | İŞ PORTFÖY TEMA DEĞİŞKEN FON | Flexible fund | Türkiye | 2.74% |
| TR:AFS | AK PORTFÖY SAĞLIK SEKTÖRÜ YABANCI HİSSE SENEDİ FONU | Foreign equity fund | Türkiye | 1.15% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.81% |
| TR:EIL | ASTRA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.81% |
| TR:IRY | INVEO PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.81% |
| TR:SPP | SPARTA PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 0.81% |
| **Türkiye total** | | | | **76.85%** |
| **United States total** | | | | **23.15%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 13 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 53.86% of the portfolio; median TRY money market 4-week return at the cutoff 2.71%. No-trade band: 18 positions left unchanged because their target was within 2 points of the drifted weight (16.27% of the portfolio not traded). Changes against the previous week: added TR:EIL, TR:IRY, TR:PRR, TR:TMC, US:BRKW, US:QAT, US:TOLL; removed TR:DAP, TR:FYO, TR:GOP, TR:PPP, US:FLSP, US:MSFY, US:VIXY. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return -0.09% against -5.19% for the weekly equal-weight benchmark.

## Announcement 9: decision Monday 2026-11-23

- Latest available data: Friday 2026-11-20 close (TEFAS unit prices and US closes of that day)
- Effective decision window: 2026-11-23 to 2026-11-27
- Algorithm version: v2.0-competition (unchanged)
- Submission: retrospective, generated 13 December 2026

| Holding | Name | Type | Market | Weight |
|---|---|---|---|---:|
| US:MKTN | Federated Hermes MDT Market Neutral ETF | US-listed ETF | United States | 4.73% |
| US:ILS | Brookmont Catastrophic Bond ETF | US-listed ETF | United States | 4.73% |
| US:AAA | Alternative Access First Priority CLO Bond ETF | US-listed ETF | United States | 4.73% |
| US:FLSP | Franklin Systematic Style Premia ETF | US-listed ETF | United States | 4.48% |
| US:INDY | iShares India 50 ETF | US-listed ETF | United States | 1.06% |
| US:MEDI | Harbor Health Care ETF | US-listed ETF | United States | 1.05% |
| TR:KHP | KUVEYT TÜRK PORTFÖY PAYLAŞIMLI HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 15.00% |
| TR:PRD | PİRAMİT PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 15.00% |
| TR:ZA2 | KUVEYT TÜRK PORTFÖY İKİNCİ SEPET HESAP PARA PİYASASI KATILIM FONU | Money market fund | Türkiye | 14.16% |
| TR:HVT | ALLBATROSS PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 14.16% |
| TR:IRY | INVEO PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 5.22% |
| TR:BRR | AK PORTFÖY İKİNCİ KISA VADELİ BORÇLANMA ARAÇLARI (TL) FONU | Bond fund | Türkiye | 3.76% |
| TR:ZTR | ZİRAAT PORTFÖY BIST TLREF ENDEKSİ (TL) BORSA YATIRIM FONU | ETF (BYF), other | Türkiye | 3.76% |
| TR:PPI | YAPI KREDİ PORTFÖY ÜÇÜNCÜ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 3.76% |
| TR:RBP | RE-PIE PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 1.46% |
| TR:SPP | SPARTA PORTFÖY BİRİNCİ PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 1.46% |
| TR:EIL | ASTRA PORTFÖY PARA PİYASASI (TL) FONU | Money market fund | Türkiye | 1.46% |
| **Türkiye total** | | | | **79.22%** |
| **United States total** | | | | **20.78%** |
| Cash, TRY | | | | 0.00% |
| Cash, USD | | | | 0.00% |
| **Total** | | | | **100.00%** |

**Signals and changes.** 11 Turkish and 6 US holdings. Money market sleeve (idle TRY cash spread equally over the best max(3, ceil(cash/15%)) eligible money market funds by 12-week return, at most 15% each): 56.65% of the portfolio; median TRY money market 4-week return at the cutoff 2.69%. No-trade band: 12 positions left unchanged because their target was within 2 points of the drifted weight (14.30% of the portfolio not traded). Changes against the previous week: added TR:PPI, TR:ZTR, US:AAA, US:FLSP, US:INDY, US:MEDI, US:MKTN; removed TR:AFS, TR:NBS, TR:PRR, TR:TMC, US:BRKW, US:MVFD, US:PBPH, US:QAT, US:TOLL. Signals: price score (return above cash per unit of risk, 4 and 12 weeks) blended 75/25 with 4-week net new money (TR) or relative dollar volume (US); liquidity floor US $100k a day, TR fund value 100 million TRY.

*Recorded after the week (not part of the announcement):* net return 0.74% against 3.32% for the weekly equal-weight benchmark.
