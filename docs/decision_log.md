# Decision log

One entry per stage, in the format of `docs/outline.md` Section 7. Entries marked **PROPOSED** wait for Theo's confirmation. Theo edits them to **LOCKED** (or changes them) after review. Nothing marked PROPOSED should be treated as final.

---

## Stage 0: Repository setup, data inventory, design lock

**Date:** 2026-12-18

**What was done:**
- Set up the repository.
- Inventoried the 13 raw parquet files (notebook 00).
- Cleaned, converted and verified the FX, options, macro and rates data, and saved six processed panels (notebook 01).
- Wrote the data dictionary, methods notes and artifact registry.

No returns, portfolios or strategy metrics were computed.

**Key results** (value-based facts on 2007-01 to 2021-06 only; availability facts on the full sample):
- **Coverage:** 30 spot currencies, all daily from 2007-01. CNH starts 2010-08 and CNY has no forwards. 131 forward-point series, 24 option currencies, and 37 de-duplicated daily macro series plus 4 low-frequency ones.
- **Forward points:** every forward ticker holds forward points. The scales are 10000 (20 families), 100 (JPY, HUF, INR, THB) and 1 (CLP, COP, IDR, KRW, PHP, PHP-PPN). Verdicts: 25 verified, 5 verified with explained gap, 0 unresolved.
- **NDF mapping:** all 8 mappings accepted. BCN=BRL, CHN=CLP, CLN=COP, IHO=IDR and KWO=KRW are verified by tests. IRN=INR, PPN=PHP and PSN=PEN are supported by elimination plus a forward/spot ratio near 1.
- **Checks:** all 11 known-event checks and 44 of 45 RR sign checks pass, and all 10 sanity checks pass.

### Decisions and reasons

#### D0.1 Sample split (PROPOSED)

| Period | Months | Share of 234 months |
|---|---|---|
| Discovery: 2007-01 to 2018-06 | 138 | 59.0% |
| Validation: 2018-07 to 2021-06 | 36 | 15.4% |
| Evaluation: 2021-07 to 2026-06 | 60 | 25.6% |

The shares match the outline's targets (about 60 / 15 / 25). The split dates are stored in one place, `src/data.py` (`DISCOVERY_END`, `VALIDATION_START`, `VALIDATION_END`, `EVALUATION_START`, `SAMPLE_END`). `load_processed()` drops every date after 2021-06-30 unless `include_evaluation=True`.

#### D0.2 Boundary rule (PROPOSED)

An observation belongs to the period in which its **outcome is realized**:
- **Monthly returns.** A return $r_{t+1} = \log S_{t+1} - \log F_t$, formed at month-end $t$, belongs to the period that contains month $t+1$. Its signal is known at $t$, but its outcome is realized at $t+1$.
  - The **first** return in the sample is February 2007 (formed at end-January 2007).
  - The **last discovery** return is June 2018 (formed at end-May 2018). Discovery therefore has 137 monthly returns.
  - The **first validation** return is July 2018 (formed at end-June 2018). The **last validation** return is **June 2021, formed at the end of May 2021**. Validation has 36 monthly returns.
  - The **June 2021 month-end signal** has its outcome in July 2021, in the evaluation period. It has **no usable outcome before Stage 7**. Stages 1 to 6 may compute the end-June 2021 signal (all its inputs are dated by 2021-06-30), but must not pair it with a return.
  - Evaluation has 60 monthly returns, July 2021 to June 2026, the first formed at end-June 2021.
- **Daily data** belong to the period of their date.
- **Daily strategy returns:** a position decided at the close of day $t$ earns the return of day $t+1$, which belongs to the period of $t+1$.

#### D0.3 Warm-up for rolling signals (PROPOSED, informational)

Rolling signals need history before they exist. Take a 60-month z-score with a 24-month minimum:
- **Signals built from month-end levels** (for example carry, from 2007-01): the 24th observation is the **end of December 2008**. That is the first signal, and its first outcome is the **January 2009** return.
- **Signals built from monthly returns** (first return 2007-02): the 24th return is January 2009, so the first signal is at end-January 2009 and its first outcome is **February 2009**.

So the effective discovery sample for such signals is about **2009-01 to 2018-06 (114 return months)**, not 137. For **CNH** (forwards from 2010-08), the first full 24-month window closes at end-July 2012. For **CNH options** (from 2011-02), it closes at end-January 2013.

#### D0.4 Should the split dates change? (PROPOSED: no change)

All key series start in 2007-01, except CNH (2010-08 forwards, 2011-02 options) and SOFR (2018-04, not needed for signals). The coverage found does not argue for moving the dates.

One consideration: the warm-up shortens discovery for rolling signals to about 9.5 years, which includes the 2008 crisis only as warm-up. If Theo wants rolling-signal backtests to include the 2008 carry crash, the minimum window would have to be shorter (for example 12 months, giving a first signal at end-December 2007). That is a Stage 3 design choice, not a reason to move the split.

#### D0.5 Universes (PROPOSED)

- **G10 (9):** AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK.
- **EM (18):** BRL, CLP, CNH (from 2010-08), COP, HUF, IDR, ILS, INR, KRW, MXN, MYR, PEN, PHP, PLN, SGD, THB, TRY, ZAR.
- **Excluded from all strategy universes, kept in processed data for reference:**
  - HKD (hard peg to USD);
  - DKK (ERM II peg to EUR);
  - CNY (no forwards; CNH used instead);
  - PHP_PPN (second PHP forward family, patchy after 2016).
- **Options universe (21):** the 9 G10 plus BRL, CNH (from 2011-02), HUF, ILS, INR, KRW, MXN, PLN, SGD, THB, TRY, ZAR. Strategies using option signals are compared with a baseline on this same universe.
- **Edge cases:**
  - **SGD:** include, flag the MAS band.
  - **MYR:** include for the full sample, flag 2016-11 onward. The alternative is to drop it from 2016-11.
  - **CHF floor (2011-09 to 2015-01):** keep CHF and flag the period, for robustness checks.
  - **NDF currencies:** include. All forward scales are verified.
  - **PEN:** include, but its points are noisy; run a robustness check without it.
  - **PHP:** include, using the `PHP{tenor}` family.
- Details are in `outputs/tables/currency_metadata.csv`.

#### D0.6 Trading calendar and month-end rule (PROPOSED)

- **Calendar:** Monday to Friday. The 7 ILS Sundays in 2011 are dropped. Weekday holidays stay missing.
- **Month-end:**
  - The month-end date is the last weekday of the month.
  - If spot or the 1M forward has no PX_LAST on that day, use the latest earlier weekday within 3 weekdays on which both exist. Otherwise the month is missing.
  - All instruments of a currency come from the same source date.
  - Pre-evaluation, 173 currency-months use a fallback and 36 are missing (23 of them PHP_PPN). G10 has none of either.
  - The date is chosen on PX_LAST rather than mid, because bid/ask are missing on some days where PX_LAST exists (ZAR 1M, 2007-09 to 2008-06).

#### D0.7 Forward-point scales (PROPOSED)

- **10000:** AUD, CAD, CHF, DKK, EUR, GBP, HKD, NOK, NZD, SEK, BRL (BCN), CNH, ILS, MXN, MYR, PLN, PEN (PSN), SGD, TRY, ZAR.
- **100:** JPY, HUF, INR (IRN), THB.
- **1:** CLP (CHN), COP (CLN), IDR (IHO), KRW (KWO), PHP (PHP), PHP_PPN (PPN).

The same scale holds for all tenors, and it is stable over 2007-2021. Details are in `outputs/tables/forward_point_scales.csv`.

#### D0.8 Quote direction, bid/ask and options (PROPOSED)

- All spot and forwards are converted to USD per foreign, with the bid/ask swap on inversion.
- Crossed bid/ask quotes (bid > ask, 0.05% of rows) get bid and ask set to missing and are flagged.
- Risk reversals are aligned: XXXUSD → −RR, USDXXX → +RR.

#### D0.9 Macro publication lags (PROPOSED)

- CPI YoY, CPI NSA and M2 YoY: 1 month (reference month $m$ usable at the month-end of $m+1$).
- Nominal GDP: 2 months after the quarter-end.
- FEDL01 and SOFR: 1 weekday.
- The duplicate tickers in `macro_market_proxies_long` are dropped in favor of `global_risk_long` (identical values).

### Open issues / revisit later

- **Missing workbook:** `FX_extra_data.xlsx` was not delivered (two metadata CSVs were found instead). The outline's statement that its values match the parquet files could not be re-checked.
- **Onshore or offshore:** the status of the PHP-family, KWO and IHO forward quotes is unconfirmed.
- **Month-end price for Stage 1:** use PX_LAST or mid (mid is missing in a few months, for example ZAR 2007-09 to 2008-06).
- **Stage 1 baseline choices** (k, weighting, rebalancing day) are to be fixed before Stage 1 runs.
- **Daily forward return method**, for Stage 2 and Stage 6.
- **FOMC dates** need to be collected externally for Stage 6.
- **Stage 7 data-quality screen:** before any evaluation-period computation, rerun the data-quality screens (stale runs, jumps, forward-point scale consistency, crossed quotes) on 2021-07 to 2026-06.

**Variants added to log:** 0 (running total 0).
