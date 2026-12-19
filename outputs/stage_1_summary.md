# Stage 1 summary: Baselines

**Date:** 2026-12-19. **Notebooks:** `02_baseline_carry.ipynb`, `03_vol_targeting_baseline.ipynb`. **Status:** complete, waiting for Theo's review. Stage 2 has not been started.

All numbers below are **gross** (no transaction costs) and use pre-evaluation data only. Every panel was loaded with `load_processed()` at its default, and no Stage 1 notebook sets `include_evaluation=True`.
- **Discovery** = return months 2007-02 to 2018-06 (T = 137).
- **Validation** = 2018-07 to 2021-06 (T = 36).
- Returns are dated by realization month-end, and weights and scales by formation month-end (D1.12).

---

## 1. What was done

**Housekeeping (commit `e8ed0be`).**
- **H1:** in notebook 01, the `class_reason` of THB 2008-09 to 2009-04 now reads "approved class A by Theo (Revision 2); falls before T_THB = 2009-07-31".
- **H2:** the Step F text now says the F/S ratio test is weak evidence, because $F/S = 1 + p/(\text{scale}\cdot S)$ is built on whatever spot it is paired with.
- **Check:** notebook 01 was rerun. The regression check still shows **0 differing cells** in the six processed panels. `git diff` showed only the one CSV cell, plus the notebook.
- **H3** (KRW thin months) is in notebook 02, Step 3. **H4** (dating) is implemented in `pair_weights_with_returns` and checked in both notebooks.

**Shared code in `src/` (commit `9cb6a69`).**
- `data.py` gains:
  - `assign_period`, which raises an error for any date after 2021-06-30;
  - `month_end_calendar`;
  - `month_end_price_table`, `month_end_source_dates` and `daily_price_table` (the D1.4 price rule).
- `signals.py`: `carry_signal`.
- `backtest.py`:
  - `universe_membership`, with D1.8 overrides;
  - `monthly_currency_returns`, with the D1.7 exit rule;
  - `carry_rank_weights` and `pair_weights_with_returns`, the only place where formation-dated and realization-dated series meet;
  - `portfolio_returns`, `run_carry_baseline`, `turnover` and `turnover_by_period`;
  - `daily_currency_returns` (D1.5), `ex_ante_vol` and `vol_forecasts` (D1.6), `vol_target_scale` and `run_vol_target`;
  - `holding_month_portfolio_daily_returns` and `index_log_returns`;
  - the constants `MAIN_K`, `K_GRID` and `ROBUSTNESS_CHECKS`.
- `metrics.py`:
  - `performance_summary`, `period_metrics_table` and `key_metrics_string`;
  - `cumulative_return`, `drawdown`, `max_drawdown` and `expected_shortfall`;
  - `sharpe_standard_error`, `rolling_sharpe` and `episode_performance`;
  - the constants `STRESS_EPISODES` and `PERIODS`.
- `stats.py` stays a stub.

The function names follow the prompt's suggestions. Three helpers were added: `run_carry_baseline`, `vol_forecasts` and `run_vol_target`. They are thin wrappers that let both notebooks run many variants without repeating code.

**Notebook 02 (commit `1ab8db7`).** It covers:
- membership and carry;
- monthly returns with D1.7;
- ranking and pairing;
- results by universe and composition;
- stress episodes and the benchmark comparison;
- the k grid and the unscaled D1.8 checks.

16 of 16 sanity checks pass.

**Notebook 03 (commit `356f506`).** It covers:
- daily returns and the identity check;
- the ex-ante volatility and the look-ahead check;
- $\sigma^*$ and the scaled baselines;
- forecast versus realized volatility;
- the uncapped and EWMA diagnostics;
- the vol-targeted D1.8 checks, stress episodes and turnover.

15 of 15 sanity checks pass.

**Docs (commit `20ef035`).** Eleven methods notes, Section 9 of the data dictionary, all Stage 1 outputs in the artifact registry, and the README notebook table.

---

## 2. Key numbers

### 2.1 Main performance table (gross)

**Unscaled, full sample from 2007-02** (notebook 02, `baseline_performance.csv`):

| Universe | Period | T | Ann. return | Ann. vol | Sharpe (s.e.) | Max DD | ES95 | Skew | Turnover/yr |
|---|---|---|---|---|---|---|---|---|---|
| G10 | discovery | 137 | 1.29% | 8.77% | 0.15 (0.30) | 31.8% | −6.0% | −0.91 | 2.4 |
| G10 | validation | 36 | 1.84% | 8.05% | 0.23 (0.58) | 11.9% | −5.9% | −0.68 | 3.6 |
| EM | discovery | 137 | 3.18% | 7.04% | 0.45 (0.30) | 20.6% | −4.1% | −0.15 | 6.7 |
| EM | validation | 36 | 2.95% | 8.89% | 0.33 (0.58) | 10.3% | −7.9% | −1.66 | 4.9 |
| Combined | discovery | 137 | 3.06% | 6.54% | 0.47 (0.30) | 12.3% | −4.1% | −0.37 | 4.7 |
| Combined | validation | 36 | 3.24% | 7.63% | 0.42 (0.58) | 12.1% | −5.8% | −1.09 | 4.8 |
| Options | discovery | 137 | 3.08% | 7.34% | 0.42 (0.30) | 12.8% | −4.6% | −0.33 | 3.9 |
| Options | validation | 36 | 2.16% | 9.09% | 0.24 (0.58) | 13.9% | −7.6% | −1.44 | 2.4 |

**Unscaled versus vol-targeted, common sample from 2007-05** (notebook 03, `vol_target_performance.csv`; T = 134 discovery, 36 validation):

| Universe | Period | Sharpe unscaled → scaled | Ann. return | Ann. vol | Max DD | ES95 | Skew | Turnover/yr |
|---|---|---|---|---|---|---|---|---|
| G10 | discovery | 0.11 → 0.06 | 0.99% → 0.50% | 8.84% → 8.76% | 31.8% → 29.5% | −6.0% → −6.3% | −0.89 → −0.90 | 2.4 → 5.8 |
| G10 | validation | 0.23 → −0.04 | 1.84% → −0.46% | 8.05% → 11.64% | 11.9% → 20.0% | −5.9% → −8.6% | −0.68 → −0.78 | 3.6 → 8.7 |
| EM | discovery | 0.43 → 0.27 | 3.05% → 1.92% | 7.11% → 7.02% | 20.6% → 21.5% | −4.1% → −4.2% | −0.13 → −0.29 | 6.7 → 10.5 |
| EM | validation | 0.33 → 0.18 | 2.95% → 1.96% | 8.89% → 10.81% | 10.3% → 17.5% | −7.9% → −9.7% | −1.66 → −2.17 | 4.9 → 9.2 |
| Combined | discovery | 0.44 → 0.48 | 2.92% → 3.01% | 6.60% → 6.25% | 12.3% → 12.5% | −4.1% → −3.7% | −0.36 → −0.19 | 4.7 → 8.0 |
| Combined | validation | 0.42 → 0.23 | 3.24% → 2.08% | 7.63% → 8.86% | 12.1% → 16.4% | −5.8% → −7.1% | −1.09 → −1.44 | 4.8 → 9.4 |
| Options | discovery | 0.38 → 0.38 | 2.81% → 2.63% | 7.39% → 6.82% | 12.8% → 11.8% | −4.6% → −3.9% | −0.30 → +0.01 | 3.9 → 6.3 |
| Options | validation | 0.24 → 0.06 | 2.16% → 0.61% | 9.09% → 9.68% | 13.9% → 18.0% | −7.6% → −8.5% | −1.44 → −1.73 | 2.4 → 6.2 |

All Sharpe differences are within one standard error (0.30 on discovery, 0.58 on validation).

### 2.2 Vol-targeting parameters

| Universe | $\sigma^*$ | Cap binds (of 171 months) | Scale median (min to max) | Short-history months |
|---|---|---|---|---|
| G10 | 8.77% | 5 (2014-06 to 08, 2019-07, 2019-12) | 1.20 (0.27 to 2.00) | 0 |
| EM | 7.04% | 1 (2013-03) | 1.02 (0.27 to 2.00) | 1 (2010-09-30, CNH) |
| Combined | 6.54% | 2 (2012-10, 2012-11) | 1.07 (0.30 to 2.00) | 1 (2010-09-30, CNH) |
| Options | 7.34% | 0 | 1.00 (0.25 to 1.70) | 0 |

- **Start of the series:** the first $\hat\sigma_t$ is at 2007-04-30, with exactly 63 daily returns, and the first scaled return is 2007-05-31, as P1.6 expects.
- **Look-ahead check:** $\hat\sigma_t$ at 2015-01-30 is identical (to 15 digits) when every price and carry dated after 2015-01-30 is deleted.

### 2.3 Benchmark correlations (monthly returns)

| Pair | Discovery | Validation | Both |
|---|---|---|---|
| G10 vs DBHVG10U | 0.95 | 0.92 (20 months) | 0.94 |
| EM vs DBHVBUSI | 0.75 | 0.84 (20 months) | 0.76 |
| Combined vs DBHVBUSI | 0.84 | 0.94 (20 months) | 0.85 |
| EM vs FXCTEM8 | 0.66 | 0.66 | 0.66 |
| Combined vs FXCTEM8 | 0.69 | 0.68 | 0.68 |

The DB indices are used only up to the return dated 2020-02-28, because they freeze from 2020-03-24 (Section 6).

### 2.4 Stress episodes (cumulative return, unscaled → vol-targeted)

| Episode (realization months) | G10 | EM | Combined | Options |
|---|---|---|---|---|
| GFC 2008-09 to 2009-02 | −22.1 → −18.4% | −3.3 → −5.9% | −9.4 → −8.5% | −10.6 → −7.8% |
| 2011-08 | −0.3 → −0.3% | −1.0 → −1.3% | −1.1 → −1.4% | −1.4 → −1.4% |
| Taper tantrum 2013-05 to 08 | −9.5 → −10.5% | −9.4 → −11.7% | −7.6 → −8.6% | −9.5 → −9.7% |
| SNB 2015-01 | −6.0 → −7.9% | +1.9 → +1.8% | +1.3 → +1.1% | 0.0 → 0.0% |
| CNY devaluation 2015-08 | −3.6 → −3.9% | −1.6 → −1.6% | −2.9 → −2.7% | −3.6 → −3.4% |
| COVID 2020-03 | −6.6 → −9.3% | −7.3 → −12.6% | −6.1 → −8.2% | −7.7 → −9.5% |

### 2.5 Robustness and diagnostic checks (change in Sharpe ratio against the main result, discovery)

| Check | Unscaled | Vol-targeted |
|---|---|---|
| MYR dropped from 2016-11-30 | EM 0.00, Combined 0.00 (validation −0.04) | EM 0.00, Combined 0.00 (validation −0.05) |
| PEN dropped | EM +0.01 (validation −0.08), Combined −0.04 | EM −0.02 (validation −0.08), Combined −0.05 |
| CHF floor excluded | G10 +0.03, Combined +0.01, Options +0.03 | G10 +0.07, Combined +0.01, Options +0.03 |
| THB from 2008-05-30 (**diagnostic only, not tradable**) | EM −0.04, Combined 0.00, Options 0.00 | EM −0.01, Combined 0.00, Options 0.00 |

No check changes a Sharpe ratio by more than 0.08 in any period.

### 2.6 k grid (discovery, unscaled; `k_grid_discovery.csv`)

| Universe | k values | Sharpe range | Main k Sharpe |
|---|---|---|---|
| G10 | 2, 3, 4 | 0.15 to 0.19 | 0.15 |
| EM | 3 to 7 | 0.36 to 0.50 | 0.45 |
| Combined | 6 to 10 | 0.37 to 0.53 | 0.47 |
| Options | 4 to 8 | 0.28 to 0.42 | 0.42 (zig-zag: 0.41, 0.28, 0.42, 0.32, 0.28) |

---

## 3. Gate checklist (outline Section 6, Stage 1)

### 3.1 Baseline behavior consistent with published carry benchmarks and the literature

**Status: satisfied, with differences explained.**

**Published benchmarks.**
- G10 tracks DBHVG10U with a correlation of 0.94, including the same 2008 crash.
- Combined tracks DBHVBUSI at 0.85.
- FXCTEM8 correlates 0.66 to 0.68. It is identified as 8 EM currencies funded in USD, a long-only EM-versus-USD position that carries USD direction risk our dollar-neutral long-short baselines do not.

Other likely reasons for the differences, stated with caution because the identities are accepted as likely only (D0.10):
- the DB G10 index includes USD as a possible leg;
- the DB indices rank on interest rates rather than forward discounts;
- the DB indices are understood to rebalance quarterly;
- the indices are investable products and may net out fees.

**The literature.**
- **Positive average return:** yes in all four universes and both periods. G10 (Sharpe 0.15, s.e. 0.30) cannot be distinguished from zero. That agrees with the widely reported weakness of G10 carry after 2008, and the DB G10 index also lost money over these months. EM, Combined and Options are about 1.4 to 1.6 standard errors from zero on discovery.
- **Negative skewness:** yes, in all 12 universe-period cells (−0.15 to −1.66).
- **Crash episodes:** yes. October 2008 (G10 −12.4% in one month, −22.1% over the GFC episode), the 2013 taper tantrum (−7.6% to −9.5%) and March 2020 (−6.1% to −7.7%).
- **Where results differ from the textbook picture.**
  - The Sharpe ratios are lower than the roughly 0.5 to 1 reported for broad carry portfolios over earlier samples. Our sample starts just before the largest carry crash on record.
  - EM lost only 3.3% over the GFC. Its short leg (KRW, PLN, SGD and others) also fell against USD, which hedged much of the crash.

### 3.2 Theo can explain why vol targeting changes the return profile

**The material is in notebook 03, Steps 5, 6 and 10.** In short:
1. **Exposure is inversely proportional to trailing 63-day volatility.** It falls after volatility spikes: after Lehman the scale fell to 0.55 to 0.65 for October 2008 and to 0.25 to 0.34 for November 2008 to January 2009.
2. **Volatility clusters, so this helps inside a long crisis.** The forecast-realized correlation is 0.44 to 0.53, and G10's GFC loss falls from 22.1% to 18.4%.
3. **Many carry crashes start from calm markets.** There the scale was **above 1** just before the loss: September 2008 (G10 1.53), the taper tantrum (1.25 to 1.45), the SNB event (G10 1.33) and March 2020 (1.24 to 1.73). Vol targeting therefore amplifies sudden crashes: COVID costs EM 12.6% instead of 7.3%.
4. **Cutting exposure after a crash also misses the rebound.** EM regained 7.0% from November 2008 to February 2009 unscaled, but only 2.6% scaled.
5. **The net effect depends on which kind of crash dominates the sample.**
   - In discovery, dominated by 2008, skewness improves for Combined (+0.17) and Options (+0.31), and G10's drawdown falls by 2.2 pp.
   - In validation, dominated by the sudden crashes of 2018-08 and 2020-03, everything gets worse.
   - The Sharpe ratio does not improve in this sample.
6. **$\sigma^*$ does not drive any of this.** Without the cap the Sharpe ratio is exactly invariant to $\sigma^*$, and with the cap at the D1.6 value it binds in at most 5 of 171 months.

---

## 4. Handoff review points

| Review point | Result |
|---|---|
| **D1.5 identity** | 4,548 of 4,617 currency-months match exactly (≤ 1e−10). **69 mismatches, all caused by D0.6 fallback source dates** (median 0.15%, maximum 1.49%; MYR 15, PEN 13, KRW 12, BRL 11, others ≤ 4). 0 caused by mid versus PX_LAST, 0 "other". The 9 D1.7 early exits all match exactly: after the exit day the daily spot is forward-filled. `daily_identity_check.csv`, `daily_identity_mismatches.csv`. |
| **Dating and the last return** | The first return is dated 2007-02-28 and the last 2021-06-30 (the June 2021 return, formed at 2021-05-31). Discovery has 137 months and validation 36. The end-June 2021 weights and scales are computed but never paired. The pairing check passes for 2008-10-31, 2015-01-30 and 2020-03-31 in every universe, for both unscaled and scaled portfolios, and a deliberate same-row pairing gives different numbers. |
| **No look-ahead in membership** | Every member with a valid carry at $t$ is ranked, including the 9 with no month-end price at $t+1$. THB is first ranked at 2009-07-31 (2008-05-30 only in the diagnostic). CNH is first ranked at 2010-08-31 in EM and Combined, and at 2011-02-28 in Options. HKD, DKK, CNY and PHP_PPN are never ranked. No loaded or produced date is after 2021-06-30. |
| **Late-2008 spikes** | At 2008-09-30 every G10 forward-implied differential fell by several pp (EUR +1.9 → −3.8, JPY −6.1, CHF −4.5, CAD −2.3, GBP −3.1): the USD funding premium. A smaller drop at 2008-11-28 (CHF −2.6, JPY −1.9) fits the year-end turn. The only spike-driven G10 position change is EUR replacing CAD in the short leg at 2008-09-30. With CAD kept short, the October 2008 G10 return would have been about 0.9 pp higher (a counterfactual from the shown numbers). CHF and JPY were already short. Figure `02_funding_carry_2008.png`. |
| **Combined composition** | 7.61 of 8 long slots are EM on average (never fewer than 6). G10 fills two thirds of the short slots: CHF and JPY short 100% of months, EUR 91%, GBP and SEK 79%. The notebook says Combined is mostly an EM-versus-G10-funding trade, and that a signal improving Combined may do so by timing that exposure. |
| **Benchmarks** | See 2.3 and 3.1. **New data issue:** DBHVG10U and DBHVBUSI freeze from 2020-03-24 (Section 6). |
| **$\sigma^*$ and the cap** | The uncapped G10 Sharpe ratio is identical to 12 digits with $2\sigma^*$ (0.019009400055). The cap binds in 0 to 5 months, and capped and uncapped Sharpe ratios differ by at most 0.04. But G10 **capped** with $2\sigma^*$ binds in 104 months, and its Sharpe ratio rises from 0.031 to 0.077. So a different target could change the Sharpe ratio through the cap alone. The notebook states that the scaled Sharpe ratio is not an improvement caused by $\sigma^*$. |
| **Zero spreads** | PHP spot has 237 zero-spread days (6.6% of its quoted days; the handoff note says 238, probably a slightly different filter), COP 164, IDR 67, PEN 65, KRW 39. 1M forwards have at most 5 such days. A note for Stage 2: `zero_spread_counts.csv`. |

---

## 5. Prompt-level specifications applied (P1.1 to P1.15)

Theo may want to record these in the decision log (proposed text in Section 8).

| Item | Applied as specified | Notes, or where it was hard to apply |
|---|---|---|
| **P1.1** Prices | yes | 25 month-end PX_LAST fallbacks: 1 spot (CLP) and 24 1M forwards, 10 of them ZAR from 2007-09 to 2008-06. Daily spot uses the same rule. |
| **P1.2** Month-end calendar | yes | `month_end_calendar` and `pair_weights_with_returns` never skip a month. |
| **P1.3** Metric conventions | yes | Turnover is assigned to the period of the position's realization month, and the first formation month is excluded. The prompt does not say which period a rebalancing belongs to, so this follows D0.2. |
| **P1.4** Ties and small cross-sections | yes | 1 tie (KRW and PEN both with $c$ = 0 at 2021-01-29; no effect on weights). 0 small cross-section months, including the whole k grid. |
| **P1.5** Daily returns | yes | Interpretation: if the carry at $t$ is missing, the daily returns in that month are the spot change with no accrual, flagged (239 currency-days). The forward fill has no length limit; the longest run is 16 weekdays (CLP). |
| **P1.6** Ex-ante volatility | yes | The start (2007-04-30) is verified. Short history occurs in 1 month (EM and Combined, CNH), under the limit of 3. |
| **P1.7** EWMA | yes | pandas `ewm(...).cov()` demeans with an EWMA mean, as specified. |
| **P1.8** Robustness windows | yes | The CHF rule keeps September 2011 and drops January 2015, as specified and stated in the notebook. Each vol-targeted check uses its own $\sigma^*$. |
| **P1.9** Uncapped diagnostic | yes | G10 is used for the $2\sigma^*$ check, because short-history months ($s_t = 1$) would break exact invariance in EM and Combined. |
| **P1.10** Variant log | yes | 50 rows. Each notebook first removes its own IDs, so a rerun does not duplicate rows. The vol-targeted `sample_period` says "discovery 2007-05 to 2018-06". |
| **P1.11** Benchmarks | yes, plus one addition | A stale-index screen was added, and the DB indices are treated as missing after 2020-02 (Section 6). |
| **P1.12** Stress episodes | yes | |
| **P1.13** Rolling Sharpe | yes | |
| **P1.14** Storage and date labels | yes, with one deviation | Notebook 03 writes its own `vol_target_*` files instead of adding columns or rows to `baseline_returns_monthly.csv` and `baseline_weights.csv`. That way each notebook saves only its own outputs (`CLAUDE.md`). `daily_identity_check.csv` holds counts only, with no currency return levels, because currency-level returns belong in `data/processed/`. |
| **P1.15** Zero spreads | yes | |

---

## 6. Issues, interpretations and conflicts

**Issues found.**
1. **Frozen DB benchmark indices.** `DBHVG10U` and `DBHVBUSI` stop changing on 2020-03-24 and keep the same level for all 331 remaining pre-evaluation weekdays.
   - Stage 0 did not catch this, because its stale screen covered FX prices only.
   - Handling: monthly returns after a long frozen tail are set to missing; the March 2020 return, which is only partly live, is dropped as well. The DB comparisons use 157 months.
   - Whether the indices were discontinued or the feed stopped is unknown. It is noted in the data dictionary, and Stage 7's availability screen should check the evaluation period.
2. **Two sanity-check thresholds in the prompt needed interpretation.**
   - "AUD 2008-10 spot move (−15.7%)" is the **simple** percentage change. The log move is −17.1%, and the check compares $e^{\Delta\log S} - 1$ with −15.7%. It passes (−15.73%).
   - "CHF return dated 2015-01-30 large and positive": the return is +7.7% (USD per CHF 1.0057 → 1.0868). The intraday jump of about 20% partly reversed by month-end. The check uses "above 2 monthly standard deviations", and 7.7% is 2.2 s.d.
3. **A formatting bug in `docs/data_dictionary.md`** from Revision 2: a broken `\text` in the THB `include_from` row is fixed.

**Interpretations** (beyond those in the P1 table).
- **D1.7 exit return.** It is $\log S_{\text{exit}} - \log F_t$, which credits the full one-month forward discount even if the position closes a few days early. This is the literal reading of "closed at the latest available daily mid". A pro-rated carry would be the alternative.
  - In 5 of the 9 cases the exit day is the month-end itself, because the spot exists but the forward is missing.
  - Only 1 early exit affects a position actually held: KRW in EM, formed 2017-08-31.
- **Mismatch classification order** in the identity check: early exit, then fallback, then mid versus PX_LAST, then other.
- **KRW early exits (H3)** are counted per universe for positions actually held, by realization month in the window.

**Conflict with `CLAUDE.md`.** `CLAUDE.md` says full-sample statistics are never used to build trading rules, but $\sigma^*$ uses the whole discovery period.
- D1.6 LOCKS this choice explicitly.
- Without the cap it changes only the level, and the Sharpe ratio invariance is verified numerically.
- With the cap it hardly matters at this value: it binds in at most 5 months.
- Notebook 03, Step 3 states the tension, and the results text does not present any scaled Sharpe ratio as caused by $\sigma^*$.

**No other conflict** with `CLAUDE.md` or the prompt was found.

---

## 7. Variant count

- **This stage: 50** (S1-001 to S1-050). **Running total: 50.**
- By origin and mechanism:
  - pre-registered / ex-ante: 8 (4 unscaled and 4 vol-targeted baselines);
  - pre-registered / none: 24 (4 uncapped and 20 D1.8 checks);
  - grid / none: 14 (k grid);
  - grid / ex-ante: 4 (EWMA).

---

## 8. Proposed Stage 1 decision-log entry (for Theo to edit and commit)

```markdown
## Stage 1: Baselines

**Date:** design choices agreed 2026-12-18 / 2026-12-19 (D1.1 to D1.12); run 2026-12-19.

**What was done:**
- Housekeeping from Stage 0 (H1 THB episode text, H2 NDF ratio-test wording; regression check still 0 differing cells).
- Notebook 02: carry signals, monthly currency returns (D1.7 exit rule), unscaled carry baselines on G10 / EM / Combined / Options, k grid, D1.8 checks, stress episodes, benchmark comparison, KRW thin months.
- Notebook 03: daily returns (D1.5) and the daily-to-monthly identity, ex-ante volatility (D1.6), vol-targeted baselines, uncapped and EWMA diagnostics, forecast vs realized volatility.

**Key results** (gross; discovery = return months 2007-02 to 2018-06, T = 137; validation = 2018-07 to 2021-06, T = 36):
- Unscaled Sharpe, discovery / validation: G10 0.15 / 0.23, EM 0.45 / 0.33, Combined 0.47 / 0.42, Options 0.42 / 0.24 (s.e. about 0.30 / 0.58). Negative skew in every cell; crashes in 2008-10, 2013, 2020-03.
- Vol-targeted (common sample from 2007-05), discovery / validation: G10 0.06 / −0.04, EM 0.27 / 0.18, Combined 0.48 / 0.23, Options 0.38 / 0.06. No improvement over unscaled; it helps in long crises (2008) and hurts in sudden crashes from calm markets (2018-08, 2020-03). sigma* = 8.77% / 7.04% / 6.54% / 7.34%; the 2x cap binds in 0 to 5 of 171 months.
- Benchmark correlations: G10 vs DBHVG10U 0.94; Combined vs DBHVBUSI 0.85; vs FXCTEM8 0.68. DBHVG10U and DBHVBUSI are frozen from 2020-03-24 and used only up to the 2020-02 return.
- D1.8 checks change Sharpe ratios by at most 0.08; the THB diagnostic (from 2008-05-30, not tradable) slightly lowers the EM result.
- D1.5 identity: 4,548 of 4,617 currency-months exact; 69 mismatches, all from D0.6 fallback source dates.

**Decisions and reasons:**
- **D1.13 Prompt-level specifications (P1.1 to P1.15), applied as written in the Stage 1 prompt.** Main points: t+1 is the next calendar month-end; Sharpe s.e. by the iid formula (information only); additive cumulative returns and drawdowns; 95% ES = mean of the lowest ceil(0.05 T) months; turnover two-way, times 12, assigned to the period of the realization month; ties broken alphabetically; daily prices forward-filled across holidays with the accrual on every weekday; 63-day pairwise covariance with at least 42 observations, s_t = 1 under short history; vol-targeted series from 2007-04-30 (first return 2007-05); D1.8 windows defined on the formation date (CHF excluded at t = 2011-09-30 to 2014-12-31).
- **D1.14 Interpretations accepted (or to be changed by Theo):** the D1.7 exit return uses the full forward discount, log S_exit − log F_t; a currency-month without carry gets daily returns without accrual; DB benchmark returns after the 2020-03-24 freeze are missing.
- **D1.15 KRW thin months:** no 3M substitute (impact: 3 sit-out months, 1 early exit in EM).

**Open issues / revisit later:**
- Stage 2: cost zero-spread days (PHP spot 237 days, COP 164, IDR 67, PEN 65); vol targeting raises turnover by a factor of 1.6 to 2.5.
- Stage 3: daily-based volatility exceeds monthly volatility on discovery (held-portfolio daily returns are slightly negatively autocorrelated, −0.02 to −0.08); relevant for risk targets.
- Stage 7: check whether the DB benchmark freeze continues into the evaluation period.
- The Options k grid zig-zags (Sharpe 0.28 to 0.42); the main k = 6 is at the top.

**Variants added to log:** 50 (running total 50).
```

---

## 9. Items that need Theo's judgment

Each item comes with my recommendation.

1. **Record the P1 items and interpretations in the decision log** (Section 8, proposed D1.13 to D1.15). *Recommendation:* accept them as written. The one I would look at most closely is the D1.7 exit return. It affects 1 held position, so it has no practical effect now, but the rule should be fixed before Stage 7.
2. **Frozen DB indices.** *Recommendation:* accept the treatment (missing after 2020-02), and, if a terminal is available, check on Bloomberg whether `DBHVG10U` and `DBHVBUSI` were discontinued in March 2020. FXCTEM8 remains the live benchmark for validation.
3. **KRW thin months.** *Recommendation:* no 3M-based substitute. The impact is 3 sit-out months and 1 early exit in EM.
4. **Vol-targeting baseline as the H5 hurdle.** It is weaker than the unscaled baseline in validation, and within noise on discovery. It stays the LOCKED baseline. *Recommendation:* report every H5 scaling strategy against **both** baselines (as outline Stage 4 already says), and note that beating vol targeting mainly requires cutting exposure **before** sudden crashes.
5. **Weak G10 hurdle.** The G10 Sharpe ratio is 0.15 (s.e. 0.30). Any G10 improvement will look large relative to it. *Recommendation:* no change, but keep the Sharpe standard errors next to every G10 comparison.
6. **Options k zig-zag.** The main $k$ = 6 sits at the top of a noisy range. *Recommendation:* no change, since $k$ is LOCKED. When Stage 4 compares option signals with this baseline, also show $k$ = 5 and 7 as a sensitivity check.
7. **Gate items still open from Stage 0:** the Stage 0 quiz and Theo's own explanation of the notebooks (workflow step 3) were deferred to before this review (handoff notes).

---

## 10. Commits

| Commit | Content |
|---|---|
| `e8ed0be` | Housekeeping H1 and H2: notebook 01 rerun, `cip_gap_episodes.csv`, artifact registry |
| `9cb6a69` | `src/` functions |
| `1ab8db7` | Notebook 02 and its outputs |
| `356f506` | Notebook 03 and its outputs, including the complete `variant_log.csv` and `stage1_variant_metrics.csv` |
| `20ef035` | Docs: methods notes, data dictionary Section 9, artifact registry, README |
| (this commit) | Stage 1 summary |

No file under `data/` is committed. Notebooks are committed with their outputs and print only small illustrative rows.
