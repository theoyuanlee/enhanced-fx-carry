# Stage 0 summary: repository setup, data inventory, design lock

**Date:** 2026-12-18. **Status:** complete, waiting for Theo's review. Stage 1 has not been started.

## 1. What was done

- **Repository.** Set up the folders, `src/` modules, pinned requirements, README and `.gitignore`, plus an empty variant log.
- **Notebook 00 (`notebooks/00_data_inventory.ipynb`).** Inventoried the 13 raw parquet files exactly as delivered: rows, types, parse failures, date ranges, coverage, duplicates, weekend rows and series identities.
- **Notebook 01 (`notebooks/01_data_cleaning.ipynb`):**
  - defined the calendar and month-end rule;
  - derived and verified the forward-point scale of every forward family;
  - verified the NDF ticker mapping;
  - converted all FX quotes to USD per foreign with the correct bid/ask handling;
  - sign-aligned the risk reversals;
  - proposed universes;
  - de-duplicated the macro series and applied publication lags;
  - organized the rate series;
  - saved six processed panels.
- **Documentation.** Wrote the data dictionary, methods notes, artifact registry, and a Stage 0 decision-log entry in which every item is PROPOSED.

No returns, portfolios or strategy metrics were computed. Every value-based check used data up to 2021-06-30 only.

## 2. Gate facts

| Item | Fact |
|---|---|
| Raw currencies | 30 spot currencies (11 in the G10 file, 19 in the EM file) + 1 reference-only forward series (PHP_PPN) |
| G10 (9) | AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK |
| EM (18) | BRL, CLP, CNH (from 2010-08-31), COP, HUF, IDR, ILS, INR, KRW, MXN, MYR, PEN, PHP, PLN, SGD, THB (from 2009-07-31, D0.11 revised), TRY, ZAR |
| Excluded | HKD, DKK, CNY (+ PHP_PPN), kept in processed data |
| Options universe (21) | 9 G10 + BRL, CNH (from 2011-02-28), HUF, ILS, INR, KRW, MXN, PLN, SGD, THB (from 2009-07-31), TRY, ZAR |
| Universe sizes (G10 / EM / combined / options) | 2007-01-31: 9 / 16 / 25 / 19; 2009-06-30: 9 / 16 / 25 / 19; 2009-07-31 (THB enters): 9 / 17 / 26 / 20; 2010-08-31 (CNH enters): 9 / 18 / 27 / 20; 2011-02-28 (CNH options): 9 / 18 / 27 / 21; 2021-06-30: 9 / 18 / 27 / 21 |
| Robustness checks (Stage 1) | MYR dropped from 2016-11-30; PEN dropped; CHF floor months 2011-09 to 2015-01 excluded; THB from 2008-05-30 (diagnostic only, not tradable) |
| Option instruments | ATM vol, 25D RR, 10D RR, 25D BF, 10D BF; tenors 1W, 1M, 3M, 6M, 1Y; vol points |
| Forwards | points (never outright); 1W (G10 file only), 1M, 3M, 6M, 12M; NDFs: BRL, CLP, COP, IDR, INR, KRW, PEN (+ PHP_PPN) |
| Macro, daily (37) | **Equity:** SPX, NDX, RTY, MSCI World, MSCI EM. **Volatility:** VIX, MOVE, JPM FX vol (global, G7, EM). **FX:** DXY. **Commodities:** BCOM, WTI, Brent, copper, gold. **US rates:** UST 2Y, 10Y, 2s10s, 3M bill, fed funds (lag 1d), SOFR (lag 1d, from 2018-04). **Foreign 2Y/10Y yields:** AU, CA, DE, JP, UK. **Credit and conditions:** EMBI Global spread, Bloomberg US FCI. **Carry benchmarks:** DB G10 Harvest, DB Balanced Harvest, Bloomberg EM-8 carry |
| Macro, low frequency (4) | CPI YoY, CPI NSA, M2 YoY (monthly, lag 1 month), nominal GDP (quarterly, lag 2 months, single vintage) |
| Frequencies | daily (FX, options, market, rates), monthly, quarterly |
| Sample | 2007-01-01 to 2026-06-30 (234 months) |
| Split (LOCKED, D0.1) | discovery 2007-01 to 2018-06 (138 months, 59.0%); validation 2018-07 to 2021-06 (36, 15.4%); evaluation 2021-07 to 2026-06 (60, 25.6%) |
| Event data | none (no FOMC dates, surprises, fed funds futures) |

## 3. Key verification results

**Forward-point scales** (full table in `outputs/tables/forward_point_scales.csv`):

| Scale | Families |
|---|---|
| 10000 | AUD, CAD, CHF, DKK, EUR, GBP, HKD, NOK, NZD, SEK, BRL (BCN), CNH, ILS, MXN, MYR, PLN, PEN (PSN), SGD, TRY, ZAR |
| 100 | JPY, HUF, INR (IRN), THB |
| 1 | CLP (CHN), COP (CLN), IDR (IHO), KRW (KWO), PHP (PHP), PHP_PPN (PPN) |

- **Verdicts:** 25 verified, 5 verified with explained gap (CAD, CNH, KRW, PHP_PPN, PEN), 0 unresolved.
- **Consistency:** all tenors of each family pick the same scale, and there is no scale break over 2007-2021. The only joint 1M/3M breaks are KRW in 2008-09 (the NDF dislocation, which reverses) and PEN in 2012-05 (a dip near zero that recovers).
- **CIP gaps (median absolute, 3M):** G10 0.08 to 0.50 pp; NDF and offshore 0.43 to 1.41 pp. Never an order of magnitude.

**Worked examples (2012-12-31):**
- AUD: implied 2.84% against a policy differential of about 2.875 pp.
- BRL: implied 5.07% against about 7.125 pp. The gap is the usual offshore NDF discount.
- JPY inversion: bid < ask after the swap, and both match the vectorized result.

**NDF mapping** (`outputs/tables/ndf_mapping_check.csv`):
- The median forward/spot ratio is 1.0006 to 1.0062 for all 8 families.
- BCN=BRL, CHN=CLP, CLN=COP, IHO=IDR and KWO=KRW are verified by 2 or 3 tests.
- IRN=INR, PPN=PHP and PSN=PEN are supported by elimination plus the ratio test (only 1 of 3 discriminating tests picks them, because the tests are noisy).

**Quote direction and events:** all 11 checks pass on converted spot.
- **October 2008:** AUD −15.7%, KRW −6.5%.
- **CHF:** the EURCHF floor held (minimum 1.2007), and CHF rose 21.4% on 2015-01-15.
- **CNY and CNH, August 2015:** −2.9% and −3.9%.
- **GBP after the Brexit vote:** −8.1%.
- **TRY, August 2018:** −24.9%.
- **HKD:** stayed within 7.7498 to 7.8500.

**Risk-reversal sign checks:** 44 of 45 currency-episodes fit.
- The aligned RR rises for risk currencies in both 2008 and 2020, and falls for JPY in both.
- **CHF in 2008** is the only miss: +0.30 vol points where a fall was expected. A small change, and CHF fits in 2020.

**Sanity checks:** all 10 pass.

## 4. Issues encountered and how they were handled

1. **`FX_extra_data.xlsx` was not in `data/raw/`.** `ticker_manifest.csv` and `download_coverage_summary.csv` were there instead. The 13 parquet files match outline 8.1. The workbook question (notebook 00, Q5) was answered from the manifest. The outline's statement that the workbook values match the parquet files could not be re-checked.
2. **Not delivered although listed in the manifest:** CNY and INR deliverable forwards, `CLSWA`, `NIBOR12M`, `STIB12M`. None of them is needed.
3. **Crossed quotes.** 419 raw quotes have bid > ask (404 converted rows, 0.05%). Their bid and ask were set to missing and flagged in `bid_ask_crossed`; PX_LAST and mid were kept. One non-positive value (PHP_PPN 6M bid, 2008-11-06) was set to missing. This is a cleaning step, not a filter on returns.
4. **Two PHP forward families.**
   - `PHP{tenor}` is complete and tracks PHIREF closely, so it is used as the primary family.
   - `PPN{tenor}` is the NDF series. Its coverage collapses in 2017-2019, so it is kept as reference-only (`PHP_PPN`).
5. **PEN points are coarse and stale.** 68% to 75% of values are multiples of 5, 11% to 18% of observations sit in runs of 5+ identical values, and the longest run is 39 weekdays. The scale (10000) is still unambiguous on 125 month-ends.
6. **KWO and IHO use non-standard prefixes** (the usual NDF codes are KWN and IHN). Whether these are onshore or offshore quotes is unknown.
7. **ZAR 1M bid/ask missing 2007-09 to 2008-06** (PX_LAST present). For this reason the month-end date is chosen on PX_LAST availability, and `mid` can be missing at those month-ends.
8. **FEDL01 and SOFR are published the next morning.** They were stored lagged by one weekday, which goes beyond the prompt's list of lags.
9. **Benchmark identities are likely, not confirmed:** `DBHVG10U` (DB G10 Harvest), `DBHVBUSI` (DB Balanced Harvest) and `FXCTEM8` (Bloomberg EM-8 carry). The evidence is the ticker names plus carry-crash drawdowns of 37%, 28% and 29% in 2008. The EMBI spread is confirmed (151 to 891 bp, peak on 2008-10-24).
10. **13 rate tickers remain unknown or best-guess**, namely `PRBOPRB1/3/I` (PHP or PEN), `SDSOAA/C/F` (probably SGD SORA OIS), `BCSWAPD`, `CLTN30DS`, `COMM1YR`, `IDRE1MO`, `IHSWOOA`, `MPSW1A` and `MPSWC`. None is used beyond the CIP check.
11. **BRL and PEN CIP checks use policy rates** (Selic, BCRP) as proxies, because no matching onshore money-market rate was delivered. Their gaps (1.41 and 1.07 pp) are therefore rough.

## 5. Decisions that need Theo's judgment (recommendations in bold)

| Topic | Options | Recommendation |
|---|---|---|
| HKD | exclude / include | **Exclude** from all strategy universes (hard peg; carry ≈ HIBOR-LIBOR spread; spot hardly moves). Keep in data. |
| DKK | exclude / include | **Exclude** (ERM II peg to EUR; nearly a duplicate EUR position). Keep in data. |
| CNY | exclude / use CNH | **Exclude CNY** (no forwards); **include CNH from 2010-08** (options from 2011-02). |
| SGD | include / exclude | **Include**, flag the MAS basket band. SGD floats enough against USD, and its forwards are verified. |
| MYR | full sample / drop from 2016-11 | **Include the full sample with a flag.** Coverage falls to 23-45% for 2016-11 to 2017-02 but levels stay consistent. Run a robustness check that drops MYR from 2016-11. |
| PHP | PHP family / PPN family / exclude | **Use the PHP family**, PPN as reference only. Confirm whether the PHP family is onshore or offshore if possible. |
| PEN | include / exclude | **Include**, with a robustness check that drops PEN (noisy, stale points). |
| CHF floor 2011-09 to 2015-01 | keep / exclude months | **Keep and flag**. Stage 1 robustness check without the floor months. |
| Month-end rule | last weekday + 3-day backward fallback (implemented) / alternatives | **Keep the implemented rule.** One alternative is to rebalance a few days before month-end to avoid month-end liquidity effects; this is better treated as a Stage 1 rebalancing-day choice. |
| Month-end price | PX_LAST / mid | **Use mid for returns and signals where available, PX_LAST as a fallback**, and record the choice in Stage 1. |
| Publication lags | CPI/M2 1 month, GDP 2 months, FEDL01/SOFR 1 day | **Accept** (conservative). |
| Unresolved identities | benchmarks (likely), 13 rate tickers | **Accept the benchmark identities as likely.** Ignore the unknown rate tickers. |
| Sample split | keep / change | **Keep** the proposed dates. Coverage supports them. Note that rolling signals with a 24-month minimum start in 2009-01, so 2008 serves only as warm-up for them. |

## 6. Items deferred to later stages

- **Stage 1 baseline specification:**
  - number of currencies long and short ($k$);
  - weighting: equal, or rank or carry-proportional;
  - rebalancing day: month-end, or a few days before.
  - All must be fixed before Stage 1 runs.
- **Daily forward return method** (Stage 2 or 6). The data contain fixed-tenor outright forwards (1W, 1M, 3M, 6M, 12M), not the held contract as its maturity shortens. Two methods:
  - **(a) Spot return plus daily carry accrual,** $\Delta \log S_t + c_{t-1}/n_{\text{days}}$. This is feasible for every currency, but it ignores changes in the forward points.
  - **(b) Daily mark-to-market of the held forward.** This needs the forward at the remaining maturity, interpolated between spot and the 1W and 1M points. That is feasible for G10, which has 1W. For EM only spot and 1M are available, so the interpolation is coarser.
  - **Recommendation:** (a) as the default, (b) for G10 as a check.
- **FOMC dates for Stage 6** are not in the data and must be collected from the Federal Reserve website.
- **Stage 7, before any evaluation-period computation:** rerun the data-quality screens on 2021-07 to 2026-06:
  - stale runs and jumps;
  - forward-point scale consistency and breaks;
  - crossed quotes;
  - the RR sign check, if a stress episode exists;
  - the PHP and KRW coverage gaps.
- **LIBOR cessation (2021-2024).** Any evaluation-period CIP or rate-based analysis must use OIS or SOFR. PHIREF also stops in 2023-06.

## 7. Interpretations made

1. **Evaluation-period protocol versus CLAUDE.md.** CLAUDE.md says "never compute anything on the evaluation period … filter it out at load time in every notebook before Stage 7". The Stage 0 prompt explicitly allows two exceptions:
   - availability metadata on the full sample;
   - mechanical transformations on the full sample, saved but not shown.

   I followed the prompt's protocol as an explicit exception for Stage 0. What was computed on evaluation dates:
   - first and last dates, counts, coverage shares and heatmaps (availability only), bid > ask and non-positive counts, and fallback counts;
   - the processed panels themselves, which were saved but never printed, summarized or plotted.

   All value-based checks stop at 2021-06-30. From Stage 1 on, `load_processed()` enforces the CLAUDE.md rule.
2. **Month-end date chosen on PX_LAST, not mid.** The prompt says to "use the value on that date" without naming the field. PX_LAST is the most complete field, and choosing on mid would have lost 10 ZAR month-ends to missing bid/ask.
3. **Crossed bid/ask quotes were cleaned.** The prompt says not to modify data based on the stale screen, and that was respected. Crossed quotes are different: they are impossible quotes, and the prompt's check requires bid ≤ ask after conversion. They were set to missing and flagged, not dropped.
4. **Approximate policy rates.** The references at the four dates come from general knowledge of central-bank rates. They are labeled approximate and are used only to separate scales that differ by factors of 10.
5. **Scale method details.**
   - HKD and SGD have no date with a policy differential of at least 1 pp, so an absolute-error criterion was used for them.
   - Tenor consistency was tested against each currency's own 3M implied differential at all pre-evaluation month-ends, not only the four policy dates. The policy dates give too few usable observations at short tenors.
6. **USD rate for CIP:** USD LIBOR at the matching tenor, not T-bills, because T-bills carry a convenience premium.
7. **Weekend rows:** dropped for FX (ILS Sundays), options and the rate series stored on 7-day calendars. Kept for low-frequency macro stamps, which are period labels, not trading days.
8. **PHP_PPN** is kept as a separate reference-only panel code, so that both PHP families stay available for later checks.
9. **Prompt and CLAUDE.md conflicts:** none, other than item 1.

## Final `.gitignore`

```
# Bloomberg data stays local only (raw and processed)
data/

# Raw workbook must never be committed from anywhere in the repo
*.xlsx

# Jupyter and Python caches
.ipynb_checkpoints/
__pycache__/
*.pyc

# macOS
.DS_Store

# Virtual environments
.venv/
venv/
env/
.env/
```

## Commits

- `e60243b` setup;
- `d67d875` notebook 00 and `src/data.py`;
- `40d793f` notebook 01 and outputs;
- `e7c0671` docs and decision log;
- this summary.

---

# Revision 1 (2026-12-18)

## R1. What changed

- **Notebook 00 is organized by data category.** Steps 1 to 3 stay file-based (file list including the two metadata CSVs, structure, parsing, `inventory_files.csv`, the manifest check). Step 4 builds the **interim layer**. Steps 5 to 8 report FX spot and forwards, FX options, rates and macro, each read from its interim file. Step 9 builds the master series table. All Stage 0 findings and numbers were carried over.
- **Interim layer (D0.13).** Four files in `data/interim/` (local only):

  | File | Rows | Tickers | Removed |
  |---|---|---|---|
  | `fx_spot_forward_long.parquet` | 2,400,264 | 161 | none |
  | `fx_options_long.parquet` | 9,018,048 | 600 | none |
  | `rates_long.parquet` | 613,267 | 136 | 90 post-sample rows |
  | `macro_long.parquet` | 179,088 | 40 | 16 post-sample rows; 34,998 rows of the 7 duplicate tickers |

  The cross-file duplicate check moved here from notebook 01. Only the 7 expected tickers are duplicated, and they are identical on every pre-evaluation overlap day; the `macro_market_proxies_long` copies are removed. Row counts reconcile and there are no duplicate keys.
- **`series_master.csv`:** 937 rows, one per ticker (161 FX, 600 options, 136 rates, 40 macro), with a plain-English description of each. Identification confidence for the 176 macro and rate tickers: 88 confirmed, 75 likely, 13 unknown.
- **`src/data.py`:** `INTERIM_DIR`, `INTERIM_CATEGORIES` and `load_interim(category, include_evaluation=False)`. The docstring says later stages must not read the interim layer. The split comment now says LOCKED (D0.1).
- **Notebook 01** reads the four interim files. It calls `load_interim(..., include_evaluation=True)` only in the cells that build panels or metadata by mechanical transformation, each with a comment; every value-based check uses pre-evaluation data. The duplicate-handling code is gone (a markdown note points to notebook 00). Rate labels come from `series_master.csv`.
- **New in notebook 01:** the THB onshore/offshore section (D0.11), Step D2 (the CIP gap screen, D0.12), the membership columns in `currency_metadata.csv`, universe sizes by date, 4 new sanity checks (14 in total, all pass), and Section 6 (regression check).
- **Docs:** data dictionary (interim layer, master table, membership columns, THB), methods notes (onshore vs offshore markets; the time-series CIP gap screen), artifact registry, README, outline Section 8, and the two decision-log placeholders.

## R2. Regression check

The six Stage 0 panels were renamed `*__v1_20261218.parquet` before the rerun, then compared with the new panels.

| Panel | Rows | Same shape and columns | Differing cells |
|---|---|---|---|
| fx_daily | 792,544 | yes | 0 |
| fx_month_end | 37,459 | yes | 0 |
| options_daily | 603,250 | yes | 0 |
| macro_daily | 5,087 | yes | 0 |
| macro_monthly | 234 | yes | 0 |
| rates_daily | 607,165 | yes | 0 |

**One explained dtype difference.** In `macro_monthly` the four `_ref_period` columns are stored as `datetime64[ns]` instead of `datetime64[ms]`; the dates are identical. Cause: the macro interim file combines raw files whose dates are stored as `date32` (`global_risk`, `macro_market_proxies`) and as `timestamp[ns]` (`em_risk`, `fx_carry_benchmarks`), so the combined column has nanosecond resolution. In v1 the low-frequency series came from `macro_market_proxies` alone. This has no effect on values. I kept it rather than adding a cast whose only purpose would be to match the old storage unit.

**Tables:** `git diff` of the tables notebook 01 regenerates shows only the intended change: `currency_metadata.csv` (four new columns; THB's rule, flags and reason). Everything else is byte-identical.

## R3. THB start date (D0.11)

*Superseded in Revision 2: the revised D0.11 gives 2009-07-31 (see Revision 2 below). Kept here as the record of Revision 1.*

**$T_{\text{THB}}$ = 2008-05-30.**

| Month | $G_m$ (3M, pp) | $G_m$ (1M, pp) | Below 1.0? | 3-month condition |
|---|---|---|---|---|
| 2007-01 to 2007-12 | 2.7 to 10.3 | 3.0 to 12.9 | no | no |
| 2008-01 | 2.42 | 2.23 | no | no |
| 2008-02 | 2.49 | 3.18 | no | no |
| 2008-03 | 0.84 | 1.23 | yes | no |
| 2008-04 | 0.19 | 0.30 | yes | no |
| **2008-05** | **0.85** | 1.83 | yes | **yes** |
| 2008-06 | 2.69 | 3.08 | no | no |
| 2008-07 to 2009-04 | 1.1 to 4.0 | 1.1 to 3.0 | no | no |
| 2009-05 to 2009-12 | 0.10 to 0.65 | 0.14 to 0.84 | yes | yes from 2009-07 |

The first month-end with three consecutive months below 1.0 pp is 2008-05-30, later than the 2008-04-30 floor, so $T_{\text{THB}}$ = 2008-05-30. Reading the rule as "the first such month-end overall" or "the first one on or after the floor" gives the same date.

- **Size during the URR:** in 2007 the median forward-implied 3M differential was 4.35 pp, while THBFIX minus LIBOR was −1.02 pp (policy differential about −1.25 pp).
- **It closed quickly** after 2008-03-03: from 2008-03-04 to 2008-06-30 the implied differential was 0.38 pp against 0.44 pp onshore.
- **It was the offshore side that diverged.** THBFIX stayed close to onshore policy rates; only the forward ticker moved away.

## R4. CIP gap screen (D0.12)

The screen covers 26 currencies at 3M (9 G10, DKK, HKD and 15 EM including THB). IDR and MXN have only a 1M local rate and are reported for information. SGD (no local rate) and CNY (no forwards) are left out.

**33 episodes, all in EM currencies; none in G10, DKK or HKD.** In those currencies only DKK (−1.61 pp) and GBP (−1.59 pp) cross 1.5 pp, for a single month (2008-11).

| Class | Count | Episodes |
|---|---|---|
| A, inconsistent | 2 | THB 2007-01 to 2008-02 (handled by D0.11); **THB 2008-09 to 2009-04** |
| B, segmented but consistent | 25 | BRL 2011, 2021; CLP 2009; CNH 2010-12, 2013-14, 2015-16; COP 2007, 2010-11, 2011-12; INR (9 episodes, 2008 to 2021); PEN (6 episodes, 2007 to 2016); TRY 2020 |
| C, stress | 6 | CLP 2008; HUF 2008-09, 2011-12; KRW 2008-09, 2009; THB 2015 |

Full list with causes and class reasons: `outputs/tables/cip_gap_episodes.csv`; figure `outputs/figures/01_cip_gap_monthly_pre_eval.png`.

**Class-A proposal for Theo: THB 2008-09 to 2009-04** (peak $d_m$ = +3.8 pp; $G_m$ above 1 pp every month from 2008-06 to 2009-04).
- It is the same pair of tickers and the same mechanism as 2007: the limits on baht lending to non-residents stayed in place after the URR ended.
- In the 2008 crisis the offshore forward-implied yield again ran 2 to 4 pp above THBFIX.
- D0.11 sets a one-time start date, so THB stays included. The screen is report-only, so I changed nothing.
- **Recommendation:** keep the LOCKED start date for the main analysis. Add a Stage 1 robustness check that starts THB at **2009-07-31**, the next month-end at which the D0.11 three-month condition holds. The alternative is to exclude THB for 2008-06 to 2009-06 in the main universe, which needs a new decision.

**No other episode looks like class A.** In every other case either spot and forward come from the same market (CNH, deliverable EM), or the forward settles on the onshore fixing (NDFs: BRL, CLP, COP, INR, PEN). INR has the most episodes (9) because its NDF is compared with onshore OIS. For BRL and PEN the local rate is a policy rate, so part of each gap is the proxy lagging market rates.

## R5. Superseded files

Renamed and kept, marked in `docs/artifact_registry.md`:
- `inventory_series__v1_20261218.csv`: reference (superseded by `series_master.csv`).
- `rates_metadata__v1_20261218.csv`: reference (superseded by `series_master.csv`; the rate labels are now produced once, in notebook 00).
- `inventory_macro_rates__v1_20261218.csv`: reference (old version). The new `inventory_macro_rates.csv` has one row per ticker (176) with a `source_file` column.

`inventory_fx.csv`, `inventory_options.csv` and `inventory_macro_rates.csv` are kept, because they add information the master table does not have: bid/ask shares, per-tenor and per-instrument dates, and identification evidence. `macro_duplicates.csv` is now produced by notebook 00, with unchanged content. The six v1 processed panels are kept as reference ("pre-Revision-1, kept for the regression check").

## R6. Problems applying LOCKED rules, and interpretations

- **D0.11 applied as written.** The rule could be applied without improvising. Its result has a weakness that Theo should see: the gap reopened one month after $T_{\text{THB}}$ (2.69 pp in 2008-06). On 2008-05-30 itself the daily gap was already 2.73 pp, although the May median was 0.85 pp. The rule makes this a one-time start date, so it stays included; see the class-A proposal in R4.
- **D0.12 local rates.** I used the same local rates as the Step D CIP check. For BRL (Selic target) and PEN (BCRP reference rate) these are policy-rate proxies, for COP the DTF deposit rate, and for INR onshore OIS. The thresholds were applied exactly as written (1.5 pp, 3 consecutive calendar months, at 3M). A month with no data breaks a run. Episodes at 1M (IDR, MXN) are information only, because the rule is defined at 3M.
- **Classifying the episodes is a judgment.** It rests on known policy events (IOF taxes, Peruvian reserve requirements, Turkish swap limits, the PBoC's CNH squeeze, the 2008 USD funding squeeze). The causes in the episodes table are one-line explanations, not verified attributions.
- **Regression check on the full sample.** The comparison counts differing cells over all dates, including the evaluation period. Counting differences reveals nothing about evaluation-period values, so I treated it as allowed under the protocol; only counts are printed.
- **`include_from` definition.** For the currencies without a special rule, `include_from` is the first month-end with spot and 1M forward PX_LAST under the D0.6 month-end rule, computed on pre-evaluation data. That is 2007-01-31 for all of them. `options_from` is the later of `include_from` and the first month-end with a 1M ATM vol.
- **Decision-log headings.** The D0.11 and D0.12 headings also contained the placeholder text. I filled them ("start date 2008-05-30", "results filled in Revision 1") along with the two result lines. Nothing else in the decision log was changed.
- **Outline Section 8.** It describes the two metadata CSVs as `ticker_manifest.csv` (requested tickers and fields) and `download_coverage_summary.csv` (requested versus fetched counts per group).

## R7. Open items

- ~~For Theo: the THB 2008-09 to 2009-04 class-A proposal (R4).~~ Resolved in Revision 2: approved; THB starts 2009-07-31.
- **Unchanged:** whether the THB spot, PHP, KWO and IHO quotes are onshore or offshore (optional Bloomberg DES check; no rule depends on it).
- **Stage 7:** the CIP gap screen must be rerun on 2021-07 to 2026-06, together with the other data-quality screens, before any evaluation-period computation. USD LIBOR stops in 2023-2024, so the screen will need SOFR or OIS as the USD rate there.

Revision 1 does not start Stage 1.

---

# Revision 2 (2026-12-19)

## V1. What changed

- **THB start date** computed under the revised D0.11: **2009-07-31** (was 2008-05-30). The rule now also requires the start date to fall after THB's last approved class-A episode. Notebook 01 reads the episodes from `cip_gap_episodes.csv` rather than typing them in.
- **Cell order.** No cells had to move. The CIP gap screen (Step D2, Section 4.2) already runs before the THB section (Section 4.5). The order is now explained in markdown in both places.
- **Theo's episode decisions** are recorded in the new column `theo_decision` of `cip_gap_episodes.csv`. Both THB class-A episodes are approved and excluded; all 25 class-B and 6 class-C episodes are kept.
- **`currency_metadata.csv`:**
  - `proposed_group` is now `group`, and `proposed_inclusion_rule` is now `inclusion_rule`. No other column started with `proposed_`.
  - THB: `include_from` = `options_from` = 2009-07-31. Its `robustness_checks` reads "diagnostic only: start at 2008-05-30 (original D0.11 rule; includes inconsistent months, not tradable)". Its reason, inclusion rule and regime flags were updated.
  - The previous file is kept as `currency_metadata__v2_20261218.csv`.
- **`series_master.csv`:**
  - `weekday_coverage_px_last` is now missing for the 4 non-daily series: CPI YoY, CPI NSA and M2 YoY (monthly) and nominal GDP (quarterly).
  - 11 macro descriptions no longer repeat units. CPI NSA had the one nested bracket: "index level (index (1982-84=100))" is now "index level (1982-84=100)". Ten index series lost a redundant "(index)" suffix: the three carry benchmarks, BCOM, DXY, MSCI World, MSCI EM, Nasdaq-100, Russell 2000 and S&P 500.
  - Two new notebook 00 sanity checks pass: no nested brackets, and weekday coverage is missing exactly for the non-daily series.
- **THB figure:** a solid line at $T_{\text{THB}}$ = 2009-07-31; a dashed line at 2008-05-30 labelled "original rule (diagnostic check)"; both class-A episodes shaded.
- **Docs:** data dictionary (THB date, `group`, `theo_decision`, the weekday coverage note), a new methods note "Ex post data-quality exclusions", the artifact registry, and the notebook headers and closing summaries ("LOCKED (D0.11, revised in Revision 2)").

## V2. $T_{\text{THB}}$ = 2009-07-31

| Condition | Value |
|---|---|
| Floor | 2008-04-30 |
| THB's approved class-A episodes (from `cip_gap_episodes.csv`) | 2007-01 to 2008-02; 2008-09 to 2009-04, so $t$ must fall after 2009-04 |
| $G_m$ (3M) in 2009-05, 2009-06, 2009-07 | 0.553, 0.428, 0.274 pp (all below 1.0) |
| First month-end meeting all three conditions | **2009-07-31** |
| Original rule (Revision 1, superseded) | 2008-05-30: floor and three-month condition only |

This matches the date in the decision log. The gap story, from the monthly median absolute gap:

| Period | Gap |
|---|---|
| 2007 (URR in force) | 2.7 to 10.3 pp |
| 2008-03 to 2008-05 (URR removed on 2008-03-03) | collapses to 0.19 to 0.85 pp |
| 2008-06 to 2009-04 | reopens at 1.1 to 4.0 pp; median implied 3M differential 2.96 pp against 0.77 pp onshore |
| 2009-05 to 2009-12 | settles at 0.10 to 0.65 pp |

THB's first signal is formed at 2009-07-31; its first outcome is the August 2009 return.

**Universe sizes** (G10 / EM / combined / options):

| Month-end | G10 | EM | Combined | Options |
|---|---|---|---|---|
| 2007-01-31 | 9 | 16 | 25 | 19 |
| 2009-06-30 | 9 | 16 | 25 | 19 |
| 2009-07-31 (THB enters) | 9 | 17 | 26 | 20 |
| 2010-08-31 (CNH enters) | 9 | 18 | 27 | 20 |
| 2011-02-28 (CNH options) | 9 | 18 | 27 | 21 |
| 2021-06-30 | 9 | 18 | 27 | 21 |

## V3. Regression check

Both notebooks were rerun in order. The six processed panels still have **0 differing cells** against the `__v1_20261218` files: fx_daily (792,544 rows), fx_month_end (37,459), options_daily (603,250), macro_daily (5,087), macro_monthly (234) and rates_daily (607,165). The only difference is unchanged from Revision 1: the timestamp storage unit (ms → ns) of the four `_ref_period` columns in `macro_monthly`. All 14 notebook 01 sanity checks pass.

`git diff` after the rerun showed changes only in the intended outputs (plus the two notebooks). Column-level checks confirmed that `cip_gap_episodes.csv` and `thb_gap_monthly.csv` differ only by their new column, and that `currency_metadata.csv` differs only in the two renamed columns and the THB row. `cip_gap_monthly.csv`, `01_cip_gap_monthly_pre_eval.png` and every other table and figure are unchanged.

## V4. Changed files

- **Notebooks:** `notebooks/00_data_inventory.ipynb`, `notebooks/01_data_cleaning.ipynb`
- **Tables:**
  - `outputs/tables/currency_metadata.csv`
  - `outputs/tables/currency_metadata__v2_20261218.csv` (new: the Revision 1 version)
  - `outputs/tables/cip_gap_episodes.csv`
  - `outputs/tables/thb_gap_monthly.csv`
  - `outputs/tables/series_master.csv`
- **Figure:** `outputs/figures/01_thb_onshore_offshore_gap.png`
- **Docs:** `docs/data_dictionary.md`, `docs/methods_notes.md`, `docs/artifact_registry.md`, `outputs/stage_0_summary.md`
- **Not changed:** `docs/decision_log.md`, as instructed.

## V5. Problems and interpretations

- **No problem applying the revised D0.11.** The computed date equals the logged 2009-07-31.
- **"Approved" class-A episodes.** The THB rule uses episodes with `proposed_class` = A *and* a `theo_decision` that starts with "approved class A". Both THB episodes meet this, so the choice does not change the result. It makes the rule follow the decision log's wording ("approved class-A episodes").
- **`class_reason` of THB 2008-09 to 2009-04** still reads "proposed class A for Theo's decision". The prompt said not to change any column other than adding `theo_decision`, so the approval appears only in `theo_decision`.
- **Rates descriptions.** Five rate descriptions have two bracket groups in a row, such as "(best guess) (ceased 2024-12-31)". They do not repeat units, so I left them unchanged.

## V6. Open items

- Whether the THB spot, PHP, KWO and IHO quotes are onshore or offshore (optional Bloomberg DES check; no rule depends on it).
- **Stage 1:** run the THB diagnostic check (THB from 2008-05-30) next to the main result, together with the MYR, PEN and CHF robustness checks.
- **Stage 7:** the pre-commitment in D0.12. Rerun the screen on 2021-07 to 2026-06 with SOFR or OIS as the USD rate and the fixed thresholds, and get Theo's approval of each episode's class before any evaluation-period return is computed.

Revision 2 does not start Stage 1.
