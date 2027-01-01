# Data dictionary

Reference for every raw file, every series family, and every processed panel. Later stages should use this document instead of reopening the raw data.

**Producing notebooks:** `notebooks/00_data_inventory.ipynb` (raw facts), `notebooks/01_data_cleaning.ipynb` (conversions and processed panels), and from Stage 1 `notebooks/02_baseline_carry.ipynb` and `notebooks/03_vol_targeting_baseline.ipynb` (Section 9), and from Stage 2 `notebooks/04_transaction_costs.ipynb` (Section 10). Facts that depend on values were established on data up to **2021-06-30** only (Stage 0 evaluation-period protocol). Availability facts (first and last dates, counts) use the full sample.

**Status:** Stage 0, Revision 2, plus the Stage 1 panels (Section 9). Universe and rule choices are **LOCKED** in `docs/decision_log.md` (D0.1 to D0.13, D1.1 to D1.12); this document cites the decision numbers.

## 1. Raw files (`data/raw/`, local only)

All files are in long format with columns `date, ticker, field, value`. In 8 files `value` is delivered as a string. In the 5 files that came from the Excel workbook it is a float, and `date` is a datetime. No value fails numeric parsing: the only non-numeric entries are true nulls. There are no duplicate `(date, ticker, field)` rows. Rows after 2026-06-30 (4 to 70 per file, in the 5 workbook files only) are outside the sample and are dropped at load time by `src.data.load_raw_long`.

| file | rows | tickers | fields | first_date | last_date | rows_after_sample_end | frequency | delivered_value_dtype |
|---|---|---|---|---|---|---|---|---|
| g10_fx_spot_forward_long | 1007085 | 66 | PX_ASK, PX_BID, PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (66) | str |
| em_fx_spot_forward_long | 1393179 | 95 | PX_ASK, PX_BID, PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (95) | str |
| g10_fx_options_long | 4170477 | 275 | PX_ASK, PX_BID, PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (275) | str |
| em_fx_options_long | 4847571 | 325 | PX_ASK, PX_BID, PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (325) | str |
| global_risk_long | 95156 | 19 | PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (19) | str |
| macro_market_proxies_long | 98582 | 24 | PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (20), monthly (3), quarterly (1) | str |
| em_risk_long | 5091 | 1 | PX_LAST | 2007-01-01 | 2026-07-06 | 4 | daily (1) | float64 |
| fx_carry_benchmarks_long | 15273 | 3 | PX_LAST | 2007-01-01 | 2026-07-06 | 12 | daily (3) | float64 |
| usd_riskfree_long | 5091 | 1 | PX_LAST | 2007-01-01 | 2026-07-06 | 4 | daily (1) | float64 |
| g10_interest_rates_long | 365973 | 81 | PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (81) | str |
| g10_rates_gaps_long | 20364 | 4 | PX_LAST | 2007-01-01 | 2026-07-06 | 16 | daily (4) | float64 |
| em_interest_rates_long | 134365 | 34 | PX_LAST | 2007-01-01 | 2026-06-30 | 0 | daily (34) | str |
| em_onshore_rates_long | 87564 | 16 | PX_LAST | 2007-01-01 | 2026-07-06 | 70 | daily (16) | float64 |

**Not delivered:**
- `FX_extra_data.xlsx`, which the outline lists as the raw source of the five float-typed files. Two metadata CSVs are present instead: `ticker_manifest.csv` and `download_coverage_summary.csv`.
- The CNY and INR deliverable forwards, `CLSWA`, `NIBOR12M` and `STIB12M`, which were requested according to the manifest.

**Event data:** none. There are no FOMC dates, policy-surprise series or fed funds futures. See notebook 00, Q3.

**Weekend rows:**
- ILS on 7 Sundays in 2011 (21 rows; dropped, see notebook 01, Section 4.1).
- Low-frequency macro series stamped on calendar month-ends that fall on weekends (226 rows; kept, because the stamp is a reference-period label).
- `GIND3M`, `NSERO`, `SHIF1M`, `SHIF3M`, stored on a 7-day calendar (weekend rows dropped in `rates_daily`).

## 1a. Interim layer (`data/interim/`, local only; decision D0.13)

Notebook 00 combines the 13 raw files into four category files. They exist so that there is one file per data category, the 7 duplicate macro tickers are removed once, and notebook 01 reads four inputs instead of thirteen.

| File | Source files | Rows | Tickers |
|---|---|---|---|
| `fx_spot_forward_long.parquet` | `g10_fx_spot_forward_long`, `em_fx_spot_forward_long` | 2,400,264 | 161 |
| `fx_options_long.parquet` | `g10_fx_options_long`, `em_fx_options_long` | 9,018,048 | 600 |
| `rates_long.parquet` | `g10_interest_rates_long`, `g10_rates_gaps_long`, `em_interest_rates_long`, `em_onshore_rates_long`, `usd_riskfree_long` | 613,267 | 136 |
| `macro_long.parquet` | `global_risk_long`, `macro_market_proxies_long`, `em_risk_long`, `fx_carry_benchmarks_long` | 179,088 | 40 |

- **Columns:** `date` (datetime), `ticker`, `field`, `value` (float), `source_file` (the raw file the row came from).
- **Done here:** numbers parsed; rows after 2026-06-30 dropped (90 rates rows, 16 macro rows); the `macro_market_proxies_long` copies of the 7 duplicate tickers removed (34,998 rows; D0.9).
- **Not done here:** no other cleaning. Weekend rows, gaps, nulls and crossed quotes are kept as delivered. No calendar, conversion or sign decisions; those are made in notebook 01.
- **Date storage:** the raw files store `date` either as `date32` or as `timestamp[ns]`, so the combined `date` column has millisecond resolution in the FX files and nanosecond resolution in the rates and macro files. The dates themselves are unaffected.
- **Access:** `src.data.load_interim(category, include_evaluation=False)` drops dates after 2021-06-30 by default. **Only notebook 01 reads the interim layer.** Later stages must not read `data/interim/`; they load processed panels with `src.data.load_processed()`.

## 1b. Master series table (`outputs/tables/series_master.csv`)

One row per ticker (937 rows: 161 FX, 600 options, 136 rates, 40 macro), built in notebook 00 from the interim files. Columns:
- `category` (`fx_spot_forward`, `fx_options`, `rates`, `macro`), `ticker`, `description` (one plain-English line), `currency` (where applicable);
- `instrument`: FX `SPOT` or `FWD_POINTS`; options `ATM_VOL`, `RR` or `BF`; rates the rate type (IBOR, OIS, deposit, T-bill, overnight, policy, local money market, swap, FX-implied); macro a type label (`equity index`, `volatility index`, `commodity`, `yield`, `credit spread`, `carry benchmark`, `US macro (low frequency)`, and others);
- `delta` (options only: 25 or 10 for RR and BF), `tenor`;
- `fields_available` (e.g. `PX_LAST, PX_BID, PX_ASK`);
- `first_date`, `last_date`, `n_obs_px_last`, `weekday_coverage_px_last` (share of weekdays between first and last date with a PX_LAST; **missing for the 4 monthly and quarterly series**, CPI YoY, CPI NSA, M2 YoY and nominal GDP, because a share of weekdays is meaningless for them; Revision 2), `frequency`, `units`;
- `source_file`, `identification_confidence` (macro and rates only: confirmed, likely or unknown).

The rate labels in `rates_daily` (currency, rate type, tenor) are taken from this table.

## 2. Conventions used in all processed data

- **Quote direction:** spot $S$ and forward $F$ are **USD per unit of foreign currency**. A rise means the foreign currency appreciated. Raw quotes in foreign-per-USD are inverted, and bid and ask swap on inversion: $\text{bid}^{\$/\text{fc}} = 1/\text{ask}^{\text{fc}/\$}$ and $\text{ask}^{\$/\text{fc}} = 1/\text{bid}^{\text{fc}/\$}$.
- **Forward outright from points**, in the raw quote direction: $F_{\text{quote}} = S_{\text{quote}} + \text{points}/\text{scale}$. For bid and ask, use spot bid plus points bid, and spot ask plus points ask. Then convert to USD per foreign.
- **Carry:** $c_t = \log S_t - \log F_t$ (USD per foreign). The annualized implied differential is approximately $c_t \times 12/m$ for an $m$-month forward, using a 30/360-style month fraction. Positive means the foreign rate is above the USD rate.
- **Mid** = (bid + ask)/2, computed in the raw quote direction before inversion. **Last** = PX_LAST, converted the same way.
- **Trading calendar:** Monday to Friday. Weekday holidays are kept as missing, never filled.
- **Month-end:** the last weekday of the calendar month. If spot or the 1M forward has no PX_LAST on that day, fall back to the latest earlier weekday within 3 weekdays on which both exist. Otherwise the month is missing. All instruments of one currency come from the same source date.
- **Risk reversals:** aligned so that higher = more expensive protection against **foreign-currency depreciation**. For XXXUSD option tickers, aligned = −raw. For USDXXX tickers, aligned = +raw.
- **Close times (assumed):** Bloomberg FX PX_LAST is the New York close, 5 pm ET. US equity indices close at 4:00 pm ET, VIX at 4:15 pm ET, and Treasury yields, DXY, gold, MOVE and JPM FX vol at the end of the New York day. Commodity futures settle at about 1:30 to 2:30 pm ET, and foreign government yields at their local closes. All of these are at or before the FX close, so same-day use is assumed safe. `FEDL01` and `SOFRRATE` are published the next morning, so they are stored lagged by one weekday.
  - **Stage 2 finding (notebook 03, Step 6b):** the New York close is **not** consistent with the data for eight currencies. Their daily spot returns have a lag +1 correlation with EUR of 0.11 to 0.31 on discovery (MYR 0.31, KRW 0.26, THB 0.23, IDR 0.21, INR 0.15, PHP 0.14, ILS 0.12, CLP 0.11; COP 0.10), with near-zero lag −1 correlations. So their PX_LAST is probably recorded earlier in the day, likely at a local close. G10 and the other EM currencies look synchronous with EUR. This does not affect month-end returns, which are measured close to close one month apart. It does affect daily cross-currency covariances and any daily signal (Stages 3 and 6).

## 3. FX spot and forwards (`g10_fx_spot_forward_long`, `em_fx_spot_forward_long`)

- **Fields:** PX_LAST, PX_BID, PX_ASK.
- **Tenors:** 1W (G10 file only), 1M, 3M, 6M, 12M.
- **Forward tickers:** all 131 hold **forward points**, not outrights.
- **Scale:** derived per family from {1, 10, 100, 1000, 10000} on pre-evaluation data and verified against policy-rate differentials, CIP and cross-tenor consistency. See `outputs/tables/forward_point_scales.csv`.
- **Daily coverage:** spot and forwards run 2007-01-01/02 to 2026-06-30 for every currency, except CNH (spot from 2010-08-23, forwards from 2010-08-26) and CNY (spot only).

| currency | spot_ticker | raw_spot_quote_direction | forward_type | forward_tickers | point_scale | forward_verdict | first_forward_date | spot_bid_ask_share | group | include_from | regime_flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AUD | AUD Curncy | USD_PER_FOREIGN | deliverable | AUD1W AUD1M AUD3M AUD6M AUD12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| CAD | CAD Curncy | FOREIGN_PER_USD | deliverable | CAD1W CAD1M CAD3M CAD6M CAD12M | 10000 | verified with explained gap | 2007-01-01 | 0.9998 | G10 | 2007-01-31 |  |
| CHF | CHF Curncy | FOREIGN_PER_USD | deliverable | CHF1W CHF1M CHF3M CHF6M CHF12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 | EURCHF floor 2011-09-06 to 2015-01-15 (managed regime); default: keep, flag |
| DKK | DKK Curncy | FOREIGN_PER_USD | deliverable | DKK1W DKK1M DKK3M DKK6M DKK12M | 10000 | verified | 2007-01-01 | 1.0 | excluded |  | ERM II peg |
| EUR | EUR Curncy | USD_PER_FOREIGN | deliverable | EUR1W EUR1M EUR3M EUR6M EUR12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| GBP | GBP Curncy | USD_PER_FOREIGN | deliverable | GBP1W GBP1M GBP3M GBP6M GBP12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| HKD | HKD Curncy | FOREIGN_PER_USD | deliverable | HKD1W HKD1M HKD3M HKD6M HKD12M | 10000 | verified | 2007-01-01 | 1.0 | excluded |  | hard peg |
| JPY | JPY Curncy | FOREIGN_PER_USD | deliverable | JPY1W JPY1M JPY3M JPY6M JPY12M | 100 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| NOK | NOK Curncy | FOREIGN_PER_USD | deliverable | NOK1W NOK1M NOK3M NOK6M NOK12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| NZD | NZD Curncy | USD_PER_FOREIGN | deliverable | NZD1W NZD1M NZD3M NZD6M NZD12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| SEK | SEK Curncy | FOREIGN_PER_USD | deliverable | SEK1W SEK1M SEK3M SEK6M SEK12M | 10000 | verified | 2007-01-01 | 1.0 | G10 | 2007-01-31 |  |
| BRL | BRL Curncy | FOREIGN_PER_USD | NDF | BCN1M BCN3M BCN6M BCN12M | 10000 | verified | 2007-01-02 | 0.9998 | EM | 2007-01-31 | NDF; onshore/offshore split (IOF tax on inflows 2009-2013) |
| CLP | CLP Curncy | FOREIGN_PER_USD | NDF | CHN1M CHN3M CHN6M CHN12M | 1 | verified | 2007-01-02 | 0.9952 | EM | 2007-01-31 | NDF |
| CNH | CNH Curncy | FOREIGN_PER_USD | deliverable | CNH1M CNH3M CNH6M CNH12M | 10000 | verified with explained gap | 2010-08-26 | 0.9993 | EM | 2010-08-31 | offshore/onshore split; capital controls; thin market 2010-2011 |
| CNY | CNY Curncy | FOREIGN_PER_USD | none |  |  |  |  | 0.9904 | excluded |  | managed, capital controls |
| COP | COP Curncy | FOREIGN_PER_USD | NDF | CLN1M CLN3M CLN6M CLN12M | 1 | verified | 2007-01-02 | 0.9981 | EM | 2007-01-31 | NDF |
| HUF | HUF Curncy | FOREIGN_PER_USD | deliverable | HUF1M HUF3M HUF6M HUF12M | 100 | verified | 2007-01-01 | 0.9998 | EM | 2007-01-31 |  |
| IDR | IDR Curncy | FOREIGN_PER_USD | NDF | IHO1M IHO3M IHO6M IHO12M | 1 | verified | 2007-01-02 | 0.9988 | EM | 2007-01-31 | NDF (ticker IHO, onshore/offshore status unconfirmed) |
| ILS | ILS Curncy | FOREIGN_PER_USD | deliverable | ILS1M ILS3M ILS6M ILS12M | 10000 | verified | 2007-01-02 | 0.9998 | EM | 2007-01-31 |  |
| INR | INR Curncy | FOREIGN_PER_USD | NDF | IRN1M IRN3M IRN6M IRN12M | 100 | verified | 2007-01-02 | 0.9996 | EM | 2007-01-31 | NDF; capital controls |
| KRW | KRW Curncy | FOREIGN_PER_USD | NDF | KWO1M KWO3M KWO6M KWO12M | 1 | verified with explained gap | 2007-01-02 | 0.9998 | EM | 2007-01-31 | NDF (ticker KWO, onshore/offshore status unconfirmed); NDF market disruption 2008 |
| MXN | MXN Curncy | FOREIGN_PER_USD | deliverable | MXN1M MXN3M MXN6M MXN12M | 10000 | verified | 2007-01-02 | 1.0 | EM | 2007-01-31 |  |
| MYR | MYR Curncy | FOREIGN_PER_USD | deliverable | MYR1M MYR3M MYR6M MYR12M | 10000 | verified | 2007-01-04 | 0.9994 | EM | 2007-01-31 | capital controls; offshore NDF restrictions from 2016-11; forward type unclear |
| PEN | PEN Curncy | FOREIGN_PER_USD | NDF | PSN1M PSN3M PSN6M PSN12M | 10000 | verified with explained gap | 2007-01-02 | 0.9983 | EM | 2007-01-31 | NDF; coarse and often stale points |
| PHP | PHP Curncy | FOREIGN_PER_USD | unclear (likely NDF) | PHP1M PHP3M PHP6M PHP12M | 1 | verified | 2007-01-03 | 0.9985 | EM | 2007-01-31 | NDF market; two forward families; primary family PHP{tenor} |
| PLN | PLN Curncy | FOREIGN_PER_USD | deliverable | PLN1M PLN3M PLN6M PLN12M | 10000 | verified | 2007-01-02 | 1.0 | EM | 2007-01-31 |  |
| SGD | SGD Curncy | FOREIGN_PER_USD | deliverable | SGD1M SGD3M SGD6M SGD12M | 10000 | verified | 2007-01-01 | 0.9998 | EM | 2007-01-31 | managed float (MAS NEER policy band) |
| THB | THB Curncy | FOREIGN_PER_USD | deliverable | THB1M THB3M THB6M THB12M | 100 | verified | 2007-01-02 | 0.9998 | EM | 2009-07-31 | URR on inflows 2006-12-18 to 2008-03-03 and limits on baht lending to non-residents; offshore forward vs onshore THBFIX gap; approved class-A episodes 2007-01 to 2008-02 and 2008-09 to 2009-04; excluded before 2009-07-31 (D0.11, revised); local rate THBFIX is FX-implied |
| TRY | TRY Curncy | FOREIGN_PER_USD | deliverable | TRY1M TRY3M TRY6M TRY12M | 10000 | verified | 2007-01-02 | 0.9996 | EM | 2007-01-31 | currency crisis 2018-08 (large depreciation, very high carry) |
| ZAR | ZAR Curncy | FOREIGN_PER_USD | deliverable | ZAR1M ZAR3M ZAR6M ZAR12M | 10000 | verified | 2007-01-01 | 0.9998 | EM | 2007-01-31 |  |
| PHP_PPN |  | FOREIGN_PER_USD | NDF | PPN1M PPN3M PPN6M PPN12M | 1 | verified with explained gap | 2007-01-03 |  | excluded |  |  |

**Conversion applied:**
- USD_PER_FOREIGN (AUD, EUR, GBP, NZD): no inversion.
- FOREIGN_PER_USD (all others): reciprocal, with the bid/ask swap.

**Bid/ask availability:** bid and ask exist for spot and points in every currency and tenor, on 99.0% to 100% of PX_LAST days. The exception is **ZAR 1M points**: 95.7% overall, with no bid/ask from 2007-09 to 2008-06.

**Crossed quotes:** 419 raw quotes have bid > ask. In `fx_daily`, the 404 affected converted rows keep `last` and `mid`, have `bid` and `ask` set to missing, and carry `bid_ask_crossed = True`. One non-positive value (PHP_PPN FWD_6M bid, 2008-11-06) was set to missing.

### 3.1 NDF ticker mapping

The NDF families use Bloomberg prefixes that do not match the ISO code. The outline's mapping was tested as follows:
- **Ratio test:** derived 1M outright / mapped spot must be near 1.
- **(a)** Correlation with the local-minus-USD rate differential.
- **(b)** Best-scale level gap against those rates.
- **(c)** Weekly co-movement of points with spot.

| family | mapped_currency | scale | median_F_over_S_1M | min_F_over_S_1M | max_F_over_S_1M | test_a_pick | test_b_pick | test_c_pick | votes_for_mapped | status |
|---|---|---|---|---|---|---|---|---|---|---|
| BCN | BRL | 10000 | 1.0062 | 0.9999 | 1.0201 | BRL | KRW | BRL | 2 | verified |
| CHN | CLP | 1 | 1.0015 | 0.9953 | 1.0079 | CLP | CLP | KRW | 2 | verified |
| CLN | COP | 1 | 1.0027 | 0.9774 | 1.0078 | COP | COP | COP | 3 | verified |
| IHO | IDR | 1 | 1.0042 | 1.0003 | 1.0204 | IDR | IDR | IDR | 3 | verified |
| IRN | INR | 100 | 1.0044 | 0.9926 | 1.0222 | CLP | INR | ZAR | 1 | supported by elimination |
| KWO | KRW | 1 | 1.0006 | 0.9781 | 1.0025 | INR | KRW | KRW | 2 | verified |
| PPN | PHP | 1 | 1.0014 | 0.9922 | 1.042 | COP | PHP | TRY | 1 | supported by elimination |
| PSN | PEN | 10000 | 1.0015 | 0.9913 | 1.0212 | BRL | CLP | PEN | 1 | supported by elimination |

All 8 mappings are accepted. `KWO` and `IHO` differ from the usual Bloomberg NDF codes (`KWN`, `IHN`), so whether they are onshore or offshore quotes is **unconfirmed**.

### 3.2 PHP: two forward families

- **`PHP{1M,3M,6M,12M}` (primary):** scale 1. It tracks the PHIREF fixing closely (correlation 0.97 to 0.99, median gap 0.06 to 0.16 pp) and has complete coverage. It may be an onshore or fixing-based forward. Whether it is deliverable is unknown.
- **`PPN{1M,3M,6M,12M}` (reference only, panel code `PHP_PPN`):** scale 1, NDF. Coverage collapses in 2016-2021 (3M and 12M have none in 2017-2019), and it correlates only 0.39 with the PHP family. It is excluded from strategy universes.

### 3.3 Known data-quality issues (pre-evaluation)

- **PEN points:** coarse, with 68% to 75% of values multiples of 5, and stale, with 11% to 18% of observations in runs of 5+ identical values and the longest run 39 weekdays (2016-09-29 to 2016-11-22). The scale of 10000 is verified on 125 month-ends.
- **Repeated spot values:** HKD and CNY spot have runs of 5+ identical values, explained by management against USD.
- **KRW NDF dislocation:** the implied differential reaches −12.7 pp in November 2008, then reverts by January 2009.
- **MYR:** forward coverage drops to 23% to 45% of weekdays from 2016-11 to 2017-02, after the offshore NDF measures.
- **Thin coverage months:** KRW 1M forward (12 months, 2016-11 to 2017-12 and 2020-05 to 2020-09); CLP spot and forwards (8 months, 2011-11 to 2012-09).
- **Missing weekdays:** EM holidays, up to 6.9% of weekdays (INR).
- **Stage 7:** the same screens (stale runs, jumps, scale consistency) must be rerun on 2021-07 to 2026-06 before any evaluation computation.

## 4. FX options (`g10_fx_options_long`, `em_fx_options_long`)

- **Coverage:** 24 currencies, 25 series each: instruments `V` (ATM vol), `25R`, `10R` (risk reversals), `25B`, `10B` (butterflies), at tenors 1W, 1M, 3M, 6M, 1Y. The ticker pattern is `{PAIR}{instrument}{tenor} Curncy`, for example `AUDUSD25R1M Curncy` or `USDBRLV1M Curncy`.
- **Fields:** PX_LAST, PX_BID, PX_ASK. `options_daily` uses PX_LAST.
- **Units:** vol points (10.5 = 10.5% annualized implied vol).
- **Quote direction:** ATM vol and butterflies do not depend on it. Risk reversals do: the raw value is the vol of the base-currency call minus the base-currency put, and the aligned values follow the rule in Section 2.
- **Delta conventions: unknown from the data.** Bloomberg's defaults differ by pair: spot delta for most G10 pairs at tenors up to 1Y, forward delta for many EM pairs, and premium-adjusted delta when the premium currency is not USD (for example USDJPY). Comparisons over time within a currency are unaffected. Level comparisons across currencies may be affected slightly.

| currency | pair | pattern | instruments | tenors | earliest_first | latest_first | min_weekday_coverage | rr_alignment |
|---|---|---|---|---|---|---|---|---|
| AUD | AUDUSD | XXXUSD | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9996 | aligned = -raw |
| BRL | USDBRL | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9933 | aligned = +raw |
| CAD | USDCAD | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9963 | aligned = +raw |
| CHF | USDCHF | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9943 | aligned = +raw |
| CNH | USDCNH | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2011-02-23 | 2011-02-23 | 0.981 | aligned = +raw |
| CNY | USDCNY | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-04 | 0.9654 | aligned = +raw |
| DKK | USDDKK | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9514 | aligned = +raw |
| EUR | EURUSD | XXXUSD | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9947 | aligned = -raw |
| GBP | GBPUSD | XXXUSD | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9945 | aligned = -raw |
| HKD | USDHKD | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-05-23 | 0.9227 | aligned = +raw |
| HUF | USDHUF | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9744 | aligned = +raw |
| ILS | USDILS | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9876 | aligned = +raw |
| INR | USDINR | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9681 | aligned = +raw |
| JPY | USDJPY | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 1.0 | aligned = +raw |
| KRW | USDKRW | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-03 | 0.9845 | aligned = +raw |
| MXN | USDMXN | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9992 | aligned = +raw |
| NOK | USDNOK | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9644 | aligned = +raw |
| NZD | NZDUSD | XXXUSD | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9941 | aligned = -raw |
| PLN | USDPLN | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9949 | aligned = +raw |
| SEK | USDSEK | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-02 | 0.9831 | aligned = +raw |
| SGD | USDSGD | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-03 | 0.977 | aligned = +raw |
| THB | USDTHB | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-04 | 0.9306 | aligned = +raw |
| TRY | USDTRY | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-02 | 2007-01-02 | 0.9971 | aligned = +raw |
| ZAR | USDZAR | USDXXX | V 25R 10R 25B 10B | 1W 1M 3M 6M 1Y | 2007-01-01 | 2007-01-01 | 0.9937 | aligned = +raw |

- **Options universe (LOCKED, D0.5; 21):** AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK, BRL, CNH (options from 2011-02-23; in the universe from the 2011-02-28 month-end), HUF, ILS, INR, KRW, MXN, PLN, SGD, THB (from 2009-07-31, D0.11 revised in Revision 2), TRY, ZAR.
- **Options but excluded from strategy universes:** DKK, HKD, CNY.
- **No options:** CLP, COP, IDR, MYR, PEN, PHP.
- **Full detail:** first and last dates per currency, instrument and tenor are in `outputs/tables/options_coverage.csv`.

**Sign check (pre-evaluation):** the aligned 1M 25D RR rises in October 2008 and March 2020 for AUD, NZD and every EM currency, and falls for JPY in both episodes. CHF falls in 2020 but rises slightly in 2008 (+0.30). 44 of 45 currency-episodes fit.

## 5. Macro and market series

### 5.1 Identification of every non-rate series

| file | ticker | identification | units | frequency | first_date | last_date | confidence | reason |
|---|---|---|---|---|---|---|---|---|
| em_risk_long | JPEIGLSP Index | JPMorgan EMBI Global sovereign spread | bp | daily | 2007-01-01 | 2026-06-30 | confirmed | levels 151-891 pre-evaluation; peak 891 on 2008-10-24 |
| fx_carry_benchmarks_long | DBHVBUSI Index | Deutsche Bank Currency Harvest Balanced Index (USD; G10 + EM) | index | daily | 2007-01-01 | 2026-06-30 | likely | ticker name; falls 28% from 2008-08 to 2008-10 |
| fx_carry_benchmarks_long | DBHVG10U Index | Deutsche Bank G10 Currency Future Harvest Index (USD, excess return) | index | daily | 2007-01-01 | 2026-06-30 | likely | ticker name; falls 37% from 2007-07 to 2009-02 (G10 carry crash) |
| fx_carry_benchmarks_long | FXCTEM8 Index | Bloomberg FX Carry Trade Index, 8 EM currencies funded in USD | index | daily | 2007-01-01 | 2026-06-30 | likely | ticker name; falls 29% from 2008-08 to 2009-03 (EM carry crash) |
| global_risk_long | BCOM Index | Bloomberg Commodity Index | index | daily | 2007-01-03 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | CL1 Comdty | WTI crude oil front-month future | USD/bbl | daily | 2007-01-02 | 2026-06-30 | confirmed | standard generic ticker; 140 on 2008-06-30 |
| global_risk_long | CO1 Comdty | Brent crude oil front-month future | USD/bbl | daily | 2007-01-02 | 2026-06-30 | confirmed | standard generic ticker |
| global_risk_long | DXY Curncy | US Dollar Index (ICE) | index | daily | 2007-01-02 | 2026-06-30 | confirmed | standard ticker; ~72 in mid-2008, ~96 end-2019 |
| global_risk_long | HG1 Comdty | COMEX copper front-month future | USc/lb | daily | 2007-01-02 | 2026-06-30 | confirmed | standard generic ticker; ~390 mid-2008 |
| global_risk_long | JPMVXYEM Index | JPMorgan EM FX Volatility Index | vol points | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | JPMVXYG7 Index | JPMorgan G7 FX Volatility Index | vol points | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | JPMVXYGL Index | JPMorgan Global FX Volatility Index | vol points | daily | 2007-01-02 | 2026-06-30 | confirmed | standard ticker; levels 5-27 |
| global_risk_long | MOVE Index | ICE BofA MOVE, US Treasury implied vol | bp | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker; plausible levels |
| global_risk_long | MXEF Index | MSCI Emerging Markets price index (USD) | index | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | MXWO Index | MSCI World price index (USD) | index | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | NDX Index | Nasdaq-100 price index | index | daily | 2007-01-03 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | RTY Index | Russell 2000 price index | index | daily | 2007-01-03 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | SPX Index | S&P 500 price index | index | daily | 2007-01-03 | 2026-06-30 | confirmed | standard ticker; ~1280 mid-2008, ~3231 end-2019 |
| global_risk_long | USGG10YR Index | US Treasury 10Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | USGG2YR Index | US Treasury 2Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| global_risk_long | USYC2Y10 Index | US 2s10s Treasury curve slope (10Y minus 2Y) | bp | daily | 2007-01-02 | 2026-06-30 | confirmed | equals (USGG10YR - USGG2YR) x 100 approximately |
| global_risk_long | VIX Index | CBOE VIX, S&P 500 30-day implied vol | vol points | daily | 2007-01-03 | 2026-06-30 | confirmed | standard ticker; levels 14-80 pre-evaluation, peaks 2008 and 2020 |
| global_risk_long | XAU Curncy | Gold spot | USD/oz | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker; ~925 mid-2008 |
| macro_market_proxies_long | BFCIUS Index | Bloomberg US Financial Conditions Index | std devs | daily | 2007-01-01 | 2026-06-29 | confirmed | standard ticker; deeply negative in 2008 |
| macro_market_proxies_long | CPI YOY Index | US CPI-U all items, year-over-year | % | monthly | 2007-01-31 | 2026-05-31 | confirmed | standard ticker; monthly, 5.0 for June 2008 |
| macro_market_proxies_long | CPURNSA Index | US CPI-U all items, not seasonally adjusted, index level | index (1982-84=100) | monthly | 2007-01-31 | 2026-05-31 | confirmed | standard ticker; 218.8 for June 2008 |
| macro_market_proxies_long | FEDL01 Index | US effective federal funds rate | % | daily | 2007-01-02 | 2026-06-29 | confirmed | standard ticker; 0.09 end-2012, 1.55 end-2019 |
| macro_market_proxies_long | GACGB10 Index | Australia govt 10Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GACGB2 Index | Australia govt 2Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GCAN10YR Index | Canada govt 10Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GCAN2YR Index | Canada govt 2Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GDBR10 Index | Germany govt 10Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GDBR2 Index | Germany govt 2Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GDP CUR$ Index | US nominal GDP, SAAR | USD bn | quarterly | 2007-03-31 | 2026-03-31 | confirmed | standard ticker; quarterly; ~14.9 tn in 2008 |
| macro_market_proxies_long | GJGB10 Index | Japan govt 10Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GJGB2 Index | Japan govt 2Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GUKG10 Index | UK govt 10Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | GUKG2 Index | UK govt 2Y generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker |
| macro_market_proxies_long | M2% YOY Index | US M2 money stock, year-over-year | % | monthly | 2007-01-31 | 2026-05-31 | likely | ticker name; monthly; plausible values |
| macro_market_proxies_long | SOFRRATE Index | Secured Overnight Financing Rate | % | daily | 2018-04-02 | 2026-06-29 | confirmed | standard ticker; starts 2018-04-02 (SOFR launch) |
| usd_riskfree_long | USGG3M Index | US Treasury 3M bill generic yield | % | daily | 2007-01-01 | 2026-06-30 | confirmed | standard ticker; 1.73 mid-2008, 0.04 end-2012 |

**Duplicates:** BCOM, CL1, CO1, HG1, USGG10YR, USGG2YR and XAU appear in both `global_risk_long` and `macro_market_proxies_long`. They are identical on every overlapping pre-evaluation day (maximum difference 0). The `global_risk_long` copy is kept.

**Publication lags (LOCKED, D0.9):**
| Series | Date stamp | Lag | First usable month-end for reference month $m$ |
|---|---|---|---|
| CPI YoY (`CPI YOY`), CPI NSA (`CPURNSA`) | calendar month-end of $m$ | 1 month | end of $m+1$ (BLS releases mid-month) |
| M2 YoY (`M2% YOY`) | calendar month-end of $m$ | 1 month | end of $m+1$ (Fed H.6 releases about 4 weeks after $m$) |
| Nominal GDP (`GDP CUR$`) | quarter-end | 2 months | two month-ends after the quarter-end (the advance estimate comes about 30 days after the quarter) |
| `FEDL01`, `SOFRRATE` | business day $t$ | 1 weekday | the value stored at $t$ is the rate for $t-1$ |

GDP is a single, latest vintage that includes revisions not known in real time. This is a limitation for any GDP-based feature. SOFR starts on 2018-04-02.

**Frozen benchmark indices (found in Stage 1, notebook 02).** `DBHVG10U` and `DBHVBUSI` stop changing on **2020-03-24**. Their level is identical on all 331 remaining pre-evaluation weekdays, up to 2021-06-30. Whether the indices were discontinued or the data feed stopped is unknown. Stage 1 uses their monthly returns only up to the return dated 2020-02-28. `FXCTEM8` is live throughout. The Stage 0 stale screen covered FX prices only. The Stage 7 screen should check whether the freeze continues into the evaluation period (an availability check).

## 6. Interest rates (`g10_interest_rates_long`, `g10_rates_gaps_long`, `em_interest_rates_long`, `em_onshore_rates_long`, `usd_riskfree_long`)

Rates are in % per year. In this stage they are used **only** for the CIP cross-check; forwards remain the carry source. The USD rate for CIP is USD LIBOR at the matching tenor, because it is the unsecured interbank rate that matches the local IBORs. The T-bill carries a safety and liquidity premium.

**Cessation:**
- USD LIBOR 1M and 3M end on 2024-09-30 (synthetic after 2023-06) and 12M on 2023-06-30.
- CHF LIBOR and the 1W and 12M tenors of GBP, JPY and USD LIBOR end at end-2021, as do the EONIA-based EUR OIS series (`EUSWE*`).
- JPY LIBOR 1M and 3M end at end-2022. GBP LIBOR 1M ends 2023-03 and 3M ends 2024-03.
- CDOR 12M ends 2021-05; CDOR 1M and 3M end 2024-06.
- PHIREF (`PREF1MO`, `PREF3MO`) ends 2023-06.
- Early EM stops: `CLTN30DS` (2010), `BCCDIO` (2015), `BCSWAPD` (2016), `IDBIRATE` (2016).

The `ceased_before_sample_end` flag marks any series whose last date is before 2026-06-30.

| ticker | currency | rate_type | tenor | identification | confidence | source_file | first_date | last_date | ceased_before_sample_end |
|---|---|---|---|---|---|---|---|---|---|
| ADBB12M Curncy | AUD | IBOR | 12M | AUD bank bill rate 12M | likely | g10_interest_rates_long | 2007-01-31 | 2026-06-30 | False |
| ADBB1M Curncy | AUD | IBOR | 1M | AUD bank bill rate (BBSW) 1M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| ADBB3M Curncy | AUD | IBOR | 3M | AUD bank bill rate (BBSW) 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| ADSO1Z Curncy | AUD | OIS | 1W | AUD OIS 1W | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| ADSOA Curncy | AUD | OIS | 1M | AUD OIS 1M | likely | g10_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| ADSOC Curncy | AUD | OIS | 3M | AUD OIS 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| ADSOF Curncy | AUD | OIS | 6M | AUD OIS 6M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| ADDR1Z Curncy | AUD | deposit | 1W | AUD deposit rate 1W | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| BCCDIO Curncy | BRL | overnight | ON | Brazil CDI overnight rate | likely | em_interest_rates_long | 2007-01-02 | 2015-12-15 | True |
| BZSTSETA Index | BRL | policy | ON | Brazil Selic target rate | confirmed | em_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| BCSWAPD Curncy | BRL | swap | unknown | Brazil pre-DI swap rate (tenor unknown) | unknown | em_interest_rates_long | 2009-09-30 | 2016-02-22 | True |
| CDOR01 Index | CAD | IBOR | 1M | CAD CDOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2024-06-28 | True |
| CDOR03 Index | CAD | IBOR | 3M | CAD CDOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2024-06-28 | True |
| CDOR12 Index | CAD | IBOR | 12M | CAD CDOR 12M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-05-14 | True |
| CDSO1Z Curncy | CAD | OIS | 1W | CAD OIS (CORRA) 1W | likely | g10_interest_rates_long | 2007-10-02 | 2026-06-30 | False |
| CDSOA Curncy | CAD | OIS | 1M | CAD OIS (CORRA) 1M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| CDSOC Curncy | CAD | OIS | 3M | CAD OIS (CORRA) 3M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| CDSOF Curncy | CAD | OIS | 6M | CAD OIS (CORRA) 6M | likely | g10_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| SF0001M Index | CHF | IBOR | 1M | CHF LIBOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| SF0001W Index | CHF | IBOR | 1W | CHF LIBOR 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| SF0003M Index | CHF | IBOR | 3M | CHF LIBOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| SF0012M Index | CHF | IBOR | 12M | CHF LIBOR 12M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| SFSNTA Curncy | CHF | OIS | 1M | CHF SARON OIS 1M | likely | g10_interest_rates_long | 2017-08-02 | 2026-06-30 | False |
| SFSNTC Curncy | CHF | OIS | 3M | CHF OIS 3M (TOIS/SARON) | likely | g10_interest_rates_long | 2009-09-22 | 2026-06-30 | False |
| SFSNTF Curncy | CHF | OIS | 6M | CHF OIS 6M (TOIS/SARON) | likely | g10_interest_rates_long | 2009-09-22 | 2026-06-30 | False |
| CLTN30DS Curncy | CLP | local money market | 1M | Chile 30-day rate, quoted per month (best guess) | unknown | em_interest_rates_long | 2007-01-02 | 2010-05-14 | True |
| CHSWP1 Index | CLP | swap | 1Y | Chile camara (OIS) swap 1Y | likely | em_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| CHSWPC Index | CLP | swap | 3M | Chile camara (OIS) swap 3M | likely | em_interest_rates_long | 2007-01-04 | 2026-06-30 | False |
| SHIF1M Index | CNY | IBOR | 1M | China SHIBOR 1M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| SHIF3M Index | CNY | IBOR | 3M | China SHIBOR 3M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| DTF RATE Index | COP | deposit | 3M | Colombia DTF 90-day deposit rate | likely | em_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| COMM1YR Index | COP | local money market | 1Y | Colombia 1Y rate (best guess) | unknown | em_interest_rates_long | 2007-01-02 | 2026-06-24 | True |
| CORRRMIN Index | COP | policy | ON | Colombia central bank minimum repo (policy) rate | confirmed | em_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| CIBO01M Index | DKK | IBOR | 1M | DKK CIBOR 1M | confirmed | g10_rates_gaps_long | 2007-01-01 | 2026-06-30 | False |
| CIBO03M Index | DKK | IBOR | 3M | DKK CIBOR 3M | confirmed | g10_rates_gaps_long | 2007-01-01 | 2026-06-30 | False |
| EUR001M Index | EUR | IBOR | 1M | EURIBOR 1M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| EUR001W Index | EUR | IBOR | 1W | EURIBOR 1W | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| EUR003M Index | EUR | IBOR | 3M | EURIBOR 3M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| EUR012M Index | EUR | IBOR | 12M | EURIBOR 12M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| EESWEA Curncy | EUR | OIS | 1M | EUR ESTR OIS 1M (pre-2019 history likely EONIA-based) | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| EESWEC Curncy | EUR | OIS | 3M | EUR ESTR OIS 3M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| EESWEF Curncy | EUR | OIS | 6M | EUR ESTR OIS 6M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| EUSWE1Z Curncy | EUR | OIS | 1W | EUR EONIA OIS 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| EUSWEA Curncy | EUR | OIS | 1M | EUR EONIA OIS 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| EUSWEC Curncy | EUR | OIS | 3M | EUR EONIA OIS 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| BP0001M Index | GBP | IBOR | 1M | GBP LIBOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2023-03-31 | True |
| BP0001W Index | GBP | IBOR | 1W | GBP LIBOR 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| BP0003M Index | GBP | IBOR | 3M | GBP LIBOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2024-03-28 | True |
| BP0012M Index | GBP | IBOR | 12M | GBP LIBOR 12M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| BPSWS1Z Curncy | GBP | OIS | 1W | GBP SONIA OIS 1W | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| BPSWSA Curncy | GBP | OIS | 1M | GBP SONIA OIS 1M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| BPSWSC Curncy | GBP | OIS | 3M | GBP SONIA OIS 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| BPSWSF Curncy | GBP | OIS | 6M | GBP SONIA OIS 6M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| HIHD01M Index | HKD | IBOR | 1M | HKD HIBOR 1M | confirmed | g10_rates_gaps_long | 2007-01-01 | 2026-06-30 | False |
| HIHD03M Index | HKD | IBOR | 3M | HKD HIBOR 3M | confirmed | g10_rates_gaps_long | 2007-01-01 | 2026-06-30 | False |
| HDDRA Curncy | HKD | deposit | 1M | HKD deposit rate 1M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| HDDRC Curncy | HKD | deposit | 3M | HKD deposit rate 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| HDDRF Curncy | HKD | deposit | 6M | HKD deposit rate 6M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| BUBOR01M Index | HUF | IBOR | 1M | Hungary BUBOR 1M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| BUBOR03M Index | HUF | IBOR | 3M | Hungary BUBOR 3M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| JIIN1M Index | IDR | IBOR | 1M | Indonesia JIBOR 1M | likely | em_interest_rates_long | 2007-01-02 | 2025-12-31 | True |
| IDRE1MO Index | IDR | local money market | 1M | Indonesia 1M rate (best guess: IDR 1M reference rate) | unknown | em_interest_rates_long | 2012-04-02 | 2026-06-30 | False |
| IDBIRATE Index | IDR | policy | ON | Bank Indonesia BI Rate | confirmed | em_interest_rates_long | 2007-01-04 | 2016-07-21 | True |
| IHSWOOA Curncy | IDR | swap | unknown | IDR swap or OIS (best guess) | unknown | em_interest_rates_long | 2007-01-24 | 2026-06-30 | False |
| TELBOR01M Index | ILS | IBOR | 1M | Israel TELBOR 1M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| TELBOR03M Index | ILS | IBOR | 3M | Israel TELBOR 3M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| IRSWOA Curncy | INR | OIS | 1M | INR OIS (MIBOR) 1M | likely | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| IRSWOC Curncy | INR | OIS | 3M | INR OIS (MIBOR) 3M | likely | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| GIND3M Index | INR | T-bill | 3M | India 3M T-bill yield | likely | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| NSERO Index | INR | overnight | ON | India NSE overnight MIBOR | likely | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| JY0001M Index | JPY | IBOR | 1M | JPY LIBOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2022-12-30 | True |
| JY0001W Index | JPY | IBOR | 1W | JPY LIBOR 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| JY0003M Index | JPY | IBOR | 3M | JPY LIBOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2022-12-30 | True |
| JY0012M Index | JPY | IBOR | 12M | JPY LIBOR 12M | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| JYSO1Z Curncy | JPY | OIS | 1W | JPY OIS (TONA) 1W | likely | g10_interest_rates_long | 2007-05-02 | 2026-06-30 | False |
| JYSOA Curncy | JPY | OIS | 1M | JPY OIS (TONA) 1M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| JYSOC Curncy | JPY | OIS | 3M | JPY OIS (TONA) 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| JYSOF Curncy | JPY | OIS | 6M | JPY OIS (TONA) 6M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| KRBO1M Index | KRW | IBOR | 1M | Korea KORIBOR 1M | likely | em_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| KWCDC Index | KRW | local money market | 3M | Korea 91-day CD rate | likely | em_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| KOCRD Index | KRW | overnight | ON | Korea overnight call rate | likely | em_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| KWSWO1 Index | KRW | swap | 1Y | KRW interest rate swap 1Y | likely | em_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| MXIBTIIE Index | MXN | IBOR | 1M | Mexico TIIE 28-day interbank rate | confirmed | em_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| MXONBR Index | MXN | policy | ON | Banxico overnight target rate | confirmed | em_interest_rates_long | 2008-01-18 | 2026-06-30 | False |
| MPSW1A Index | MXN | swap | unknown | Mexico TIIE swap, short tenor (best guess) | unknown | em_interest_rates_long | 2009-09-30 | 2024-12-31 | True |
| MPSWC Index | MXN | swap | 3M | Mexico TIIE swap 3M (best guess) | unknown | em_interest_rates_long | 2009-09-30 | 2024-12-31 | True |
| KLIB1M Index | MYR | IBOR | 1M | Malaysia KLIBOR 1M | likely | em_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| KLIB3M Index | MYR | IBOR | 3M | Malaysia KLIBOR 3M | likely | em_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| MRSWQO1 Index | MYR | swap | 1Y | MYR interest rate swap 1Y | likely | em_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| NIBOR1M Index | NOK | IBOR | 1M | NOK NIBOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| NIBOR1W Index | NOK | IBOR | 1W | NOK NIBOR 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| NIBOR3M Index | NOK | IBOR | 3M | NOK NIBOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| NDBB12M Curncy | NZD | IBOR | 12M | NZD bank bill 12M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| NDBB1M Curncy | NZD | IBOR | 1M | NZD bank bill 1M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| NDBB3M Curncy | NZD | IBOR | 3M | NZD bank bill 3M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| NDSO1Z Curncy | NZD | OIS | 1W | NZD OIS 1W | likely | g10_interest_rates_long | 2007-10-12 | 2026-06-30 | False |
| NDSOA Curncy | NZD | OIS | 1M | NZD OIS 1M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| NDSOC Curncy | NZD | OIS | 3M | NZD OIS 3M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| NDSOF Curncy | NZD | OIS | 6M | NZD OIS 6M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| PRRRONUS Index | PEN | policy | ON | Peru BCRP reference (policy) rate | confirmed | em_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| PREF1MO Index | PHP | FX-implied | 1M | Philippines PHIREF 1M (FX-implied interbank reference rate) | likely | em_interest_rates_long | 2007-01-02 | 2023-06-30 | True |
| PREF3MO Index | PHP | FX-implied | 3M | Philippines PHIREF 3M | likely | em_interest_rates_long | 2007-01-02 | 2023-06-30 | True |
| PPSWO1 Index | PHP | swap | 1Y | PHP interest rate swap 1Y | likely | em_interest_rates_long | 2011-05-04 | 2023-06-30 | True |
| WIBR1M Index | PLN | IBOR | 1M | Poland WIBOR 1M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| WIBR3M Index | PLN | IBOR | 3M | Poland WIBOR 3M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| STIB1M Index | SEK | IBOR | 1M | SEK STIBOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| STIB1W Index | SEK | IBOR | 1W | SEK STIBOR 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| STIB3M Index | SEK | IBOR | 3M | SEK STIBOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2026-06-29 | True |
| SKSWTN1Z Curncy | SEK | OIS | 1W | SEK STINA (tom-next) OIS 1W | likely | g10_interest_rates_long | 2008-09-15 | 2026-06-30 | False |
| SKSWTNA Curncy | SEK | OIS | 1M | SEK STINA OIS 1M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| SKSWTNC Curncy | SEK | OIS | 3M | SEK STINA OIS 3M | likely | g10_interest_rates_long | 2007-01-03 | 2026-06-30 | False |
| SKSWTNF Curncy | SEK | OIS | 6M | SEK STINA OIS 6M | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| SDSOAA Curncy | SGD | OIS | 1M | SGD SORA OIS 1M (best guess) | unknown | g10_interest_rates_long | 2020-05-07 | 2026-06-30 | False |
| SDSOAC Curncy | SGD | OIS | 3M | SGD SORA OIS 3M (best guess) | unknown | g10_interest_rates_long | 2020-05-07 | 2026-06-30 | False |
| SDSOAF Curncy | SGD | OIS | 6M | SGD SORA OIS 6M (best guess) | unknown | g10_interest_rates_long | 2020-05-07 | 2026-06-30 | False |
| THFX1M Index | THB | FX-implied | 1M | Thailand THBFIX 1M (FX-swap-implied rate) | likely | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| THFX3M Index | THB | FX-implied | 3M | Thailand THBFIX 3M | likely | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| TRLIB1M Index | TRY | IBOR | 1M | Turkey TRLIBOR 1M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| TRLIB3M Index | TRY | IBOR | 3M | Turkey TRLIBOR 3M | confirmed | em_onshore_rates_long | 2007-01-01 | 2026-06-30 | False |
| US0001M Index | USD | IBOR | 1M | USD LIBOR 1M | confirmed | g10_interest_rates_long | 2007-01-02 | 2024-09-30 | True |
| US0001W Index | USD | IBOR | 1W | USD LIBOR 1W | confirmed | g10_interest_rates_long | 2007-01-02 | 2021-12-31 | True |
| US0003M Index | USD | IBOR | 3M | USD LIBOR 3M | confirmed | g10_interest_rates_long | 2007-01-02 | 2024-09-30 | True |
| US0012M Index | USD | IBOR | 12M | USD LIBOR 12M | confirmed | g10_interest_rates_long | 2007-01-02 | 2023-06-30 | True |
| USOSFRA Curncy | USD | OIS | 1M | USD SOFR OIS 1M (pre-2018 history is a backfill) | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| USOSFRC Curncy | USD | OIS | 3M | USD SOFR OIS 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| USOSFRF Curncy | USD | OIS | 6M | USD SOFR OIS 6M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| USSO1Z Curncy | USD | OIS | 1W | USD OIS (fed funds) 1W | likely | g10_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| USSOA Curncy | USD | OIS | 1M | USD OIS (fed funds) 1M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| USSOC Curncy | USD | OIS | 3M | USD OIS (fed funds) 3M | likely | g10_interest_rates_long | 2007-01-01 | 2026-06-30 | False |
| USGG3M Index | USD | T-bill | 3M | US Treasury 3M bill generic yield | confirmed | usd_riskfree_long | 2007-01-01 | 2026-06-30 | False |
| JIBA12M Index | ZAR | IBOR | 12M | South Africa JIBAR 12M | confirmed | em_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| JIBA1M Index | ZAR | IBOR | 1M | South Africa JIBAR 1M | confirmed | em_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| JIBA3M Index | ZAR | IBOR | 3M | South Africa JIBAR 3M | confirmed | em_interest_rates_long | 2007-01-02 | 2026-06-30 | False |
| PRBOPRB1 Index | unknown (PHP or PEN) | local money market | 1M | Unknown Philippine or Peruvian 1M rate | unknown | em_interest_rates_long | 2007-01-02 | 2021-07-15 | True |
| PRBOPRB3 Index | unknown (PHP or PEN) | local money market | 3M | Unknown Philippine or Peruvian 3M rate | unknown | em_interest_rates_long | 2007-01-02 | 2021-07-15 | True |
| PRBOPRBI Index | unknown (PHP or PEN) | local money market | ON | Unknown Philippine or Peruvian overnight/interbank rate | unknown | em_interest_rates_long | 2007-01-02 | 2021-07-15 | True |

`unknown (PHP or PEN)`: `PRBOPRB1`, `PRBOPRB3` and `PRBOPRBI` (levels 4.1 to 7.1, ending 2021-07-15) match neither the BSP nor the BCRP policy rate. They are not used.

## 7. Processed panels (`data/processed/`, local only, full sample to 2026-06-30)

Always load processed panels with `src.data.load_processed(name)`. It drops every date after **2021-06-30** unless `include_evaluation=True` (Stage 7 only).

### `fx_daily.parquet` (792,544 rows)
| Column | Type | Meaning |
|---|---|---|
| `date` | datetime | trading day (Mon-Fri) |
| `currency` | str | ISO code; `PHP_PPN` is the reference-only second PHP forward family (forwards only) |
| `instrument` | str | `SPOT`, `FWD_1W` (G10 file only), `FWD_1M`, `FWD_3M`, `FWD_6M`, `FWD_12M` (outright forwards) |
| `bid`, `mid`, `ask` | float | USD per foreign; mid = (bid+ask)/2 built in the raw quote direction; bid/ask swapped on inversion; missing where the source had no bid/ask or the quote was crossed |
| `last` | float | PX_LAST converted to USD per foreign (forward: spot last + points last / scale, then converted) |
| `bid_ask_crossed` | bool | True where the raw bid > ask; bid and ask set to missing on those rows |

CNY has `SPOT` only. CNH starts on 2010-08-23.

### `fx_month_end.parquet` (37,459 rows)
Columns: `date` (month-end = last weekday of the month), `currency`, `instrument`, `bid`, `mid`, `ask`, `last`, `source_date` (the trading day the values come from; missing if the month is missing), `is_fallback` (True if `source_date` is before `date`). There is one row per currency, instrument and month. All instruments of a currency share one source date, which is chosen on PX_LAST availability of spot and the 1M forward. **Note:** `mid` can be missing while `last` exists, for example ZAR FWD_1M from 2007-09 to 2008-06. Pre-evaluation, 173 currency-months use a fallback and 36 are missing (23 of them PHP_PPN). See `outputs/tables/month_end_fallbacks.csv`.

### `options_daily.parquet` (603,250 rows)
| Column | Meaning |
|---|---|
| `date`, `currency`, `tenor` | tenor in `1W`, `1M`, `3M`, `6M`, `1Y` |
| `atm_vol` | ATM implied vol, vol points |
| `rr25_aligned`, `rr10_aligned` | risk reversals aligned to "higher = more expensive protection against foreign depreciation" |
| `bf25`, `bf10` | butterflies, vol points |
| `rr25_raw`, `rr10_raw` | raw Bloomberg RR (base call minus base put), for traceability |
| `option_pattern` | `XXXUSD` or `USDXXX` |

### `macro_daily.parquet` (5,087 weekdays; `date` + 37 columns)

| column | ticker | meaning | units | timing |
|---|---|---|---|---|
| vix | VIX Index | CBOE VIX, S&P 500 30-day implied vol | vol points | same-day close |
| move | MOVE Index | ICE BofA MOVE, US Treasury implied vol | bp | same-day close |
| jpm_fx_vol_global | JPMVXYGL Index | JPMorgan Global FX Volatility Index | vol points | same-day close |
| jpm_fx_vol_g7 | JPMVXYG7 Index | JPMorgan G7 FX Volatility Index | vol points | same-day close |
| jpm_fx_vol_em | JPMVXYEM Index | JPMorgan EM FX Volatility Index | vol points | same-day close |
| dxy | DXY Curncy | US Dollar Index (ICE) | index | same-day close |
| spx | SPX Index | S&P 500 price index | index | same-day close |
| ndx | NDX Index | Nasdaq-100 price index | index | same-day close |
| rty | RTY Index | Russell 2000 price index | index | same-day close |
| msci_world | MXWO Index | MSCI World price index (USD) | index | same-day close |
| msci_em | MXEF Index | MSCI Emerging Markets price index (USD) | index | same-day close |
| bcom | BCOM Index | Bloomberg Commodity Index | index | same-day close |
| wti_front | CL1 Comdty | WTI crude oil front-month future | USD/bbl | same-day close |
| brent_front | CO1 Comdty | Brent crude oil front-month future | USD/bbl | same-day close |
| copper_front | HG1 Comdty | COMEX copper front-month future | USc/lb | same-day close |
| gold_spot | XAU Curncy | Gold spot | USD/oz | same-day close |
| ust_2y | USGG2YR Index | US Treasury 2Y generic yield | % | same-day close |
| ust_10y | USGG10YR Index | US Treasury 10Y generic yield | % | same-day close |
| ust_2s10s_bp | USYC2Y10 Index | US 2s10s Treasury curve slope (10Y minus 2Y) | bp | same-day close |
| us_fci | BFCIUS Index | Bloomberg US Financial Conditions Index | std devs | same-day close |
| fed_funds_effective_lag1 | FEDL01 Index | US effective federal funds rate | % | lagged 1 weekday (published next morning) |
| sofr_lag1 | SOFRRATE Index | Secured Overnight Financing Rate | % | lagged 1 weekday (published next morning) |
| au_2y | GACGB2 Index | Australia govt 2Y generic yield | % | same-day close |
| au_10y | GACGB10 Index | Australia govt 10Y generic yield | % | same-day close |
| ca_2y | GCAN2YR Index | Canada govt 2Y generic yield | % | same-day close |
| ca_10y | GCAN10YR Index | Canada govt 10Y generic yield | % | same-day close |
| de_2y | GDBR2 Index | Germany govt 2Y generic yield | % | same-day close |
| de_10y | GDBR10 Index | Germany govt 10Y generic yield | % | same-day close |
| jp_2y | GJGB2 Index | Japan govt 2Y generic yield | % | same-day close |
| jp_10y | GJGB10 Index | Japan govt 10Y generic yield | % | same-day close |
| uk_2y | GUKG2 Index | UK govt 2Y generic yield | % | same-day close |
| uk_10y | GUKG10 Index | UK govt 10Y generic yield | % | same-day close |
| embi_global_spread_bp | JPEIGLSP Index | JPMorgan EMBI Global sovereign spread | bp | same-day close |
| ust_3m_bill | USGG3M Index | US Treasury 3M bill generic yield | % | same-day close |
| bench_db_g10_harvest | DBHVG10U Index | Deutsche Bank G10 Currency Future Harvest Index (USD, excess return) | index | same-day close |
| bench_db_balanced_harvest | DBHVBUSI Index | Deutsche Bank Currency Harvest Balanced Index (USD; G10 + EM) | index | same-day close |
| bench_bbg_em8_carry | FXCTEM8 Index | Bloomberg FX Carry Trade Index, 8 EM currencies funded in USD | index | same-day close |

### `macro_monthly.parquet` (234 month-ends, 2007-01 to 2026-06; `date` + 45 columns)
- All 37 daily columns at month-end. The same month-end rule as FX is applied separately per series: last weekday, with a backward fallback of up to 3 weekdays.
- Four lagged low-frequency series, each with a `_ref_period` column giving the reference period end that the value measures:
  - `us_cpi_yoy` (%, lag 1)
  - `us_cpi_nsa_index` (index 1982-84 = 100, lag 1)
  - `us_m2_yoy` (%, lag 1)
  - `us_nominal_gdp_saar_bn` (USD bn SAAR, lag 2 months after quarter-end)

### `rates_daily.parquet` (607,165 rows)
Columns:
- `date`, `ticker`, `value` (% per year);
- `currency` (ISO code, or `unknown (PHP or PEN)`);
- `rate_type`: IBOR, OIS, deposit, T-bill, overnight, policy, local money market, swap, FX-implied;
- `tenor`: ON, 1W, 1M, 3M, 6M, 12M, 1Y, or unknown;
- `source_file`.

Weekend rows are dropped. Per-series metadata (description, dates, cessation) is in `outputs/tables/series_master.csv`.

## 8. Universe membership (`outputs/tables/currency_metadata.csv`; decisions D0.5 and D0.11)

One row per panel currency code (31 rows, including the reference-only `PHP_PPN`). Stage 1 builds its universes from this table.

| Column | Meaning |
|---|---|
| `currency` | panel currency code |
| `file_of_origin` | raw FX file |
| `group` | `G10`, `EM` or `excluded` (LOCKED, D0.5). Called `proposed_group` until Revision 2. |
| `raw_spot_quote_direction` | `USD_PER_FOREIGN` or `FOREIGN_PER_USD` as delivered |
| `forward_type`, `forward_family`, `forward_tickers`, `point_scale`, `forward_verdict` | forward facts (D0.7) |
| `option_ticker_direction`, `option_coverage_atm_1m` | option pattern and 1M ATM vol date range |
| `in_options_universe` | True for the 21 options-universe currencies |
| `regime_flags` | pegs, managed bands, capital controls, onshore/offshore splits, known episodes |
| `first_forward_date` | first date with both spot and a 1M forward |
| `inclusion_rule`, `reason` | the rule in words and why (`inclusion_rule` was called `proposed_inclusion_rule` until Revision 2) |
| **`include_from`** | first eligible month-end for the FX universes (Revision 1). 2007-01-31 for most currencies (first month-end with spot and 1M forward PX_LAST under the month-end rule), **CNH 2010-08-31**, **THB 2009-07-31** ($T_{\text{THB}}$, D0.11 revised in Revision 2). Empty for excluded currencies. |
| **`include_to`** | last eligible month-end; empty means open (no currency has an end date under the LOCKED rules) |
| **`options_from`** | first eligible month-end for the options universe: the later of `include_from` and the first month-end with a 1M ATM vol (CNH 2011-02-28, THB 2009-07-31, others 2007-01-31). Empty if not in the options universe. |
| **`robustness_checks`** | Stage 1 robustness checks: MYR "drop from 2016-11-30", PEN "drop entirely", CHF "exclude 2011-09 to 2015-01"; THB "diagnostic only: start at 2008-05-30 (original D0.11 rule; includes inconsistent months, not tradable)" |

A currency is in a universe at month-end $t$ if `include_from` ≤ $t$ and (`include_to` is empty or $t$ ≤ `include_to`).

**THB start date (LOCKED, D0.11, revised in Revision 2): 2009-07-31.** THB is excluded from all strategy universes (EM, combined, options) before 2009-07-31; its data stay in the processed panels.
- The 3M forward-implied differential diverged from the onshore THBFIX-implied one by 2.7 to 10.3 pp per month (monthly median absolute gap $G_m$) during the 2007 capital controls, collapsed to 0.19 to 0.85 pp in 2008-03 to 2008-05, reopened at 1.1 to 4.0 pp from 2008-06 to 2009-04, and stayed below 0.65 pp from 2009-05 (`outputs/tables/thb_gap_monthly.csv`).
- THB's two approved class-A episodes are 2007-01 to 2008-02 and 2008-09 to 2009-04 (`outputs/tables/cip_gap_episodes.csv`, column `theo_decision`). The start date is the first month-end on or after 2008-04-30, after the last class-A episode, with $G$ below 1.0 pp in that month and the two before: $G$ = 0.55, 0.43 and 0.27 pp in 2009-05, 2009-06 and 2009-07.
- The original Revision 1 rule gave 2008-05-30. It is kept only as a **diagnostic** sensitivity check (`robustness_checks`); it includes months with inconsistent THB data and is not a tradable alternative.

**CIP gap episodes (`outputs/tables/cip_gap_episodes.csv`, D0.12).** Columns: `currency`, `start`, `end`, `n_months`, `peak_abs_d_pp`, `peak_sign`, `local_rate`, `likely_cause`, `proposed_class` (A, B or C), `class_reason`, and `theo_decision` (Revision 2: "approved class A; excluded (D0.11)", "approved class A; excluded (D0.11, revised)", "kept (class B)" or "kept (class C)"). `thb_gap_monthly.csv` has the column `after_last_class_A` (True for months after THB's last approved class-A episode, 2009-04).

## 9. Stage 1 panels and tables (notebooks 02 and 03)

### 9.1 Processed currency-level panels (`data/processed/`, local only)

These are close to the raw prices, so they stay local [P1.14]. Each has a `date` column, so `load_processed()` applies its guard. All are built on pre-evaluation data only, because notebooks 02 and 03 load their inputs with the default guard.

**`carry_month_end.parquet`**: one row per currency and month-end with a valid carry (27 strategy currencies).
- **Dating:** `date` is the **formation month-end $t$** (D1.12).

| Column | Meaning |
|---|---|
| `date` | formation month-end $t$ (last weekday of the month, D0.6) |
| `currency` | ISO code (G10 and EM only; excluded currencies are not included) |
| `spot`, `fwd_1m` | month-end spot and 1M outright forward, USD per foreign, D1.4 price (mid, or PX_LAST where mid is missing) |
| `carry` | $c_{i,t} = \log S_{i,t} - \log F_{i,t}$; $12c$ ≈ annualized rate differential versus USD |
| `spot_is_last`, `fwd_1m_is_last` | True where PX_LAST replaced a missing mid [P1.1] |
| `source_date` | D0.6 source date (equal to `date` unless a fallback was used) |

**`currency_returns_monthly.parquet`**: one row per currency and month with a return.
- **Dating:** `date` is the **realization month-end $t+1$** (D1.12). The February 2015 return is dated 2015-02-27.

| Column | Meaning |
|---|---|
| `date` | realization month-end $t+1$ |
| `formation_date` | formation month-end $t$ (the previous date in the month-end calendar) |
| `currency` | ISO code |
| `log_return` | $r_{i,t+1} = \log S_{i,t+1} - \log F_{i,t}$, the log excess return of a long 1M forward |
| `early_exit` | True if the D1.7 exit rule applied (no month-end price at $t+1$; closed at the latest daily price in $(t, t+1]$) |
| `exit_date` | the day of the exit price (missing if not an early exit) |

**`currency_returns_daily.parquet`**: one row per currency and weekday from the first holding month after the currency's first valid carry.
- **Dating:** `date` is the **day the return is realized**.

| Column | Meaning |
|---|---|
| `date` | weekday of realization |
| `currency` | ISO code |
| `formation_date` | month-end $t$ whose carry accrues on this day ($t$ < `date` ≤ $t+1$) |
| `n_weekdays` | $N_{t+1}$, number of weekdays in $(t, t+1]$ |
| `spot_return` | $\Delta\log S$ from the D1.4 daily price, forward-filled across missing days (0 on a filled day) |
| `carry_accrual` | $c_{i,t}/N_{t+1}$, or 0 if the carry at $t$ is missing |
| `daily_return` | `spot_return` + `carry_accrual` (D1.5) |
| `price_filled` | True if the day's spot was forward-filled |
| `accrual_available` | False if the carry at $t$ is missing (the currency sat out that month) |

The daily returns of a holding month add up exactly to the monthly return, except in 69 currency-months where the D0.6 month-end used a fallback source date (`outputs/tables/daily_identity_check.csv`).

### 9.2 Portfolio-level tables (`outputs/tables/`)

Date-column convention [P1.14]:
- weights and scales carry **`formation_date`** ($t$);
- returns carry **`realization_date`** ($t+1$).

| Table | Content |
|---|---|
| `baseline_weights.csv` | `formation_date`, `universe`, `variant` (`unscaled`), `currency`, `leg`, `weight` (±1/k); includes the end-June 2021 weights (not paired with a return) |
| `vol_target_weights.csv` | same columns; `weight` = $s_t w_{i,t}$ (`variant` = `vol_targeted_sample63_cap2`) |
| `baseline_returns_monthly.csv` | `realization_date`, one column per universe (`{U}_unscaled`), gross |
| `vol_target_returns_monthly.csv` | `realization_date`, `{U}_vol_targeted`, gross, from 2007-05-31 |
| `vol_forecasts.csv` | `formation_date`, `universe`, `method` (`sample63_cap2`, `sample63_nocap`, `ewma094_cap2`), `sigma_hat`, `scale`, `cap_binding`, `short_history` |
| `baseline_performance.csv`, `vol_target_performance.csv` | metrics per universe × period (P1.3); the vol-target table is on the common sample (returns from 2007-05) |
| `stage1_variant_metrics.csv` | full metrics per variant ID (`S1-001` to `S1-050`) and period |
| `universe_sizes.csv`, `portfolio_composition.csv`, `stress_episodes.csv`, `vol_target_stress_episodes.csv`, `benchmark_comparison.csv`, `k_grid_discovery.csv`, `robustness_checks.csv`, `vol_target_robustness_checks.csv`, `ewma_discovery.csv`, `vol_forecast_vs_realized.csv` (+ `_monthly`), `daily_identity_check.csv`, `daily_identity_mismatches.csv`, `krw_thin_months.csv`, `zero_spread_counts.csv` | see `docs/artifact_registry.md` |

## 10. Stage 2 panels and tables (notebook 04)

The first Stage 2 run stopped after the D2.4 zero-spread diagnosis (Step 3), because ILS forward points failed the LOCKED 80% rule. Theo decided on 2026-12-19 to treat the ILS zero points spreads as missing quotes, and the rerun completed Steps 4 to 13. All value-based content is pre-evaluation (to 2021-06-30).

**Half-spread definitions [P2.2]** (all log half-spreads, the same in the raw and converted quote direction):
- spot $h^S = \tfrac12(\log S^{\text{ask}} - \log S^{\text{bid}})$; 1M outright forward $h^F = \tfrac12(\log F^{\text{ask}} - \log F^{\text{bid}})$; forward-point component $h^P = h^F - h^S$;
- raw points spread $\Delta P = (F^{\text{ask}}_{\text{raw}} - F^{\text{bid}}_{\text{raw}}) - (S^{\text{ask}}_{\text{raw}} - S^{\text{bid}}_{\text{raw}})$ = (points ask − points bid) / scale, in the ticker's own quote direction;
- zero points spread: $|\Delta P| \le 10^{-9}\cdot S^{\text{mid}}_{\text{raw}}$; negative (impossible) points spread: $\Delta P < -10^{-9}\cdot S^{\text{mid}}_{\text{raw}}$, treated as a missing points quote; zero spot spread: bid = ask exactly;
- missing quotes: bid or ask missing, including the Stage 0 crossed quotes and ZAR 1M in 2007-09 to 2008-06.

| Table | Content | Date convention |
|---|---|---|
| `quoted_spread_counts.csv` | per currency: pre-evaluation weekday rows, observed, zero, missing and crossed spot quotes; observed, zero, negative, missing and positive points quotes | counts only (no dates) |
| `zero_spread_diagnosis.csv` | per currency × component (`spot`, `points`): `zero_spread_days`; `share_` of days in each D2.4 category (`holiday`, `repeated_quote`, `stale_run`, `bid_ask_last_equal`, `isolated`) and in at least one (`share_any_category`); `only_` = days caught by that category alone; `share_any_excluding_bid_ask_last_equal` (information only); `verdict` under the 80% rule | summary (pre-evaluation) |
| `zero_spread_diagnosis_days.csv` | one row per zero-spread day: `currency`, `component`, `date`, the five category flags and `any_category`; no quote values | `date` = day of the quote |
| `spread_replacements.csv` | counts of replaced and unresolved days per `currency`, `component`, `status`, `replacement_reason`, `window_used` | counts only |
| `half_spreads_monthly_by_group.csv` | per `month_end`, `group` (G10; EM members at that month-end), `component` (`spot`, `forward`): `n_currencies`, cross-sectional `mean_bp` and `median_bp` of each currency's monthly average daily effective half-spread | `month_end` = last weekday of the month the average covers |
| `half_spreads_by_currency.csv` | per currency: `group`, `forward_type`, median effective half-spread (bp) of `spot`, `points`, `forward` on discovery (from `include_from`) and validation | summary |
| `spread_break_2016.csv` | per currency × component: median quoted half-spread (zeros excluded) 365 days before and after 2016-09-21, and their ratio (Step 5b diagnostic) | summary |
| `cost_breakeven.csv` | per universe × variant × period: annualized gross return and D2.1 1x cost, `breakeven_multiplier` $m^*$ (NaN with `breakeven_note` "n/a (gross mean <= 0)"), actual and break-even round-trip cost per unit of gross notional per month (bp), Sharpe and annualized return at 0.5x, 1x, 2x | periods by realization date |
| `cost_by_currency.csv` | per universe × variant × period × currency: `total_cost`, `share_of_cost`, `ann_cost_contribution` (D2.1, 1x) | periods by realization date |
| `cost_by_component.csv` | per universe × variant × period: D2.1 cost split into opening spot ($|w|h^S_t$), opening points ($|w|h^P_t$) and closing spot ($|w|h^S_{t+1}$), their shares, the share of positions using a replaced spread and the share of cost from them | periods by realization date |
| `fixed_cost_levels.csv` | per currency: `include_from`, fixed $\bar h^S$ and $\bar h^F$ (median effective half-spread from `include_from` to 2018-06-29, in log units and bp), `round_trip_bp` (D2.5) | discovery statistic |
| `net_stress_episodes.csv` | per universe × variant × scenario (`gross`, `d21_1x`, `d22_1x`, `d25_1x`) × D1.10 episode: `n_months`, `cumulative`, `worst_month`, `worst_month_date`, `max_drawdown` | episodes by realization month |
| `net_returns_monthly.csv` | long: `realization_date`, `universe`, `variant` (`unscaled`, `vol_targeted`), `scenario` (`gross`, `d21_0.5x`, `d21_1x`, `d21_2x`, `d22_1x`, `d25_1x`), `gross_return`, `cost`, `net_return` (log, monthly) | `realization_date` = month-end $t+1$; the cost of the trades formed at $t$ is charged here (D1.12) |
| `net_performance.csv` | per universe × variant × `sample` (`full` from 2007-02 for unscaled; `common` from 2007-05 for both) × scenario × period: P1.3 metrics (`n_months`, `ann_return`, `ann_vol`, `sharpe`, `sharpe_se`, `max_drawdown`, `es95`, `skew`, ...), `ann_mean_cost` (and `_bp`), `mean_gross_exposure`, `ann_turnover`. **The net hurdle table for later stages** (D2.1 1x) | periods by realization date |

### 10.1 Processed panels (`data/processed/`, local only, P2.7)

**`half_spreads_daily.parquet`** (303,534 rows; one row per weekday × strategy currency × component, from each currency's first quote to 2021-06-30).

| Column | Meaning |
|---|---|
| `date` | the weekday the quote is observed (or would have been: holidays without a quote row are included) |
| `currency` | the 27 strategy currencies |
| `component` | `spot` ($h^S$), `points` ($h^P = h^F - h^S$) or `forward` ($h^F_{\text{eff}} = h^S_{\text{eff}} + h^P_{\text{eff}}$) |
| `h_quoted` | quoted log half-spread (NaN if no usable quote) |
| `h_effective` | the half-spread used for costs, after the D2.4 treatment |
| `status` | `observed`; `observed_floored` (points: positive raw spread but $h^P \le 0$ in logs, set to 0); `observed_zero` (zero kept as zero: not used, all zeros are artifacts); `replaced`; `unresolved`; forward only: `built_from_replaced` |
| `replacement_reason` | `no_quote_row`, `missing_bid_ask`, `crossed_quote`, `negative_points_spread`, `zero_spread_artifact` |
| `window_used` | 20, 60 or 250 weekdays (the D2.4 window that supplied at least 5 positive observed values) |

Replacement (D2.4, [P2.5]): median of the positive observed half-spreads of the same currency and component over the 20 weekdays ending at the day (including it), else 60, else 250; strictly backward-looking. 94 currency-component-days at the start of a series are unresolved; none is a trade day.

**`position_costs_monthly.parquet`** (15,092 rows; one row per held position of the 8 baselines). Columns: `date` (= realization date $t+1$, so `load_processed()` applies its guard), `formation_date` ($t$), `universe`, `variant`, `currency`, `weight` ($w_{i,t}$, scaled for vol-targeted), `currency_return`, `h_fwd_t` ($h^F_{\text{eff}}$ on the source date of $t$), `h_spot_t1` ($h^S_{\text{eff}}$ on the source date of $t+1$, or on `exit_date` for D1.7 early exits), `cost` ($|w|(h^F_t + h^S_{t+1})$, D2.1 at 1x), `fwd_replaced`, `spot_replaced` (a replaced value was used), `exit_date`.

**Trade days [P2.6].** Month-end spreads are taken on the D0.6 `source_date` of the month-end (the day the month-end mid came from). Spot and the 1M forward always share that date.

**Known issue: spot quote break on 2016-09-21.** From that day on, the quoted spot half-spreads of the most liquid pairs are several times wider (GBP 7.9x, CAD 4.8x, JPY 3.9x, EUR 3.1x, median of the year after against the year before) and noisier, with month-end spikes, while several EM spot spreads narrow (PHP, IDR, BRL, MYR about 0.4x-0.5x). Forward points do not show the pattern. This looks like a change in how the composite spot quote is built, not a market event. It raises the measured G10 cost after 2016 (notebook 04, Step 5b; `spread_break_2016.csv`). Not corrected; flagged for Theo.

**Holiday calendars** (category 1): `holidays` package 0.111; home-country calendar plus US public holidays; EUR uses the TARGET calendar (`XECB`), CNH uses mainland China and Hong Kong. Historical calendars are rule-based and may miss ad hoc holidays.


## 11. Stage 3 panels and tables (notebooks 05, 06, 07; revised in Stage 3b)

Stage 3 tests whether signals known at month-end $t$ predict next-month returns and risk (decisions D3.1 to D3.12). Every predictor is dated by its **formation** month-end $t$, and every target by its **realization** month-end $t+1$ (D1.12). The two meet only in `stats.pair_predictors_with_targets`. All values are pre-evaluation (to 2021-06-30). The signals formed at 2021-06-30 exist, but they are never paired with an outcome (D0.2).

**Stage 3b changes (D3.17 to D3.21).**
- **Primary risk target:** plain RV, $RV=\sqrt{(252/N)\sum_d r_d^2}$, for single currencies and for the portfolios; the portfolio HAR terms are plain RV too (`log_rv_w/m/q`). The two-day estimator (`rv_two_day`, `log_rv2_w/m/q`), the Stage 3 portfolio primary, is a robustness check (D3.17). The stored values did not change; only their role did.
- **No tiers:** the `tier` column and the core-only BH (`bh_q_core_only`) are removed from every table (D3.18).
- **New targets (D3.19):** the absolute return $|r_{t+1}|$ and the lower-10% tail indicator, for currencies and portfolios.
- **New descriptive and reference outputs:** contemporaneous exposure regressions (D3.20); rank and z-score carry slopes (D3.21).

### 11.1 Processed panels (`data/processed/`, local only; built by notebook 05)

| Panel | Rows | Columns | Date convention |
|---|---|---|---|
| `currency_risk_targets_monthly.parquet` | 4,628 | `date`, `formation_date`, `currency`, `n_obs` (observed days in the month), `rv` (annualized realized vol, decimal), `log_rv`, `rs_down` (downside semi-vol, decimal), `log_return` (the D1.4 monthly log excess return) | `date` = realization month-end $t+1$; `formation_date` = $t$ |
| `currency_har_regressors.parquet` | 4,620 | `date`, `currency`, `log_rv_w`, `log_rv_m`, `log_rv_q` (log RV over the 5, 21 and 63 weekdays ending at $t$; minimum 4, 15 and 42 observed days) | `date` = formation month-end $t$ |
| `option_signals_month_end.parquet` | 7,138 | `date`, `currency`, `source_date`, `atm_vol`, `rr25_aligned`, `bf25` (vol points), the `_lag` of each (weekdays back from the source date, 0 to 3), `tenor` (`1M`, `3M`), `rv_trailing` (decimal: 21-weekday RV for 1M, 63-weekday RV for 3M), `vrp` = `atm_vol` − 100 × `rv_trailing` (vol points) | `date` = formation month-end $t$, for options-universe members only; `source_date` = the currency's D0.6 FX source date |
| `macro_features_monthly.parquet` | 174 | `date`; 32 raw feature columns (the 29 D3.4 features plus the AFD of each universe: `afd_G10`, `afd_EM`, `afd_Combined`, `afd_Options`); `<feature>_z24` and `<feature>_z12` (rolling 60-month z-scores with minimum 24 and 12 months) | `date` = formation month-end $t$ |
| `currency_abs_tail_targets_monthly.parquet` (Stage 3b) | 4,617 | `date`, `currency`, `log_return` (monthly log excess return), `abs_return` $= \lvert r_{i,t+1}\rvert$, `in_universe_at_t` (member of the Combined universe at the formation date), `tail_threshold_discovery` (the currency's 10th percentile over its discovery member months, fixed), `tail_discovery` (1 if `log_return` ≤ that threshold, else 0; missing if the return is missing), `tail_threshold_expanding` (10th percentile of the currency's own returns realized up to $t$, at least 24 months), `tail_expanding` | `date` = realization month-end $t+1$; the expanding threshold uses returns realized by $t$ |
| `portfolio_option_aggregates.parquet` | 696 | `date`, `portfolio`; `opt_spread_<s>` and `opt_level_<s>` for $s$ in `atm`, `rr25`, `bf25`, `vrp` (raw, vol points), their `_z24` and `_z12`; coverage columns (`n_long`, `n_short`, `covered_long`, `covered_short`, `coverage_long`, `coverage_short`, `below_coverage`) | `date` = formation month-end $t$; weights of the held baseline formed at $t$ |

**Daily inputs after the bad-print rule (D3.2).** The corrected daily returns are built in memory by notebook 05 (`data.neutralize_bad_prints`) and are not saved as a separate panel. `currency_returns_daily.parquet` stays unchanged, so Stages 1 and 2 are not affected. The 6 hits are listed in `bad_prints.csv`.

### 11.2 Tables (`outputs/tables/`)

| Table | Producer | Content | Date convention |
|---|---|---|---|
| `bad_prints.csv` | 05 | One row per D3.2 hit: `currency`, `date`, `next_date`, `r_d`, `r_next`, `sigma_hat` (63-weekday sd ending at $d-1$), `ratio` = $\lvert r_d \rvert/\hat\sigma$, `known_case`, `on_source_date`, `same_holding_month`, `in_strategy_universe_on_date` | `date` = day of the bad print |
| `portfolio_risk_targets_monthly.csv` | 05 | Per realization month and unscaled baseline (`G10`, `EM`, `Combined`, `Options`): `rv_plain` (primary target since Stage 3b, D3.17), `rv_two_day` (robustness; the Stage 3 primary), `rs_down` (annualized, decimal), `n_days`, `portfolio_return` (sum of daily returns over the month) | `realization_date` = $t+1$ |
| `portfolio_har_regressors.csv` | 05 | Per formation month and portfolio: `log_rv_w/m/q` (plain, primary since Stage 3b; the pseudo-portfolio with weights $w_t$, D3.3), `log_rv2_w/m/q` (two-day estimator, robustness), `log_sigma_hat_d16` (log of the D1.6 63-day forecast, the reference), `carry_spread` $CS_{p,t}=\sum_i w_{i,t}c_{i,t}$ (H2 control) | `formation_date` = $t$ |
| `risk_target_summary.csv` | 05 | Summary statistics of the RV targets by level (currency groups, portfolios) and period, including the ratios of two-day RV to plain RV | periods by realization date |
| `portfolio_abs_tail_targets_monthly.csv` (Stage 3b) | 05 | Per realization month and unscaled baseline: `abs_return` $= \lvert r_{p,t+1}\rvert$ (gross unscaled baseline return), `tail_discovery` (1 if $r_{p,t+1}$ ≤ the portfolio's discovery 10th percentile), `tail_expanding` (threshold from returns realized up to $t$, at least 24 months) | `realization_date` = $t+1$ |
| `tail_thresholds.csv` (Stage 3b) | 05 | Per currency (27) and portfolio (4): `level`, `series`, `class`, `discovery_months_counted`, `threshold_discovery`, `expanding_first_date`, `threshold_expanding_first`, `threshold_expanding_at_2018_06_29`, `threshold_expanding_at_2021_06_30` (monthly log returns) | thresholds dated by the realization month they apply to |
| `option_alignment_counts.csv` | 05 | Per tenor and signal: member-months on the source date, on fallback days 1 to 3, and missing ([P3.6]) | counts only |
| `option_month_end_screen.csv` | 05 | Per currency: member-months, first month, minimum, median and maximum of each 1M signal at month-end, count of ATM ≤ 0 | summary |
| `portfolio_option_coverage.csv` | 05 | Per portfolio × signal × leg: mean and minimum coverage, months below 50% (D3.5) | summary |
| `macro_feature_summary.csv` | 05 | Per feature: source column, transformation, units, first raw and first z-score dates, discovery mean, sd, min and max of the raw feature, `mechanism_note` | summary |
| `macro_feature_correlations.csv` | 05 | Correlation matrix of the 29 primary z24 features (AFD = `afd_Combined`), discovery formation months | summary |
| `ts_insample_results.csv` | 06 | One row per in-sample time-series regression (1,036 since Stage 3b): `hypothesis` (H2, H3), `portfolio`, `feature`, `spec` (`primary`; `robustness: min-12 z-score`; `robustness: two-day target (Stage 3 primary)`; `secondary: log downside semi-vol target`; `secondary target: absolute return (D3.19)`), `family` (`H2-IS`, `H3TS-IS`, `H3TS-ABS`, `none`), `target` (`return`, `log plain RV`, `log two-day RV`, `log downside semi-vol`, `absolute return`), `n_months`, `first_month`, `last_month`, `nw_lag`, `estimate`, `se`, `t_stat`, `p_value` (two-sided normal), `r2_control`, `r2_augmented`, `delta_r2`, control and augmented coefficients (`carry_spread`, plain and two-day HAR terms), `bh_q`, `holm_p` (within the family), `bh_q_within_set`, `holm_p_within_set` (two-day rows only, corrected within their own 148 tests for comparison with Stage 3) | `first_month`/`last_month` = realization months (discovery only) |
| `ts_oos_results.csv` | 06 | One row per out-of-sample comparison (since Stage 3b: 296 primary augmented vs control on plain RV and returns, 148 two-day robustness rows, 12 reference rows: control vs historical mean): `hypothesis`, `portfolio`, `feature`, `spec`, `family`, `target`, `comparison`, `oos_start`, `oos_end`, `n_oos`, `starts_late`, `first_n_train`, `oos_r2_full`, `oos_r2_disc`, `oos_r2_val`, Clark-West `cw_mean`, `cw_se`, `cw_t`, `cw_p_one_sided`, `cw_lag`; MSE and QLIKE of each model (risk), the historical mean and the D1.6 reference; `p_value`, `bh_q`, `holm_p`, `bh_q_within_set`, `holm_p_within_set` |
| `ts_tail_descriptive.csv` (Stage 3b) | 06 | Per portfolio × feature × threshold (`discovery`, `expanding`): `n_months`, `events`, tercile cut points of the discovery z-scores, number of months, events and tail rate in the top and bottom tercile, `rate_difference` (top minus bottom). Descriptive only (D3.19), not in the test log | discovery realization months |
| `contemporaneous_exposures.csv` (Stage 3b) | 06 | $r_{p,t}$ on same-month moves $\Delta x_t$ (D3.20): `portfolio`, `period` (discovery, validation), `spec` (univariate, all six), `variable` (`d_vix`, `d_jpm_fx_vol_global`, `d_embi_spread`, `msci_world_ret`, `msci_em_ret`, `dxy_ret`), `beta` (return per discovery-sd move), `se`, `t_stat`, `p_value` (Newey-West, D3.7 lag), `r2`, `n_months`, `nw_lag`, `first_month`, `last_month`, `move_sd_discovery` | return and move over the same month $(t-1, t]$, dated $t$ | `oos_start`/`oos_end` = realization months; common window 2014-01 to 2021-06 |
| `fm_results.csv` | 07 | One row per Fama-MacBeth test: `analysis` (`primary`; from Stage 3b `secondary target: absolute return (D3.19)` and `secondary target: tail indicator, LPM (D3.19)`; `robustness: rank transform`; `robustness: 3M tenor`; `robustness: tail indicator, expanding threshold`; `secondary: all-in model (Pooled)`; `secondary: downside semi-vol target`), `hypothesis` (H1, H3), `family` (`H1`, `H3CS-IS`, `H3CS-ABS`, `H3CS-TAIL` or `none`), `group` (`G10`, `EM-options`, `Pooled`), `spec`, `signal`, `tested`, `target`, `estimate` (mean monthly coefficient, per cross-sectional sd), `se`, `t_stat`, `p_value`, `n_months`, `avg_cross_section`, `nw_lag`, `first_month`, `last_month`, `singular_months_dropped`; rows in a family add `validation_mean`, `validation_months` (descriptive, [P3.13]), `bh_q`, `holm_p`. The `target` column is `log_return`, `log_rv`, `log_rs_down`, `abs_return`, `tail_discovery` or `tail_expanding`; tail estimates are changes in the probability of a tail month per cross-sectional sd | `first_month`/`last_month` = realization months |
| `fm_coefficients_monthly.csv` | 07 | Monthly cross-sectional coefficient of each of the 51 primary tests: `formation_date` (month of the cross-section), `realization_date`, `period` (`discovery`, `validation`), `hypothesis`, `group`, `spec`, `signal`, `tested`, `coefficient`, `n` (currencies) | `formation_date` = $t$; `realization_date` = $t+1$ |
| `panel_results.csv` | 07 | Pooled panel OLS of the 51 primary tests (and, from Stage 3b, specification (a) of the absolute-return and tail targets: 48 more rows, column `target`) with `fixed_effects` = `month FE` or `month + currency FE`: `estimate`, `se_two_way`, `t_two_way`, `p_two_way` (two-way clustered, currency × month), `t_currency_cluster`, `p_wild_bootstrap` (restricted wild cluster bootstrap, Webb weights, 999 draws, seed 20261220), `n_obs`, `n_months`, `n_currencies` | discovery realization months |
| `fm_reference_carry_slope.csv` | 07 | Carry slope (r on carry alone) on the full G10, EM and Combined universes: `carry_measure` (`raw`; from Stage 3b `rank`, `z-score (clipped at 3)`, and for EM `raw, top-carry currency removed`; D3.21; one class per universe), `period` (discovery; validation descriptive), `slope`, `se`, `t_stat`, `p_value`, `t_vs_one` (raw carry only), `n_months`, `avg_cross_section`, `nw_lag` | periods by realization month |
| `stage3_hypothesis_summary.csv` | 07 | The D3.11 gate table: one row per hypothesis (`H1`, `H2`, `H3-CS`, `H3-TS`) × group or portfolio (plus `all`); since Stage 3b `row_type` (`primary`; `secondary target` for H3TS-ABS, H3CS-ABS, H3CS-TAIL, without out-of-sample columns; one `robustness: two-day target (Stage 3 primary)` row with $q$ within its own 148 tests), `target_type`, H3-TS primary on plain RV; `n_tests`, `n_p_below_0.05`, `n_bh_q_le_0.05`, `n_bh_q_le_0.10`, `n_holm_le_0.05`, `median_abs_t`, `best_test`, `best_estimate`, `best_t`, `best_q`; time-series rows add `n_cw_bh_q_le_0.05` and the median and best $R^2_{OOS}$ (full, disc, val) | $q$ from the full family |
| `test_log.csv` | 06, 07 | One row per Stage 3 test (D3.9, [P3.9]), including robustness, secondary and reference rows; columns as in D3.9 (`test_id` `S3-nnnn`, `hypothesis`, `family`, `notebook`, `target`, `feature`, `group_or_portfolio`, `spec`, `tested_coefficient`, `sample_period`, `n_months`, `avg_cross_section`, `estimate`, `se`, `se_method`, `statistic`, `p_value`, `bh_q`, `holm_p`, `oos_r2_full`, `oos_r2_disc`, `oos_r2_val`, `origin`, `mechanism`, `mechanism_note`). Since Stage 3b each notebook writes its rows with `stats.write_test_log_rows`, which replaces only that notebook's rows and renumbers `test_id` in a stable order (notebook, family, row order); either notebook can be rerun alone. The `tier` and `bh_q_core_only` columns are removed (D3.18) | `sample_period` = realization months |

**Families (D3.9, D3.19).** `H2-IS`, `H3TS-IS`, `H2-OOS`, `H3TS-OOS` and, from Stage 3b, `H3TS-ABS` have 148 tests each (37 features × 4 portfolios); the H3-TS families are on plain RV (D3.17). `H1` has 24 (4 signals × 2 specifications × 3 groups); `H3CS-IS` and, from Stage 3b, `H3CS-ABS` and `H3CS-TAIL` have 27 each (9 × 3). BH $q$ and Holm $p$ are computed within each family. Rows outside a family have `family = none` and no $q$.

**Stage 4 housekeeping: dollar-neutral tail robustness (D3.26, D4.13; notebook 07, Step 3c).**
- Panel `currency_dollar_neutral_tail_monthly.parquet` (`data/processed/`, local only; 4,617 rows). `date` = realization month-end $t+1$. Columns: `currency`, `log_return` ($r_{i,t+1}$), `in_universe_at_t`, `class_mean` ($\bar r_{g,t+1}$, the mean return of the currency's class, G10 or EM, over the class members in the universe at $t$ with a return), `dn_return` ($d_{i,t+1} = r_{i,t+1} - \bar r_{g(i),t+1}$), `dn_threshold` (the currency's own 10th percentile of $d$ over its discovery months in the universe, fixed), `tail_dollar_neutral` ($\mathbb 1\{d \le \text{threshold}\}$; missing where $d$ is missing).
- `fm_results.csv`: 27 new rows with `analysis` = `robustness: dollar-neutral tail indicator (D3.26)` (nine H3-CS specifications × G10, EM-options, Pooled; family `none`, no BH or Holm). Now 298 rows.
- `test_log.csv`: the 27 matching rows (notebook 07; family `none`). Now 2,196 rows.
- `stage3_hypothesis_summary.csv`: one new row with `row_type` = `robustness: dollar-neutral tail (D3.26)`. Now 33 rows.
- The pre-Stage-4 versions of these three tables are kept as `__v2_20261220`.

**Stage 3 adds no strategy variant.** `variant_log.csv` is unchanged at 50 rows.

## 12. Stage 4 panels and tables (notebook 08)

Stage 4 turns the Stage 3 signals into strategies (decisions D4.1 to D4.14) and tests them against the Stage 1 baselines, net of costs (D2.10). **Date conventions (D1.12):** weights, scores, forecasts and scales are dated by their **formation** month-end $t$ (`formation_date`, or `date` in the weights panel); returns and costs are dated by their **realization** month-end $t+1$ (`realization_date`, or `date` in the grid-returns panel). Weights dated $t$ meet returns dated $t+1$ only in `backtest.pair_weights_with_returns`. Weight tables formed at 2021-06-30 exist but are never paired with a return. Nothing after 2021-06-30 is loaded or produced.

**Variant IDs.** `S4-001` to `S4-008`: H4 ranking (R1 G10, EM, Combined, Options; R2 G10, Options; R3 G10, Options). `S4-009` to `S4-018`: scaling (S1 and S2 on the four universes; S3 on G10 and Options). `S4-019` to `S4-024`: within-leg weighting (W1 on four universes; W2 on G10 and Options). `S4-025` to `S4-044`: the 20 pre-registered triggers (VIX, JPM global FX vol, EMBI, BFCI, MSCI World drawdown; each on G10, EM, Combined, Options; threshold 1.0, scale 0.5). `S4-045` to `S4-052`: Options robustness with $k$ = 5 and 7 (R2, R3, S3, W2). `S4-053` to `S4-192`: the 140 grid cells (`origin` = `grid`). Baselines are named `baseline_{U}_unscaled`, `baseline_{U}_vol_targeted`, and `baseline_Options_unscaled_k5` / `_k7`.

**Scenarios** (`scenario`): `gross`, `d21_0.5x` (D2.1 at 0.5x quoted spreads; primary), `d22_1x` (D2.2 at 1x), `d21_1x` (D2.1 at 1x; upper bound). **Periods** (`period`): `discovery` (realizations 2007-02 to 2018-06) and `validation` (2018-07 to 2021-06), by realization date.

### 12.1 Processed panels (`data/processed/`, local only)

| Panel | Rows | Columns | Date convention |
|---|---|---|---|
| `strategy_weights.parquet` | 108,866 | `date`, `variant_id`, `currency`, `weight` (signed; non-zero weights only; pre-registered, robustness and baseline variants) | `date` = formation $t$ |
| `strategy_grid_returns_monthly.parquet` | 17,952 | `date`, `variant_id`, `origin`, `gross_return`, and `cost_` / `net_` for `d21_0.5x`, `d22_1x`, `d21_1x` (the 160 grid cells, discovery only) | `date` = realization $t+1$ |

### 12.2 Tables (`outputs/tables/`)

| Table | Content | Date convention |
|---|---|---|
| `strategy_returns_monthly.csv` | Long: `realization_date`, `variant_id` (S4-001 to S4-052 and the 10 baselines), `scenario`, `gross_return`, `cost`, `net_return` (monthly log returns; net = gross − cost). 39,720 rows | `realization_date` = $t+1$ |
| `strategy_scales.csv` | `formation_date`, `variant_id`, `sigma_hat` (annualized forecast, decimal), `scale` ($s_t$), `cap_binding`, `status` (`ok`, `unscaled`, `triggered`, `not triggered`), `n_train` (S1 only: training pairs). Scaling, trigger and grid variants | `formation_date` = $t$ |
| `har_forecast_coefficients.csv` | S1 per formation date and portfolio: `status` (`ok` or `short_training`), `n_train`, `coef_const`, `coef_log_rv_w/m/q`, `forecast_log` ($f_t$), `resid_var` ($v_t$), `sigma_hat` ($\exp(f_t + v_t/2)$) | `formation_date` = $t$ (fit uses pairs realized by $t$) |
| `strategy_metrics.csv` | Per `variant_id` × `scenario` × `period` × `sample` (`own`: the variant's months against each baseline; `common`: from 2012-06, the latest first month among the pre-registered variants) × `basis` (`native`, `matched_vs_unscaled`, `matched_vs_vol_targeted`; `compared_with`, `lambda`): `n_months`, `first`, `last`, `ann_return`, `ann_vol`, `sharpe`, `sharpe_se`, `max_drawdown`, `es95`, `es95_n_tail`, `skew`, `worst_month`, `worst_month_date`, `mean_cost_annual`, `turnover_annual`, `mean_gross_exposure`, `mean_scale`, `dsr` (deflated Sharpe ratio, filled on the 192 discovery native `d21_0.5x` own rows). 3,568 rows | periods by realization date |
| `strategy_tests.csv` | One row per test: `variant_id`, `baseline` (e.g. `unscaled (k=3)`), `family` (`H4-SR`, `H5-SR-U`, `H5-SR-V`, `H5-ES-U`, `H5-ES-V`, `H5-GRID-SR`, `H5-GRID-ES`; `none` for robustness and information rows; `validation (descriptive)` for validation point estimates, untested), `scenario`, `period`, `sample`, `n_months`, `first_month`, `last_month`, `block_length` (6), `n_boot` (4,999), `seed`, `n_identical_paths` (bootstrap paths where the variant equals the baseline), `statistic` (`sharpe_diff`, `es95_diff_matched`, `mdd_diff_matched`), `estimate`, `se`, `p_value`, `ci90_low`, `ci90_high`, `bh_q`, `holm_p` (within family × decision scenario). 2,880 rows | months by realization date |
| `strategy_verdicts.csv` | One row per variant × claim (80): the D4.10 conditions per cost model and baseline (discovery difference and $q$, validation difference, condition flags), `verdict` (`supported`, `discovery only`, `not supported`), `g10_quote_break_caveat` | summary |
| `trigger_grid_summary.csv` | One row per grid cell (160): `variant_id`, `origin`, `feature`, `direction`, `universe`, `threshold`, `reduced_scale`, `n_months`, `share_triggered`, and per scenario the net Sharpe, ΔSharpe, ΔES95 and ΔMDD (matched) against the unscaled baseline with $p$ (and $q$ for `d21_0.5x`, `d22_1x`) | discovery realization months |
| `strategy_stress_episodes.csv` | Per variant and baseline × `scenario` × `basis` (`native`, `matched_vs_unscaled (discovery lambda)`) × `episode` (GFC 2008-09 to 2009-02, 2011-08, taper 2013-05 to 2013-08, SNB 2015-01, CNY 2015-08, COVID 2020-03): `n_months`, `cumulative`, `worst_month`, `worst_month_date`, `max_drawdown`; episodes not fully covered by a variant are blank in the notebook display | episodes by realization month |
| `forecast_diagnostics.csv` | `level` (`portfolio`: D1.6, S1, S2, S3 against the holding-month RV; `currency`: `sigma_RV`, `sigma_ATM` against next-month RV), `universe`, `period`, `sample`, `n_months`, `first_month`, `corr_log` (correlation of log forecast and log RV), `mean_ratio` (forecast / RV), `mean_spearman` (currency level, mean monthly rank correlation) | forecast dated $t$, outcome $t+1$ |
| `stage4_variant_metrics.csv` | The metrics of every Stage 4 variant (192) per `period` and `scenario`, own months, native (validation rows for the 52 non-grid variants only; grid cells are discovery only); 976 rows; source of the `variant_log.csv` key metrics | periods by realization date |
| `variant_log.csv` | 192 new rows S4-001 to S4-192 (`origin` `pre-registered` for 52, `grid` for 140; `mechanism` `ex-ante` for all); key metrics net under D2.1 at 0.5x. Running total 242 | — |

**Families and counts (D4.11).** Per decision scenario: H4-SR 8, H5-SR-U 36, H5-SR-V 36, H5-ES-U 36, H5-ES-V 36, H5-GRID-SR 160, H5-GRID-ES 160. BH and Holm run within each family and separately for `d21_0.5x` and `d22_1x`. `test_log.csv` is not used for Stage 4 (it stays reserved for regressions, D4.11).

## 13. Stage 5 panels and tables (notebooks 09 and 10)

Stage 5 answers two questions (D5.1). Question A (H6, notebook 09): can carry's crash risk be diversified by combining it with currency momentum? Question B (notebook 10): is the Stage 3 forecasting null an artefact of testing features one at a time? **Date conventions (D1.12):** scores, weights, predictors and forecasts are dated by their **formation** month-end $t$ (`formation_date`, or `date` in the weights and scores panels); returns, costs and targets are dated by their **realization** month-end $t+1$ (`realization_date`). Weights meet returns only in `backtest.pair_weights_with_returns` (inside `backtest.strategy_net_returns`); predictors meet targets only in `stats.pair_predictors_with_targets`. Rows formed at 2021-06-30 exist but are never paired with an outcome. Nothing after 2021-06-30 is loaded or produced.

**Variant IDs (notebook 09).** `S5-001` to `S5-003`: MOM1 on G10, EM, Combined. `S5-004` to `S5-006`: MOM12. `S5-007` to `S5-009`: B1-MOM1 (50/50 netted blend of the unscaled carry baseline and MOM1). `S5-010` to `S5-012`: B1-MOM12. `S5-013` to `S5-015` (Stage 5b, D5.15, ex post): REV12 on G10, EM, Combined, the 12-month reversal with weights $-w^{MOM12}$ (origin `grid`, mechanism `ex-post`; metrics only, no test or verdict; Stage 7 secondary set). Carry baselines keep their Stage 4 names (`baseline_{U}_unscaled`, `baseline_{U}_vol_targeted`). Scenarios and periods as in Section 12.

### 13.1 Processed panels (`data/processed/`, local only)

| Panel | Rows | Columns | Date convention |
|---|---|---|---|
| `momentum_weights.parquet` | 22,652 Stage 5 rows plus the REV12 rows (Stage 5b) | `date`, `variant_id` (S5-001 to S5-015), `currency`, `weight` (signed, non-zero only; B1 weights are netted) | `date` = formation $t$ |
| `momentum_scores.parquet` | 4,698 | `date`, `currency`, `mom1`, `mom12` (average monthly log excess return over the 1 or 12 return months ending at $t$; NaN where invalid, D5.2) | `date` = formation $t$ (uses returns realized at or before $t$) |

### 13.2 Tables of notebook 09 (`outputs/tables/`)

| Table | Content | Date convention |
|---|---|---|
| `momentum_scores_summary.csv` | Per `window` (MOM1, MOM12) × `currency`: `first_score_window` (first $t$ with a full window), `first_valid_score`, `n_valid`, `n_dropped_two_thirds_rule`, `n_dropped_membership_rule`. 54 rows | formation dates |
| `momentum_returns_monthly.csv` | Long: `realization_date`, `variant_id` (S5-001 to S5-012 and the 6 carry baselines of G10, EM, Combined), `scenario`, `gross_return`, `cost`, `net_return` (monthly log returns). 12,108 Stage 5 rows, then 1,932 REV12 rows (S5-013 to S5-015, Stage 5b; gross = minus MOM12 gross, cost = MOM12 cost) appended at the end: 14,040 rows | `realization_date` = $t+1$ |
| `momentum_metrics.csv` | As `strategy_metrics.csv` (Section 12.2): per `variant_id` × `scenario` × `period` × `sample` (`own`; `common` from 2008-02, the first MOM12 month) × `basis` (`native`, `matched_vs_unscaled`, `matched_vs_vol_targeted`). `dsr` is empty (not computed in Stage 5, D5.11). 720 Stage 5 rows, then 144 REV12 rows (Stage 5b): 864 rows | periods by realization date |
| `momentum_vs_carry.csv` | Per `window` × `universe` × `period`: `n_months`, return correlation with the unscaled carry baseline (net D2.1 0.5x and gross), `mean_spearman_score_carry`, and the three position-overlap shares (D5.5). 12 rows | correlations on realization months; Spearman and overlap on formation months |
| `momentum_crash_months.csv` | One row per carry crash or rebound month: `universe`, `realization_date`, `period`, `month_set` (`crash`, `rebound`), `carry_gross_return`, `threshold`, and net returns (D2.1 0.5x, D2.2 1x) of carry, MOM1, MOM12, B1-MOM1, B1-MOM12. 108 rows | `realization_date` = $t+1$ |
| `momentum_crash_summary.csv` | Per `universe` × `period` × `month_set` (`crash`, `rebound`, complement) × `strategy` × `scenario`: `n_months`, `mean_net_return`, `hit_rate`, `corr_mom_carry` (discovery only) with its `corr_n_months`. Extra table beyond [P5.10]. 240 rows | realization months |
| `momentum_stress_episodes.csv` | Per variant (carry unscaled and vol-targeted, MOM1, MOM12, both B1) × `universe` × `basis` (`native`, `matched_vs_unscaled (discovery lambda)`) × D1.10 `episode`, under `d21_0.5x`: `fully_covered`, `cumulative`, `worst_month`, `worst_month_date`, `max_drawdown`. 216 rows | episodes by realization month |
| `strategy_tests.csv` | 108 rows appended (S5-007 to S5-012 against the unscaled carry baseline): families `H6-SR`, `H6-ES` (BH and Holm within family × decision scenario), `none` (matched-vol MDD), `validation (descriptive)`; columns as Section 12.2. 2,988 rows in total | months by realization date |
| `strategy_verdicts.csv` | 12 rows appended (6 blends × Sharpe and tail claims, D5.6); new column `h6_full` (True only if both claims of a variant are `supported`; empty for Stage 4 rows). 92 rows in total | summary |
| `momentum_timing_diagnostic.csv` | Stage 5b (P5.28, D5.15; ex post, descriptive). Long format: `table` (`1_conditional_exposure`, `2_crash_months_by_previous_month`), `universe`, `period`, `momentum` (MOM1, MOM12), `split` (`after_carry_up`: carry net D2.1 0.5x return at $t$ > 0; `after_carry_down`: ≤ 0), `n_months`, `corr_mom_carry_same_month` (Table 1: correlation of $m_{t+1}$ with $c_{t+1}$), `mean_mom_net`, `mean_carry_net`, `mean_b1_mom1_net` (Table 2 only); all net D2.1 0.5x, monthly log units. 36 rows | split by the return realized at formation $t$; statistics on realization months $t+1$ |
| `variant_log.csv` | 12 rows `S5-001` to `S5-012` (`pre-registered`, `ex-ante`), then 3 rows `S5-013` to `S5-015` (REV12, `grid`, `ex-post`, Stage 5b); key metrics net under D2.1 at 0.5x with the D2.2 1x Sharpe. Running total 257 | — |

**Families and counts (D5.6).** Per decision scenario (`d21_0.5x`, `d22_1x`): H6-SR 6, H6-ES 6. `d21_1x` rows are information (no $q$).

### 13.3 Tables of notebook 10 (`outputs/tables/`)

Portfolios: the four unscaled baselines (G10, EM, Combined, Options). Targets: `risk` = next-month log plain RV ($\log$ `rv_plain`, D3.17); `return` = next-month gross portfolio return. Models: `lasso`, `enet` (Elastic Net), `control` (OLS on [1, controls]: HAR terms for risk, carry spread for returns), `hist_mean`, `best_single` (control plus the one Stage 3 feature with the lowest cross-validated MSE in that window). Training: expanding window of pairs realized by $t$, from formation 2008-12-31, at least 60 pairs (D5.8). Out-of-sample window: realizations 2014-01 to 2021-06 (EM and Combined from 2014-02, `starts_late`).

| Table | Content | Date convention |
|---|---|---|
| `lasso_forecasts.csv` | Per `formation_date` × `portfolio` × `target` × `model`: `status` (`ok`, `short_training`, `missing_control`), `forecast` (log RV or return for $t+1$), `n_train`, `lambda`, `l1_ratio`, `n_selected` (non-zero penalized coefficients, numerical zeros $|g| \le 10^{-12}$ excluded), `df` (1 + controls + `n_selected`), `chosen_feature` (best single), `resid_var` (training SSR / (n − df)), `cv_mse`, `n_warnings` (scikit-learn convergence warnings, all in inner folds), `n_dropped` (zero-variance columns). 6,040 rows (151 formation dates × 4 × 2 × 5); the 2021-06-30 row is never evaluated | `formation_date` = $t$ (fit uses pairs realized by $t$) |
| `lasso_coefficients.csv` | Non-zero coefficients in standardized units per `formation_date`, `portfolio`, `target`, `model` (LASSO and Elastic Net): `feature`, `penalized` (False for the constant and the controls), `coefficient`. 4,801 rows (457 penalized) | `formation_date` = $t$ |
| `lasso_oos_results.csv` | One row per comparison (44): `family` (`H3TS-LASSO`, `H2-LASSO`, `none`), `model`, `benchmark` (`control`, `best_single`, `hist_mean`, `s1_har`), `oos_start`, `oos_end`, `n_oos` (and the discovery and validation parts), `starts_late`, `identical_to_benchmark` (True if the forecasts equal the benchmark in every month; then $p$ = 1), `oos_r2_full`, `oos_r2_disc`, `oos_r2_val` (decimal), Clark-West `cw_mean`, `cw_se`, `cw_t`, `cw_p_one_sided`, `cw_lag`, MSE and QLIKE (risk) of model and benchmark, `p_value`, `bh_q`, `holm_p` (within family; for the 8 historical-mean rows, within those rows, for D5.10) | realization months |
| `lasso_selection_frequency.csv` | Per `portfolio` × `target` × `model` (`lasso`, `enet`: every penalized feature; `best_single`: the 37 candidates) × `feature`: `n_windows` (out-of-sample formation dates 2013-12-31 to 2021-05-31), `share_selected` (share of windows with a non-zero coefficient, or chosen). 920 rows | formation dates |
| `lasso_missing_fills.csv` | Per `portfolio` × `feature` (37): `n_filled` (missing z-scores set to 0, formation dates 2008-12-31 to 2021-06-30, D5.7), `first_filled`, `last_filled`. 148 rows | formation dates |
| `test_log.csv` | 44 rows of notebook 10 (`notebook` = `10_lasso_vol_forecast`): H3TS-LASSO 8, H2-LASSO 8 (Clark-West against the control model, BH and Holm within family), 28 reference rows (family `none`). `test_id` keeps the `S3-nnnn` numbering of `stats.write_test_log_rows`. 2,240 rows in total | — |

**Families and counts (D5.9).** H3TS-LASSO 8, H2-LASSO 8. The conditional families H5L-SR-U, H5L-SR-V, H5L-ES-U, H5L-ES-V are empty: no forecast passed D5.10, so no LASSO strategy was run and no variant was logged.

## 14. Stage 6 panels and tables (notebook 11)

Stage 6 asks Question C (D6.1): does the reaction of the monthly crash rules, made faster (decided at the close of day $d$, executed at the close of $d+1$, D6.2), reduce ES95 and drawdown at matched volatility, net of costs? Universes G10, EM, Combined (D6.11).

**Date conventions.**
- Monthly weights and month-start scales are dated by the formation month-end $t$ (`formation_date`).
- An intra-month decision has a `signal_date` $d$ (the close whose data trigger it, $t < d < t+1$) and a `portfolio_execution_date` $e$ (the next weekday, or $d$ itself for the `-SC` diagnostics).
- A currency trade has its own `execution_date` $e_i \ge e$: the first weekday on which the currency's price is observed.
- An in-force scale is dated by the **return day** $\tau$ it earns. A trade at the close of $e_i$ first affects the return dated the weekday after $e_i$.
- Monthly returns and every cost of a holding month are dated by the realization month-end $t+1$ (`realization_date`, D1.12).
- Nothing after 2021-06-30 is loaded or produced. The weights formed at 2021-06-30 are never paired with a return.

**Variant IDs.**

| IDs | Rule | Universes | Origin | Mechanism |
|---|---|---|---|---|
| `S6-001` to `S6-003` | `VTW-63`: weekly vol targeting, 63-day sample covariance (D6.3) | G10, EM, Combined | pre-registered | ex-ante |
| `S6-004` to `S6-006` | `VTW-EW`: weekly vol targeting, EWMA $\lambda = 0.94$ | G10, EM, Combined | pre-registered | ex-ante |
| `S6-007` to `S6-009` | `VIX-D`: the Stage 4 VIX trigger checked daily (D6.4) | G10, EM, Combined | pre-registered | ex-ante |
| `S6-010` to `S6-012` | `SL-1.0`: intra-month stop-loss, $c = 1$ (D6.5) | G10, EM, Combined | pre-registered | ex-ante |
| `S6-013` to `S6-015` | `SL-0.5` (discovery only) | G10, EM, Combined | grid | ex-ante |
| `S6-016` to `S6-018` | `SL-1.5` (discovery only) | G10, EM, Combined | grid | ex-ante |
| `S6-019` to `S6-030` | `-SC` same-close diagnostics of S6-001 to S6-012, same order; not tradable | G10, EM, Combined | pre-registered | none |
| `S6-031` to `S6-033` | `FXV-D`: the Stage 4 JPM global FX vol trigger checked daily (Stage 6b, D6.19); stress = $z_d > 1$ | G10, EM, Combined | grid | ex-ante |
| `S6-034` to `S6-036` | `EMBI-D`: the Stage 4 EMBI spread trigger checked daily; stress = $z_d > 1$ | G10, EM, Combined | grid | ex-ante |
| `S6-037` to `S6-039` | `FCI-D`: the Stage 4 US FCI trigger checked daily; stress = $z_d < -1$ | G10, EM, Combined | grid | ex-ante |
| `S6-040` to `S6-042` | `MDD-D`: the Stage 4 MSCI World drawdown trigger checked daily; stress = $z_d < -1$ | G10, EM, Combined | grid | ex-ante |

**Stage 6b additions (D6.18, D6.19).** S6-031 to S6-042 were added after the Stage 6 results. `rule` = `B2`, `channel` = `trigger`, description tag `[H7X-trigger]`. Each starts from the month-end scale of its Stage 4 counterpart (`strategy_scales.csv`: S4-029 to S4-031, S4-033 to S4-035, S4-037 to S4-039, S4-041 to S4-043) and checks the D4.5 rule daily: the daily z-score $z_d = (x_d - m_t)/sd_t$ uses the window moments of the feature's month-end `_z24` at the last month-end $t < d$ (`signals.vix_daily_z`, documented in Stage 6b for any daily level feature). The daily features are `jpm_fx_vol_global`, `embi_global_spread_bp` and `us_fci` from `macro_daily`, and for MDD-D $x_d$ = `signals.daily_drawdown(msci_world, window=252, min_obs=200)` $= \log X_d - \log \max_{252\text{ weekdays to } d} X$ (known at the close of $d$; the daily form of `drawdown_at_month_ends` in notebook 05). Execution `next_close`, D6.9 screen, no same-close diagnostics. They are tested in their own families with `hypothesis` = `H7X` and are exploratory; they do not change the H7 answer. Their Stage 4 counterparts appear as reference series in the descriptive tables.

**Baselines and references.**
- Baselines keep their Stage 4 names: `baseline_{U}_unscaled`, `baseline_{U}_vol_targeted`.
- `S1-037` to `S1-039`: `VTM-EW`, the Stage 1 monthly EWMA vol targeting, recomputed net under D2.10; its validation months are computed for the first time in Stage 6.
- `S4-025` to `S4-027`: the Stage 4 monthly VIX trigger.
- Stage 6b: `S4-029` to `S4-031`, `S4-033` to `S4-035`, `S4-037` to `S4-039`, `S4-041` to `S4-043`, the Stage 4 monthly FXV, EMBI, FCI and MDD triggers (references for S6-031 to S6-042).

**Scenarios:** `gross`, `d21_0.5x` (primary), `d22_1x`, `d21_1x` (upper bound), with the intra-month costs of D6.8. **Periods:** `discovery` (realizations to 2018-06-29) and `validation` (2018-07-31 to 2021-06-30).

### 14.1 Processed panels (`data/processed/`, local only)

| Panel | Rows | Columns | Date convention |
|---|---|---|---|
| `daily_rm_scale_paths.parquet` | 1,516,000 (1,104,960 in Stage 6) | `date`, `variant_id` (S6-001 to S6-042), `formation_date`, `currency`, `scale` (in-force scale of the held currency on that return day; the position is `weight` × `scale`) | `date` = return day $\tau$ (so the load guard applies) |
| `daily_rm_trades.parquet` | 97,288 (92,803 in Stage 6) | `date` (= `execution_date`), `variant_id`, `formation_date`, `currency`, `signal_date`, `portfolio_execution_date`, `old_scale`, `new_scale`, `delayed` (True if the currency traded after $e$), `component` (`spot` for a reduction, `forward` for an increase), `h_quoted`, `median_63` (63-weekday median of positive values, D6.9), `h_next`, `screened`, `h_used` (log half-spread charged) | `date` = execution day $e_i$ |

### 14.2 Tables (`outputs/tables/`)

| Table | Content | Date convention |
|---|---|---|
| `daily_rm_returns_monthly.csv` | Long: `realization_date`, `variant_id` (the 30 S6 variants, the 6 baselines, the references S1-037 to S1-039 and S4-025 to S4-027; Stage 6b appends S6-031 to S6-042 and their 12 Stage 4 references), `scenario`, `gross_return`, `cost` (total), `cost_intra` (the part paid on intra-month trades), `net_return`; monthly log units. 34,104 rows (27,012 in Stage 6; the Stage 6b rows follow them) | `realization_date` = $t+1$ |
| `daily_rm_decisions.csv` | Portfolio-level decisions: `variant_id`, `formation_date`, `signal_date`, `portfolio_execution_date`, `old_scale`, `new_scale` (decided scales), `void` (True if the execution day is on or after the month-end, so the month-end rebalance supersedes it). 9,330 rows (8,874 in Stage 6) | signal and execution days |
| `daily_rm_metrics.csv` | As `strategy_metrics.csv` (Section 12.2), per `variant_id` × `scenario` × `period` × `sample` (`own`; `common` from the return dated 2009-01-30, the first VIX-D month) × `basis` (`native`, `matched_vs_unscaled`, `matched_vs_vol_targeted`), with `compared_with`, `lambda` (from gross returns on the compared months), plus `mean_cost_intra_annual`, `turnover_annual` (all intra-month trades plus the month-end change from the held end-of-month position, two-way), `mean_gross_exposure`, `mean_scale` ($|w|$-weighted in-force scale over return days). `dsr` is empty (D6.12). 2,208 rows (1,632 in Stage 6) | periods by realization date |
| `daily_rm_vt_2x2.csv` | The D6.3 2×2 table: per `universe` × `period` × `scenario` (`d21_0.5x`, `d22_1x`) × `estimator` (`63-day sample`, `EWMA 0.94`) × `frequency` (`monthly`, `weekly`): `variant_id`, `n_months` (common months of the four corners), `sharpe`, `ann_vol`, `es95`, `es95_matched` and `max_drawdown_matched` (matched to the unscaled baseline), `lambda`, `skew`, `turnover_annual`, the cost columns (total, intra-month, month-end), `mean_scale`, `weekly_decisions_per_year`. 72 rows | realization months |
| `daily_rm_trigger_stats.csv` | Per variant × `period`: `decisions_per_year`, `void_decisions`, `currency_trades_per_year`, `delayed_trades`, `median_delay_weekdays`, `screened_trades`, `screen_cost_effect_annual_1x` (cost saved by D6.9, log units a year), and for Rules B and C `share_days_reduced`, `intra_month_cuts`, `false_trigger_share` (a cut is false if the unscaled baseline's cumulative daily return over the days earned at the reduced scale is ≥ 0, D6.12), `mean_baseline_daily_return_cut_days_bp`, `mean_baseline_daily_return_other_days_bp`. 78 rows (54 in Stage 6) | periods by realization date |
| `daily_rm_spread_screen.csv` | D6.9 hits, one row per `currency` × `component` × `execution_date`: `h_quoted_bp`, `median_bp`, `h_next_bp`, `h_used_bp`, `variant_ids` (`;`-separated). 104 rows (101 in Stage 6). The 3 Stage 6b rows repeat keys that are already Stage 6 hits (CNH spot 2018-03-02; NOK and NZD spot 2020-03-13) with the new variant IDs, because the existing rows must stay byte-identical | execution days |
| `daily_rm_lag_diagnostic.csv` | Per pre-registered variant × `period` × decision `scenario`: `sc_variant_id`, `n_months`, `sharpe_tradable`, `sharpe_same_close`, `delta_sharpe_sc_minus_tradable`, `delta_es95_matched_sc_minus_tradable` (matched to the unscaled baseline), `status` (`diagnostic, not tradable`). 48 rows | realization months |
| `daily_rm_crash_months.csv` | One row per `universe` × month × pre-registered rule, for the D5.5 discovery crash months and every D1.10 episode month: `period`, `episode`, `crash_month`, `baseline_gross_return`, `previous_month_gross_return`, `previous_month_sign`, `worst_daily_return`, `worst_day`, `worst_day_share_of_month_loss`, `variant_id`, `rule`, `compared_with` (vol-targeted baseline for Rule A, unscaled for B and C), `first_execution_date`, `comparison_return_after_first_execution`, `comparison_return_before_first_execution` (comparison baseline's daily returns summed after and up to that day), `diff_d21_0.5x`, `diff_d22_1x` (net return minus the comparison's, native). 552 rows (276 in Stage 6; the Stage 6b rows compare with the unscaled baseline, as Rule B) | `realization_date` = $t+1$; days within the holding month |
| `daily_rm_crash_summary.csv` | Discovery crash months only. Per `universe` × `rule` × `split` (`previous month`, `worst-day share`, `all`) × `group`: `months`, `median_worst_day_share`, mean differences and hit rates under both decision scenarios, `months_with_intra_change`, mean comparison returns after and before the first execution. 120 rows (60 in Stage 6) | realization months |
| `daily_rm_stress_episodes.csv` | As `strategy_stress_episodes.csv`: per series × `universe` × `basis` (`native`, `matched_vs_unscaled (discovery lambda)`) × D1.10 `episode`, net `d21_0.5x`: `lambda`, `episode_months`, `fully_covered`, `n_months`, `cumulative`, `worst_month`, `worst_month_date`, `max_drawdown` (blank if not fully covered). 432 rows (288 in Stage 6) | episodes by realization month |
| `stage6_variant_metrics.csv` | As `stage4_variant_metrics.csv`: the native, own-sample rows of `daily_rm_metrics.csv` for the S6 variants, `variant_id` renamed `id`. 312 rows (216 in Stage 6) | periods by realization date |
| `daily_rm_cuts_by_year.csv` | Stage 6b ([P6.27]). Per tradable trigger and stop-loss variant (VIX-D, SL-1.0, SL-0.5, SL-1.5 and S6-031 to S6-042): `variant_id`, `name`, `universe`, `period` (by the realization date of the holding month), `year` (of the signal day), `cuts` (non-void portfolio decisions to a lower scale), `re_entries` (non-void decisions back up), `void` (decisions whose execution day is on or after the month-end). One row per calendar year that has signal days in the period, zeros included. 330 rows | `period` by realization date, `year` by signal day |
| `strategy_tests.csv` | 1,269 `S6-` rows after the Stage 5 rows (4,257 in total); Stage 6b appends 648 rows after them (4,905 in total): families `H7X-SR-U`, `H7X-SR-V`, `H7X-ES-U`, `H7X-ES-V` (12 tests each per decision scenario, BH and Holm within family × scenario), `none` (matched MDD and the references against the Stage 4 counterparts, label `s4_trigger (k=…)`), `validation (descriptive)`. Stage 6 rows: families `H7-SR-U`, `H7-SR-V`, `H7-ES-U`, `H7-ES-V` (12 tests each), `H7-SL-SR`, `H7-SL-ES` (9 each; the SL-1.0 rows there have `sample` = `own (grid cell)`) per decision scenario; `none` (matched-vol MDD and the reference rows, with baseline labels `vtm_ew (k=…)`, `s4_vix_trigger (k=…)`, `tradable (S6-0nn)`); `validation (descriptive)`. Reference rows carry the S6 variant's ID | months by realization date |
| `strategy_verdicts.csv` | 12 `S6-` rows (104 in total), plus 12 Stage 6b rows with `hypothesis` = `H7X`, `channel` = `trigger` (116 in total); Stage 6 rows: `hypothesis` = `H7`, `channel` = `vol_targeting`, `trigger` or `stop_loss`, tail claim at matched volatility against both baselines (D6.12) | summary |
| `variant_log.csv` | 30 rows `S6-001` to `S6-030`, `stage` = 6, description tags `[H7-vt]`, `[H7-trigger]`, `[H7-stop]`, `[H7-stop grid]`, `[H7-diagnostic SC]`; key metrics net D2.1 0.5x with the D2.2 1x Sharpe. Running total 287 after Stage 6. Stage 6b appends S6-031 to S6-042 (tag `[H7X-trigger]`, `origin` = `grid`, `mechanism` = `ex-ante`); running total 299 | — |
| `strategy_tests__v2_20261222.csv`, `strategy_verdicts__v2_20261222.csv`, `variant_log__v2_20261222.csv` | The Stage 5b versions (2,988, 92 and 257 rows), kept before notebook 11 first wrote ([P6.3]) | — |
| `strategy_tests__v3_20261222.csv`, `strategy_verdicts__v3_20261222.csv`, `variant_log__v3_20261222.csv` | The Stage 6 versions (4,257, 104 and 287 rows), kept before the Stage 6b rerun | — |
| `daily_rm_*__v1_20261222.csv` (8 tables) and `stage6_variant_metrics__v1_20261222.csv` | The Stage 6 versions of the tables that gain rows in Stage 6b; check 14 compares the Stage 6 rows against them | — |

**Families and counts (D6.12).** Per decision scenario (`d21_0.5x`, `d22_1x`): H7-SR-U 12, H7-SR-V 12, H7-ES-U 12, H7-ES-V 12, H7-SL-SR 9, H7-SL-ES 9. Stage 6b: H7X-SR-U 12, H7X-SR-V 12, H7X-ES-U 12, H7X-ES-V 12. `d21_1x` rows are information (no $q$).

**Figures.** `11_timing_engine.png`, `11_cumulative_net.png`, `11_scales_in_episodes.png`, `11_vt_2x2.png`, `11_crash_month_differences.png` (Stage 6), and `11_daily_triggers_extension.png` (Stage 6b, [P6.28]): per universe, additive cumulative net (D2.1 0.5x) returns of the five daily triggers (VIX-D and the four D6.19 triggers) and their Stage 4 month-end versions, with the unscaled baseline; each series from its own first month, realization-dated.

## 15. Stage 7a tables (notebook 12: freeze record, deflated Sharpe ratios, evaluation-period data checks)

Notebook 12 is the first notebook that loads evaluation-period data (2021-07-01 to 2026-06-30), with `load_processed(name, include_evaluation=True)`, for `fx_daily`, `fx_month_end`, `options_daily`, `rates_daily` and the three benchmark columns of `macro_daily` only (D7.9). **It computes no evaluation-period return of any currency, portfolio or strategy** (its check 2 scans every table below). The tables describe availability, quote quality and data screens; the only evaluation-period price changes saved are the spot changes of D3.2 hit rows (none in this run).

| Table | Content | Date convention |
|---|---|---|
| `freeze_candidates.csv` | One row per Stage 7 series (18): `role` (`primary`, `secondary`, `baseline`), `ids`, `universe`, `name`, `specification` (one line), `claim`, `family` (`EVAL-PRIMARY`, `EVAL-SECONDARY`, `none`), `required_baselines`, `expected_sign`, `stated_in_advance` (D7.3, D7.4), `origin`, `mechanism`, `variant_log_description` (from `variant_log.csv`) | — |
| `freeze_families.csv` | The three families of D7.6: `family`, `tests_per_scenario` (7, 9, 10), `tests`, `decision_scenarios`, `information_scenario`, `test_method`, `correction`, `verdict_labels` | — |
| `freeze_dsr.csv` | Deflated Sharpe ratios (D7.7) of the 10 candidates and the 6 G10/EM/Combined baselines: `series`, `role`, `name`, `scenario` (`d21_0.5x`), `first_month`, `last_month` (realization dates 2008-02-29 to 2021-06-30), `months` (161), `sharpe_monthly`, `sharpe_annualized`, `skewness`, `kurtosis` (non-excess), `n_trials` (299), `sharpe_variance_V` (0.002777, from the monthly discovery Sharpe ratios of the 237 tradable Stage 4 to 6 variants), `sr0_monthly`, `sr0_annualized`, `dsr` | realization dates, pre-evaluation only |
| `eval_check_fx_coverage.csv` | Per panel code × instrument (SPOT, FWD_1M, FWD_3M; 90 rows): `first_eval_date`, `last_eval_date`, `eval_weekdays_with_last`, `coverage_last`, `coverage_bid_ask` (shares of the 1,304 evaluation weekdays), `month_ends_present`, `month_end_fallbacks`, `month_ends_missing` (of the 60 evaluation month-ends, D0.6), `ends_before_2026_06_30`, `coverage_below_90pct`, `flag` | evaluation weekdays and month-ends |
| `eval_check_quotes.csv` | Per panel code × instrument: `rows`, `crossed` and `crossed_share` (D0.8 `bid_ask_crossed`), `share_last_inside` and `share_last_near` (PX_LAST inside, or within half a spread of, the bid-ask range), each with suffix `_eval` (2021-07-01 to 2026-06-30) and `_pre` (to 2021-06-30) | — |
| `eval_check_stale_runs.csv` | Per series (spot of every code; 1M and 3M forward points rebuilt with `data.raw_points_from_outright`): `ticker`, `n_obs_pre`, `share_in_runs_pre` (Stage 0 definition), `n_obs_eval`, `runs_touching_eval`, `eval_obs_in_runs`, `share_in_runs_eval`, `longest_eval_run` with start and end, `flag_share` (eval share > 2 × pre share and > 5%), `flag_long_run` (run ≥ 20 observations) | a run counts towards the evaluation with its observations dated ≥ 2021-07-01 |
| `eval_check_scale_breaks.csv` | Per currency (29): `level_breaks_1M`, `level_breaks_3M`, `joint_breaks` (space-separated `YYYY-MM`; notebook 01 Step C rule via `data.level_breaks`, `data.joint_breaks`, on month-ends 2021-06-30 to 2026-06-30), `eval_months_both`, `corr_1M_3M`, `median_abs_gap_1M_3M_pp`, `max_abs_implied_1M_pp`, `point_scale`, `flag_joint_break` | month-end dates; 2021-06-30 is the base month only |
| `eval_check_bad_prints.csv` | D3.2 hits dated 2021-06-30 or later (screen panel 2021-01-01 to 2026-06-30, not saved): `currency`, `date`, `next_date`, `period`, `r_d`, `r_next`, `sigma_hat`, `ratio`, `reversal`, `on_source_date`, `strategy_member_on_date`. **Empty in this run** (header only) | `date` = day of the suspect print |
| `eval_check_zero_spread_diagnosis.csv` | The D2.4 `diagnosis_summary` on the zero-spread days dated ≥ 2021-07-01 (same columns as `zero_spread_diagnosis.csv`, plus `eval_days_with_quotes`): 11 currency-components, all with the artifact verdict | evaluation weekdays |
| `eval_check_trade_day_quotes.csv` | Per strategy currency: counts over the 60 evaluation month-end source dates of `spot_missing`, `spot_zero`, `spot_crossed`, `forward_missing`, `points_zero`, `points_negative`, `forward_crossed`, and `currency_months_with_a_problem` | FX source dates (D0.6) |
| `eval_check_spread_levels.csv` | Per strategy currency × component (`spot`, `forward_1M`): days and median quoted log half-spread (bp) over validation (2018-07-01 to 2021-06-30) and evaluation, `ratio_eval_to_validation`, `flag` (ratio > 2 or < 0.5; D2.9) | — |
| `eval_cip_gap_rate_coverage.csv` | Every rate used in the evaluation CIP screen: `tenor`, `currency` (or USD), `ticker`, `substitute` (SOFR OIS or a D7.8 OIS substitute), `first_eval_date`, `last_eval_date`, `eval_weekday_coverage`, `stops_before_last_month` | — |
| `eval_cip_gap_monthly.csv` | Per currency (26 at 3M, IDR and MXN at 1M) × evaluation month (60): `local_rate_1M`, `usd_rate_1M`, `local_rate_3M`, `usd_rate_3M`, `n_days_1M`, `n_days_3M`, `g_bar_1M`, `g_bar_3M` (median daily gap, pp), `d_1M`, `d_3M` (deviation from the currency's evaluation-period median), `normal_level_c_3M`, `abs_dev_G_prime_3M` (median of $\lvert g_d - c\rvert$), `screenable_1M`, `screenable_3M` (False after the month in which a rate stops) | `month` = calendar month `YYYY-MM` |
| `eval_cip_gap_episodes.csv` | D0.12 episodes at 3M (10): `currency`, `start`, `end`, `n_months`, `peak_abs_d_pp`, `peak_sign`, `local_rate`, `usd_rate`, `normal_level_c_pp`, `reentry_month_end_if_class_A` (`data.cip_reentry_month`), `likely_cause`, `proposed_class` (A, B or C), `class_reason`, `theo_decision` (empty until Theo decides, D7.2) | months `YYYY-MM`; re-entry is a month-end date |
| `eval_check_options.csv` | Long, column `table`: `currency` rows (21 options currencies: `atm_missing_months`, `atm_fallback_months` at the 60 month-ends via `signals.options_at_source_date`, D3.5; stale-run shares of the daily 1M ATM vol, pre and eval) and `cross_section` rows (G10, EM-options, Pooled: `members`, `min_currencies_with_atm`, `months_below_8`, `months_below_8_list`) | evaluation month-ends |
| `eval_check_benchmarks.csv` | The three carry benchmarks: `column`, `ticker`, `eval_weekdays_with_value`, `eval_distinct_values`, `last_change_date`, `first_eval_date`, `last_eval_date`, `status` (`frozen` or `live`). No benchmark return | — |
| `eval_check_membership.csv` | Per evaluation month-end × universe (240 rows): `k`, `members` (`currency_metadata.csv`), `valid_carry` (spot and 1M forward month-end price on the source date), `members_without_valid_carry`, `below_2k` | `month_end` = formation month-end |

**Figures.** `12_implied_differentials_eval.png` (implied 1M and 3M differentials at month-ends, 2021-06 to 2026-06, strategy currencies), `12_half_spreads_eval.png` (monthly median quoted half-spreads by group, spot and 1M forward, 2016-01 to 2026-06, with 2016-09-21 and 2021-07-01 marked), `12_cip_gap_monthly_eval.png` ($d_m$ at 3M, ±1.5 pp band, episodes and not-screenable months shaded).

**New `src/data.py` functions (Stage 7a, append only).** `raw_points_from_outright`, `implied_differential_pp`, `level_breaks`, `joint_breaks`, `find_cip_episodes`, `cip_reentry_month` (the notebook 01 screen logic, unchanged; checks 4 to 6 of notebook 12 compare them with the Stage 0 outputs), and `assign_period_with_evaluation` (labels dates from 2021-07-01 to 2026-06-30 `evaluation`; `assign_period` is unchanged and still raises for them).

## 16. Stage 7b tables (notebook 13: the single evaluation run)

Notebook 13 loads `fx_daily`, `fx_month_end`, `options_daily` and `macro_monthly` with `load_processed(name, include_evaluation=True)` (D7.9). It rebuilds every frozen series with the `src/` functions and runs the D7.3 to D7.6 tests once on the 60 evaluation months.
- **Dates.** Realization months run from 2021-07-30 to 2026-06-30; formation dates run from 2021-06-30 to 2026-05-29 (D1.12).
- **Shared tables.** `strategy_tests.csv`, `strategy_verdicts.csv`, `variant_log.csv` and `test_log.csv` are not written. No `S7-` ID exists.
- **Labels.** Every row carries its period (`evaluation`) and its role (`primary`, `secondary`, `baseline`). Secondary rows carry `label` = `exploratory`.
- **Scenarios.** `gross`, `d21_0.5x` (primary), `d22_1x`, `d21_1x` (upper bound, no $q$) and `d21_2x` (baselines only, = 2 × the D2.1 1x cost).
- **Baseline IDs.** `baseline_{universe}_{unscaled|vol_targeted}`, mapped to S1-001 to S1-004 and S1-029 to S1-032.

| Table | Content | Date convention |
|---|---|---|
| `evaluation_regression_check.csv` | One row per regression check: `series`, `quantity`, `table_compared`, `months`, `max_abs_diff`, `result` (PASS if ≤ $10^{-12}$; $10^{-10}$ for metrics). 113 rows, all PASS: baseline weights, returns and costs; candidate returns, decisions, scales; Stage 3 targets, HAR regressors, option signals, Fama-MacBeth series and Clark-West reference rows | months up to 2021-06 |
| `evaluation_returns_monthly.csv` | `realization_date`, `variant_id` (the 10 candidate IDs and the 8 baseline IDs), `scenario`, `gross_return`, `cost`, `cost_intra` (Stage 6 intra-month cost; 0 otherwise), `net_return`, `role`. Additive monthly log returns | realization month-end, 2021-07-30 to 2026-06-30 |
| `evaluation_metrics.csv` | Per series × scenario × `basis` (`native`; `matched_vs_unscaled`, `matched_vs_vol_targeted` with `lambda` from the evaluation months): `n_months`, `ann_return`, `ann_vol`, `sharpe`, `sharpe_se`, `max_drawdown`, `es95` (`metrics.expected_shortfall` as frozen; with 60 months it averages 4 months, `es95_n_tail`), `es95_worst3` (D7.6: the worst 3 months), `skew`, `worst_month`, `worst_month_date`, `es90` (6 months), `mean_cost_annual`, `mean_cost_intra_annual`, `turnover_annual`, `mean_gross_exposure`, `mean_scale`, `family`, `label` | realization months |
| `evaluation_baselines.csv` | The 8 baselines: `s1_id`, `ann_gross_return`, `ann_cost_d21_1x`, `breakeven_multiplier` (D2.3; empty with a note when the gross mean is ≤ 0), `actual_round_trip_bp_per_unit_month`, `breakeven_round_trip_bp_per_unit_month`, `sharpe_gross`, `sharpe_d21_0.5x`, `sharpe_d22_1x`, `sharpe_d21_1x`, `sharpe_d21_2x`; for the EM and Combined unscaled baselines, the comparison with FXCTEM8 (`fxctem8_months`, `fxctem8_corr_gross`, `fxctem8_zero_return_months`, `fxctem8_sharpe`) | realization months |
| `evaluation_tests.csv` | 165 rows. `family` `EVAL-PRIMARY` (7 per scenario), `EVAL-SECONDARY` (9) or `none`. `statistic`: `sharpe_diff` (annualized), `es95_diff_matched` and `es90_diff_matched` (monthly log-return units; positive = smaller tail loss), `mdd_diff_matched` (positive = smaller drawdown), `mean_net_return` (REV12, Newey-West $t$, `nw_lag`). Bootstrap fields `block_length` (6), `n_boot` (4,999), `seed` (20261220), `n_identical_paths`; `estimate`, `se`, `p_value` (two-sided), `ci90_low`, `ci90_high`, `t_stat`; `bh_q`, `holm_p`, `bh_q_le_0.05`, `bh_q_le_0.10` (within family × decision scenario; empty for `d21_1x` and family `none`); `discovery_estimate` (recomputed from the rebuilt series), `direction` (`same sign as discovery` or `reversed`) | test window 2021-07 to 2026-06 |
| `evaluation_verdicts.csv` | One row per candidate (10): `claim` (`sharpe`, `tail`, `mean`), `required_baselines`, `verdict` (`confirmed`, `cost-dependent`, `not confirmed`; D7.6), `directions`, `d7_1_reading` (the D7.1 reading; corrected by post-run fix 1), `stated_in_advance`, `label`, and per scenario × baseline the estimates, $q$-values and conditions used by `stats.evaluation_verdict` | — |
| `evaluation_forecast_tests.csv` | EVAL-H3 (10 rows). `level` `portfolio`: HAR against the expanding historical mean of log plain RV, Clark-West (one-sided, `nw_lag`), `oos_r2`, and (reported, not tested) `mse_har`, `mse_mean`, `mse_d16`, `qlike_har`, `qlike_mean`, `qlike_d16`; `first_formation`, `last_formation`, `first_n_train`. `level` `currency`: Fama-MacBeth (a) of next-month log RV on HAR terms and 1M ATM or VRP (`estimate`, `se`, `t_stat`, `avg_cross_section`, `singular_months_dropped`). Both: `stage3_estimate`, `stage3_t`, `stage3_oos_r2`, `stage3_reference`, `bh_q`, `holm_p`, `bh_q_le_0.10`, `verdict`, `direction` | realization months 2021-07 to 2026-06 |
| `evaluation_stress_episodes.csv` | Per series × basis × scenario (`gross`, `d21_0.5x`) × episode (2022-01 to 2022-12, 2024-08, 2025-04; D7.10): `n_months`, `cumulative` (sum of monthly log returns), `worst_month`, `worst_month_date`, `max_drawdown` (inside the episode), `lambda` | realization months |

**Figures.** `13_cumulative_eval.png`, `13_test_intervals.png`, `13_h3_replication.png` (Section 16 of the artifact registry).

**Commits of the single run (P7.18).**
- `a997718`: code frozen in blind mode, with inputs cut at 2021-06-30.
- `1a9d1a6`: the run; it differs from `a997718` only in the switch.
- `4fec795`: the result text (markdown only).
- `28c2dff`: post-run fix 1 (the `d7_1_reading` text).

## 17. Stage 7b tables (notebook 14: project summary)

Notebook 14 reads committed tables only (no `load_processed`, no `data/`).

| Table | Content | Date convention |
|---|---|---|
| `summary_hypotheses.csv` | One row per hypothesis H1 to H7: `statement` (outline 5.3), `tested in`, `discovery / validation result` (Stage 3 and 5 family counts at $q \le 0.05$, or Stage 4 to 6 verdict counts), `evaluation` (EVAL-H3 count, or the candidates' evaluation verdicts with their role) | — |
| `summary_logic_chain.csv` | The seven steps of the logic chain (`docs/handoff_notes.md`): `statement`, `before Stage 7`, `evaluation (2021-07 to 2026-06)` | — |
| `summary_totals.csv` | `item`, `count`: variants (299), strategy-test rows (4,905) and verdict rows (116, 0 supported) before Stage 7; `test_log.csv` rows (2,240); evaluation test rows (165), family tests on the two decision scenarios (32), verdicts (10, 0 confirmed), EVAL-H3 tests (10, 9 confirmed) | — |

**Figures.** `14_baselines_full_sample.png` (pre-evaluation months from `net_returns_monthly.csv`, evaluation months from `evaluation_returns_monthly.csv`), `14_primary_three_periods.png`, `14_h3_replication.png`, `14_counts_by_stage.png`.

## 18. Summary-stage support tables (notebook 15, [P8.1])

Descriptive per-currency tables of the eight carry baselines: S1-001 to S1-004 (`unscaled`) and S1-029 to S1-032 (`vol_targeted`, D1.6: 63-day sample vol target, $\sigma^*$ = discovery value, cap 2), in G10, EM, Combined and Options. They contain no test, ranking or claim and support no decision. ([P8.1] asked for a "Section 15"; Sections 15 to 17 already existed, so this is Section 18.)

**Sources.** Weights come from `carry_rank_weights` (via `run_carry_baseline`) and `run_vol_target`. D2.1 costs are the per-position costs returned by `full_round_trip_costs`, and D2.2 costs are the per-currency costs returned by `trading_realistic_costs`; both go through `strategy_net_returns`. Inputs are loaded with the default guard (nothing after 2021-06-30), except for the evaluation file.

**Dating.**
- `formation_date` is month-end $t$ (weights, scale, carry).
- `realization_date` is month-end $t+1$ (return, contribution, cost) (D1.12).
- `period` is the period of the realization date (D0.2).

**Units.**
- Returns, contributions and costs are monthly log-return units of the portfolio, unless the column name says `bp` or `ann_`. `ann_` means 12 × the monthly mean.
- Carry is in monthly log units: $c = \log S - \log F_{1M}$.

| Table | One row per | Columns |
|---|---|---|
| `summary_currency_contribution_monthly.csv` (Table 1) | universe × variant × formation month × currency with a non-zero weight (paired months only: realization 2007-02 to 2021-06; vol-targeted from 2007-05) | `universe`, `variant`, `formation_date`, `realization_date`, `period`, `currency`, `leg` (long/short), `scale` ($s_t$; 1 for unscaled), `weight` (scaled, $s_t w^0_{i,t}$), `carry_t`, `currency_return` ($r_{i,t+1} = \log S_{t+1} - \log F_t$), `gross_contribution` (weight × currency_return), `cost_d21_0.5x` ($0.5\,|w|(h^F_t + h^S_{t+1})$, with $h^S$ on the exit day for a D1.7 early exit), `cost_d22_1x` (the D2.2 cost assigned to the currency and month), `net_contribution_d21_0.5x`, `exit_date` (D1.7 early exit, else empty) |
| `summary_currency_performance.csv` (Table 2) | universe × variant × currency × period (discovery, validation, discovery+validation), for every currency that was a member at $t$ in at least one portfolio month of the period | `portfolio_months` $N$, `months_in_universe`, `months_in_portfolio`, `n_long`, `n_short`, `share_long`, `share_short` (÷ months_in_universe), `mean_carry_when_long/short`, `mean_return_when_long/short` (unweighted $r_{i,t+1}$), `hit_rate` (share of held months with positive gross contribution), `ann_gross_contribution`, `ann_net_contribution_d21_0.5x`, `ann_cost_d21_0.5x` ($12/N \times$ the sum over held months), `share_of_gross`, `share_of_cost` (÷ the portfolio's annualized gross return and D2.1 0.5x cost), `worst_month_contribution`, `worst_month_date` (most negative gross contribution over held months) |
| `summary_currency_costs_by_year.csv` (Table 3) | universe × variant × currency × calendar year of the realization date, for every currency-year with a held position or a D2.2 closing trade | `year`, `months_held`, `mean_half_spread_fwd_bp`, `mean_half_spread_spot_bp` (means of $h^F_t$ and $h^S_{t+1}$ at 1x over the held positions: `h_effective` on the D2.1 trade days), `cost_d21_0.5x_bp_of_portfolio`, `cost_d22_1x_bp_of_portfolio` ($10^4$ × the sum of the monthly cost contributions in the year; D2.2 includes closing trades) |
| `summary_weights_all_baselines.csv` (Table 4) | universe × variant × formation month × currency with a non-zero weight, formation 2007-01 to 2021-06 (vol-targeted from 2007-04) | `formation_date`, `universe`, `variant`, `currency`, `leg`, `scale`, `weight` (scaled), `unscaled_weight` ($\pm 1/k_t$). The rows dated 2021-06-30 have no outcome before the evaluation period |
| `summary_currency_performance_evaluation_descriptive.csv` | as Table 2, with `period` = `evaluation` (60 realization months, 2021-07-30 to 2026-06-30) | Table 2's columns plus `descriptive_only` (always True) |

**Conventions.**
- **Not held means zero.** A currency contributes 0 in months when it is not held. Annualized contributions therefore average over all $N$ portfolio months, and summed over currencies they equal the portfolio's `ann_return` in `net_performance.csv`: sample `full` for unscaled, and `common` (its own months) for vol-targeted.
- **D2.2 closing trades.** The month in which a currency leaves the portfolio pays a D2.2 closing cost while its weight at $t$ is 0. Table 1 lists only non-zero weights, so these costs have no Table 1 row and appear only in Table 3. Summed over currencies, Table 1's `cost_d22_1x` equals the portfolio D2.2 cost minus these closing trades.
- **Evaluation file.** No evaluation weight file exists: notebook 13 built its weights in memory. Notebook 15 rebuilds them with notebook 13's functions and inputs, including the D7.14 zero-spread components from 2021-07-01, and checks them against `evaluation_returns_monthly.csv` before use. The file is outside every test family.
