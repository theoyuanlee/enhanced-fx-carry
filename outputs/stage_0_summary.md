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
| EM (18) | BRL, CLP, CNH (from 2010-08), COP, HUF, IDR, ILS, INR, KRW, MXN, MYR, PEN, PHP, PLN, SGD, THB, TRY, ZAR |
| Excluded | HKD, DKK, CNY (+ PHP_PPN), kept in processed data |
| Options universe (21) | 9 G10 + BRL, CNH (from 2011-02), HUF, ILS, INR, KRW, MXN, PLN, SGD, THB, TRY, ZAR |
| Option instruments | ATM vol, 25D RR, 10D RR, 25D BF, 10D BF; tenors 1W, 1M, 3M, 6M, 1Y; vol points |
| Forwards | points (never outright); 1W (G10 file only), 1M, 3M, 6M, 12M; NDFs: BRL, CLP, COP, IDR, INR, KRW, PEN (+ PHP_PPN) |
| Macro, daily (37) | **Equity:** SPX, NDX, RTY, MSCI World, MSCI EM. **Volatility:** VIX, MOVE, JPM FX vol (global, G7, EM). **FX:** DXY. **Commodities:** BCOM, WTI, Brent, copper, gold. **US rates:** UST 2Y, 10Y, 2s10s, 3M bill, fed funds (lag 1d), SOFR (lag 1d, from 2018-04). **Foreign 2Y/10Y yields:** AU, CA, DE, JP, UK. **Credit and conditions:** EMBI Global spread, Bloomberg US FCI. **Carry benchmarks:** DB G10 Harvest, DB Balanced Harvest, Bloomberg EM-8 carry |
| Macro, low frequency (4) | CPI YoY, CPI NSA, M2 YoY (monthly, lag 1 month), nominal GDP (quarterly, lag 2 months, single vintage) |
| Frequencies | daily (FX, options, market, rates), monthly, quarterly |
| Sample | 2007-01-01 to 2026-06-30 (234 months) |
| Proposed split | discovery 2007-01 to 2018-06 (138 months, 59.0%); validation 2018-07 to 2021-06 (36, 15.4%); evaluation 2021-07 to 2026-06 (60, 25.6%) |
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
