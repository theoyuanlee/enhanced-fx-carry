# Decision log

One entry per stage, in the format of `docs/outline.md` Section 7.
- **LOCKED** entries are final. Claude Code must not change them without an explicit instruction from Theo.
- **PROPOSED** entries wait for Theo's confirmation.
- Text in `[TO BE FILLED IN REVISION 1]` is a placeholder for a result that Claude Code computes under a LOCKED rule. Claude Code fills it in and must not change the rule itself.

---

## Stage 0: Repository setup, data inventory, design lock

**Date:** 2026-12-18 (initial run); decisions locked by Theo on 2026-12-18; Revision 1 completed; D0.11 revised and D0.12 extended by Theo on 2026-12-18; Revision 2 completed 2026-12-19.

**What was done:**
- Set up the repository.
- Inventoried the 13 raw parquet files (notebook 00).
- Cleaned, converted and verified the FX, options, macro and rates data, and saved six processed panels (notebook 01).
- Wrote the data dictionary, methods notes and artifact registry.
- Revision 1 (completed): restructured notebook 00 by data category with an interim data layer; investigated THB onshore/offshore separation; added a time-series CIP gap screen for all currencies. The processed panels are unchanged (regression check: 0 differing cells).
- Revision 2 (completed): applied the revised D0.11 (THB start date 2009-07-31); recorded Theo's class decisions on the CIP gap episodes; minor fixes to `currency_metadata.csv` and `series_master.csv`. The processed panels are still unchanged (0 differing cells).

No returns, portfolios or strategy metrics were computed.

**Key results** (value-based facts on 2007-01 to 2021-06 only; availability facts on the full sample):
- **Coverage:** 30 spot currencies, all daily from 2007-01. CNH starts 2010-08 and CNY has no forwards. 131 forward-point series, 24 option currencies, and 37 de-duplicated daily macro series plus 4 low-frequency ones.
- **Forward points:** every forward ticker holds forward points. The scales are 10000 (20 families), 100 (JPY, HUF, INR, THB) and 1 (CLP, COP, IDR, KRW, PHP, PHP-PPN). Verdicts: 25 verified, 5 verified with explained gap, 0 unresolved.
- **NDF mapping:** all 8 mappings accepted. BCN=BRL, CHN=CLP, CLN=COP, IHO=IDR and KWO=KRW are verified by tests. IRN=INR, PPN=PHP and PSN=PEN are supported by elimination plus a forward/spot ratio near 1.
- **Checks:** all 11 known-event checks and 44 of 45 RR sign checks pass, and all 10 sanity checks pass.
- **Found in review:** THB's forward-implied differential was about 5 to 10 pp in 2007, while the Thai-US policy differential was about −0.5 to −2 pp. On 2008-06-30 the 1M gap against THBFIX was still 2.61 pp. This coincides with Thailand's capital controls (30% unremunerated reserve requirement, 2006-12 to 2008-03, plus limits on baht lending to non-residents). See D0.11.

### Decisions and reasons

#### D0.1 Sample split (LOCKED)

| Period | Months | Share of 234 months |
|---|---|---|
| Discovery: 2007-01 to 2018-06 | 138 | 59.0% |
| Validation: 2018-07 to 2021-06 | 36 | 15.4% |
| Evaluation: 2021-07 to 2026-06 | 60 | 25.6% |

The shares match the outline's targets (about 60 / 15 / 25). The split dates are stored in one place, `src/data.py` (`DISCOVERY_END`, `VALIDATION_START`, `VALIDATION_END`, `EVALUATION_START`, `SAMPLE_END`). `load_processed()` drops every date after 2021-06-30 unless `include_evaluation=True`.

#### D0.2 Boundary rule (LOCKED)

An observation belongs to the period in which its **outcome is realized**:
- **Monthly returns.** A return $r_{t+1} = \log S_{t+1} - \log F_t$, formed at month-end $t$, belongs to the period that contains month $t+1$. Its signal is known at $t$, but its outcome is realized at $t+1$.
  - The **first** return in the sample is February 2007 (formed at end-January 2007).
  - The **last discovery** return is June 2018 (formed at end-May 2018). Discovery therefore has 137 monthly returns.
  - The **first validation** return is July 2018 (formed at end-June 2018). The **last validation** return is **June 2021, formed at the end of May 2021**. Validation has 36 monthly returns.
  - The **June 2021 month-end signal** has its outcome in July 2021, in the evaluation period. It has **no usable outcome before Stage 7**. Stages 1 to 6 may compute the end-June 2021 signal (all its inputs are dated by 2021-06-30), but must not pair it with a return.
  - Evaluation has 60 monthly returns, July 2021 to June 2026, the first formed at end-June 2021.
- **Daily data** belong to the period of their date.
- **Daily strategy returns:** a position decided at the close of day $t$ earns the return of day $t+1$, which belongs to the period of $t+1$.

#### D0.3 Warm-up for rolling signals (informational)

Rolling signals need history before they exist. Take a 60-month z-score with a 24-month minimum:
- **Signals built from month-end levels** (for example carry, from 2007-01): the 24th observation is the **end of December 2008**. That is the first signal, and its first outcome is the **January 2009** return.
- **Signals built from monthly returns** (first return 2007-02): the 24th return is January 2009, so the first signal is at end-January 2009 and its first outcome is **February 2009**.

So the effective discovery sample for such signals is about **2009-01 to 2018-06 (114 return months)**, not 137. For **CNH** (forwards from 2010-08), the first full 24-month window closes at end-July 2012. For **CNH options** (from 2011-02), it closes at end-January 2013.

The 2008 carry crash therefore serves only as warm-up for rolling signals with a 24-month minimum. Whether to use a shorter minimum window is a **Stage 3 design choice**, not a reason to move the split. Baselines (Stage 1) do not need a warm-up and include 2008.

#### D0.4 Should the split dates change? (LOCKED: no change)

All key series start in 2007-01, except CNH (2010-08 forwards, 2011-02 options) and SOFR (2018-04, not needed for signals). The coverage found does not argue for moving the dates.

#### D0.5 Universes (LOCKED, THB start date per D0.11)

- **G10 (9):** AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK.
- **EM (18):** BRL, CLP, CNH (from 2010-08), COP, HUF, IDR, ILS, INR, KRW, MXN, MYR, PEN, PHP, PLN, SGD, THB (from the date set by D0.11), TRY, ZAR.
- **Excluded from all strategy universes, kept in processed data for reference:**
  - HKD (hard peg to USD);
  - DKK (ERM II peg to EUR);
  - CNY (no forwards; CNH used instead);
  - PHP_PPN (second PHP forward family, patchy after 2016).
- **Options universe (21):** the 9 G10 plus BRL, CNH (from 2011-02), HUF, ILS, INR, KRW, MXN, PLN, SGD, THB (from the D0.11 date), TRY, ZAR. Strategies using option signals are compared with a baseline on this same universe.
- **Edge cases:**
  - **SGD:** include, flag the MAS band.
  - **MYR:** include for the full sample, flag 2016-11 onward. **Robustness check required:** drop MYR from 2016-11 (offshore NDF restrictions; non-residents' access to MYR forwards is doubtful after that date).
  - **CHF floor (2011-09 to 2015-01):** keep CHF and flag the period. **Robustness check:** exclude the floor months.
  - **NDF currencies:** include. NDFs settle against an onshore fixing, so pairing NDF forwards with onshore spot is consistent. Their implied yields can differ from onshore rates; that is the carry an offshore investor actually earns.
  - **PEN:** include. **Robustness check:** drop PEN (noisy, coarse and often stale points).
  - **PHP:** include, using the `PHP{tenor}` family.
  - **THB:** included from 2009-07-31 (D0.11). **Diagnostic sensitivity check:** start THB at 2008-05-30, the result of the original rule. This version includes months with inconsistent THB data, so it is **not a tradable alternative**. It only shows how much the exclusion changes the results.
- The robustness checks above are run in Stage 1. The Stage 1 prompt decides how they are logged in `variant_log.csv`.
- Machine-readable membership is stored in `outputs/tables/currency_metadata.csv`: columns `group`, `include_from`, `include_to`, `options_from`, `in_options_universe`, `robustness_checks` (added in Revision 1; `proposed_group` renamed to `group` in Revision 2).

#### D0.6 Trading calendar, month-end rule and month-end price (LOCKED)

- **Calendar:** Monday to Friday. The 7 ILS Sundays in 2011 are dropped. Weekday holidays stay missing.
- **Month-end:**
  - The month-end date is the last weekday of the month.
  - If spot or the 1M forward has no PX_LAST on that day, use the latest earlier weekday within 3 weekdays on which both exist. Otherwise the month is missing.
  - All instruments of a currency come from the same source date.
  - Pre-evaluation, 173 currency-months use a fallback and 36 are missing (23 of them PHP_PPN). G10 has none of either.
  - The date is chosen on PX_LAST rather than mid, because bid/ask are missing on some days where PX_LAST exists (ZAR 1M, 2007-09 to 2008-06).
- **Month-end price for returns and signals:** use **mid**. Where mid is missing, use PX_LAST and flag the observation. Reason: Stage 2 computes net returns as the mid-based gross return minus the half-spread, so using mid for gross returns keeps that decomposition consistent. PX_LAST lies inside the bid-ask range on 99.65% or more of pre-evaluation days, so the fallback changes little.

#### D0.7 Forward-point scales (LOCKED)

- **10000:** AUD, CAD, CHF, DKK, EUR, GBP, HKD, NOK, NZD, SEK, BRL (BCN), CNH, ILS, MXN, MYR, PLN, PEN (PSN), SGD, TRY, ZAR.
- **100:** JPY, HUF, INR (IRN), THB.
- **1:** CLP (CHN), COP (CLN), IDR (IHO), KRW (KWO), PHP (PHP), PHP_PPN (PPN).

The same scale holds for all tenors, and it is stable over 2007-2021. Details are in `outputs/tables/forward_point_scales.csv`.

#### D0.8 Quote direction, bid/ask and options (LOCKED)

- All spot and forwards are converted to USD per foreign, with the bid/ask swap on inversion.
- Crossed bid/ask quotes (bid > ask, 0.05% of rows) get bid and ask set to missing and are flagged.
- Risk reversals are aligned: XXXUSD → −RR, USDXXX → +RR.

#### D0.9 Macro publication lags and de-duplication (LOCKED)

- CPI YoY, CPI NSA and M2 YoY: 1 month (reference month $m$ usable at the month-end of $m+1$).
- Nominal GDP: 2 months after the quarter-end. Single vintage (revised values); a known limitation for any GDP-based signal.
- FEDL01 and SOFR: 1 weekday.
- The 7 duplicate tickers in `macro_market_proxies_long` are dropped in favor of `global_risk_long` (identical values on all pre-evaluation overlap days).

#### D0.10 Series identities (LOCKED)

- The carry benchmark identities are accepted as **likely**: `DBHVG10U` (DB G10 Currency Harvest), `DBHVBUSI` (DB Currency Harvest Balanced), `FXCTEM8` (Bloomberg EM-8 carry). They are used only for comparison with the Stage 1 baselines, never as signals.
- The EMBI spread (`JPEIGLSP`) is confirmed.
- The 13 rate tickers of unknown identity are **not used** beyond the Stage 0 CIP check.

#### D0.11 THB onshore/offshore separation (LOCKED; revised in Revision 2; start date 2009-07-31)

**Problem.** From 2006-12 to 2008-03 Thailand imposed a 30% unremunerated reserve requirement (URR) on short-term inflows, on top of limits on baht lending to non-residents. The lending limits stayed in place after the URR was removed. These measures blocked arbitrage between the onshore and offshore baht markets.

The THB forward ticker most likely quoted the offshore market. Whether the THB spot ticker is onshore or offshore is unknown. Either the measured carry is internally inconsistent (onshore spot paired with offshore points), or it reflects a segmented offshore market that a standard investor could not reliably trade. Both cases lead to the same treatment, so the spot question does not need to be resolved.

**Evidence from Revision 1** (`outputs/figures/01_thb_onshore_offshore_gap.png`, `outputs/tables/thb_gap_monthly.csv`):

| Period | Monthly gap $G_m$ (3M) | Reading |
|---|---|---|
| 2007-01 to 2008-02 | 2.4 to 10.3 pp | URR in force: offshore separation |
| 2008-03 to 2008-05 | 0.19 to 0.85 pp | the gap collapses on the day the URR is removed (2008-03-03) |
| 2008-06 to 2009-04 | 1.1 to 4.0 pp | the gap reopens: lending limits still in place, plus the 2008 crisis |
| 2009-05 onward | 0.10 to 0.65 pp | the markets are connected |

The onshore swap-implied differential (THBFIX minus USD LIBOR) stayed close to the policy differential throughout. It was the offshore side that diverged.

**Rule.**
- THB is excluded from **all** strategy universes (EM, combined, options) at every month-end before its start date $T_{\text{THB}}$. Its data stays in the processed panels.
- Daily onshore/offshore gap at the 3M tenor:
  $$g_d = \widehat{\Delta i}^{\,\text{THB3M}}_d - \left(i^{\text{THBFIX 3M}}_d - i^{\text{USD LIBOR 3M}}_d\right)$$
  where $\widehat{\Delta i}^{\,\text{THB3M}}_d = 4\,(\log S_d - \log F^{3M}_d)$ in USD per THB, in percentage points.
- Monthly measure: $G_m$ = median of $|g_d|$ over the weekdays of calendar month $m$.
- **Revised rule.** $T_{\text{THB}}$ is the first month-end $t$ that meets all three conditions:
  - $t$ is on or after 2008-04-30 (the first full month-end after the URR was removed);
  - $t$ falls after the end of THB's **last class-A episode** in the pre-evaluation CIP gap screen (D0.12);
  - $G_t$, $G_{t-1}$ and $G_{t-2}$ are all below **1.0 pp**.
- THB is included from month-end $T_{\text{THB}}$ onward: the first THB signal is formed at $T_{\text{THB}}$, and its first outcome is the next month's return.
- The rule uses data-quality information only (no returns), on pre-evaluation data.
- No synthetic onshore forward is constructed.

**Result:** $T_{\text{THB}}$ = **2009-07-31**. THB's last class-A episode is 2008-09 to 2009-04. $G_m$ at 3M was 0.55, 0.43 and 0.27 pp in 2009-05, 2009-06 and 2009-07.

**Why the rule was revised.**
- The original rule (Revision 1) set a one-time start date at the first three-month window below 1.0 pp, which gave 2008-05-30. That window was a brief convergence right after the URR ended. On 2008-05-30 the daily gap was already 2.73 pp, and the separation returned from 2008-06 to 2009-04.
- The 2008-09 to 2009-04 episode has the same tickers, the same mechanism and the same evidence as the 2007 episode, which is excluded. The same evidence standard should apply to both.
- The episode covers the 2008-2009 carry crash, the months that carry the most weight in the baseline results.
- Removing currency-periods with large CIP deviations ex post is standard practice in the carry literature (for example, Lustig, Roussanov and Verdelhan 2011 drop such periods, including Malaysia after 1998). It is acceptable because the criterion is a data-quality measure, not returns.
- **Transparency note:** this rule was revised after seeing the gap data. No return data was looked at.
- **Diagnostic sensitivity check (Stage 1):** THB from 2008-05-30, the result of the original rule. It includes months with inconsistent data, so it is not a tradable strategy. Its only purpose is to show whether the exclusion drives the results, which guards against a selection bias (class-A episodes tend to coincide with crises).

#### D0.12 Time-series CIP gap screen for all currencies (LOCKED procedure; results filled in Revision 1)

**Why.** The Stage 0 CIP check reported median gaps over the whole pre-evaluation period. A median can hide a long episode, as it did for THB in 2007.

**Procedure** (pre-evaluation only):
- For every currency with a matching local short rate (the rates used in notebook 01, Step D), compute the daily gap $g_d$ at 3M (and at 1M where available), defined as in D0.11 with the currency's local rate.
- Monthly gap $\bar g_m$ = median of daily $g_d$ (signed) in month $m$.
- Deviation from the currency's own normal level: $d_m = \bar g_m - \operatorname{median}_m(\bar g_m)$. This removes structural offsets such as the BRL NDF discount or a policy-rate proxy.
- An **episode** is 3 or more consecutive months with $|d_m| > 1.5$ pp at 3M.
- Each episode gets a proposed class:
  - **A, inconsistent:** spot and forward likely come from different markets. The class needs Theo's explicit approval; approved class-A episodes are then treated by the rule below. THB's two class-A episodes are handled by D0.11.
  - **B, segmented but consistent:** an offshore market that is internally consistent (NDF settling against an onshore fixing, CNH, offshore TRY swaps). Keep, flag, robustness check.
  - **C, stress episode:** a short dislocation in an integrated market (for example the 2008 USD funding squeeze). Keep, flag.
- The screen is **report-only**. No universe changes besides D0.11 without Theo's approval.

**Treatment of approved class-A episodes (LOCKED, Revision 2).** For any currency, an approved class-A episode running from month $m_s$ to month $m_e$ is handled as follows:
- **Exclusion.** The currency is excluded from all strategy universes at every month-end from the end of month $m_s - 1$ onward, so that no position is held during the episode.
- **Re-entry measure.** $G'_m$ is the median over the weekdays of month $m$ of $|g_d - c|$, where $c$ is the currency's normal level (its median monthly gap). Removing $c$ handles structural offsets such as the BRL NDF discount.
- **Re-entry.** The currency re-enters at the first month-end $t$ after $m_e$ at which $G'_t$, $G'_{t-1}$ and $G'_{t-2}$ are all below 1.0 pp.
- **THB's two pre-evaluation episodes** are governed by D0.11, which uses the raw gap. THB's normal level is close to zero, so the difference does not matter. Any later THB episode, including one in the evaluation period, falls under this general rule.

**Pre-commitment for Stage 7 (LOCKED, Revision 2).** Before any evaluation-period strategy computation, Stage 7 reruns this screen on 2021-07 to 2026-06:
- **USD rate:** SOFR or OIS, because USD LIBOR stops in 2023-2024.
- **Normal level $c$:** the currency's median monthly gap over the evaluation period. It is computed in Stage 7, when evaluation data may be used, because the change of USD reference rate shifts the level.
- **Fixed now:** the thresholds (1.5 pp and 3 months for an episode, 1.0 pp and 3 months for re-entry), the classes and the treatment above. They are not changed after seeing evaluation data.
- **Approval:** Theo approves the class of each evaluation-period episode before any evaluation-period return is computed.
- **Reporting:** a class-A exclusion is a data-validity decision, not a trading rule. So every stage that applies one reports the excluded version as the main result, plus a diagnostic version without the exclusion. In Stage 1 that is the THB check in D0.11; in Stage 7 it applies to any evaluation-period class-A episode.

**Result:** 33 episodes at 3M in 26 screened currencies, all in EM currencies: **class A 2** (THB 2007-01 to 2008-02 and THB 2008-09 to 2009-04; both approved by Theo and handled by D0.11), **class B 25** (BRL 2, CLP 1, CNH 3, COP 3, INR 9, PEN 6, TRY 1), **class C 6** (CLP 1, HUF 2, KRW 2, THB 1). Full list with causes and reasons: `outputs/tables/cip_gap_episodes.csv`.

**Theo's decisions (Revision 2):** guiding principle: **everything is judged from the standpoint of actual trading**, so months in which the data cannot represent a real trade are not used. The two THB class-A episodes are approved and handled by D0.11. All class-B and class-C episodes are kept as proposed: flagged, not excluded.

#### D0.13 Data organization: interim layer (LOCKED)

- Notebook 00 combines the raw files into four category files in `data/interim/` (local only, gitignored):
  - `fx_spot_forward_long.parquet`
  - `fx_options_long.parquet`
  - `rates_long.parquet`
  - `macro_long.parquet`
- **Category assignment:**
  - **rates:** `g10_interest_rates`, `g10_rates_gaps`, `em_interest_rates`, `em_onshore_rates`, `usd_riskfree`;
  - **macro:** `global_risk`, `macro_market_proxies`, `em_risk`, `fx_carry_benchmarks`.
- **What the interim files contain:**
  - long format (`date, ticker, field, value, source_file`);
  - numbers parsed;
  - rows after 2026-06-30 dropped;
  - the 7 duplicate macro tickers removed (D0.9).
- No other cleaning happens at this layer. Weekend rows and gaps are kept; calendar decisions stay in notebook 01.
- Notebook 01 reads only from `data/interim/`. The processed panels must be identical to the pre-revision version.
- A master series table (`outputs/tables/series_master.csv`) lists every ticker with a plain-English description.

### Open issues / revisit later

- **Missing workbook:** `FX_extra_data.xlsx` was not delivered (two metadata CSVs were found instead). The outline's statement that its values match the parquet files could not be re-checked. Not needed.
- **Onshore or offshore:** the status of the THB spot ticker, and of the PHP-family, KWO and IHO forward quotes, is unconfirmed. Optional: Theo checks the Bloomberg DES pages of `THB Curncy`, `THB1M Curncy`, `KWO1M Curncy`, `IHO1M Curncy` and `PHP1M Curncy` if a terminal is available. No current rule depends on the answer.
- **Stage 1 baseline choices** (k, weighting, rebalancing day): resolved before Stage 1 as D1.1 to D1.12.
- **Daily forward return method** for Stages 2 and 6. Recommended: spot return plus daily carry accrual as the default, and daily mark-to-market of the held forward for G10 as a check.
- **For Stage 1:** the KRW 1M forward (`KWO1M`) is thin in 2016-11 to 2017-12 and 2020-05 to 2020-09. Check how many KRW month-ends rely on fallbacks, and whether a 3M-based carry is needed as a substitute.
- **For Stage 1:** funding currencies (EUR, CHF, DKK, JPY, CAD) show large negative 1M implied-differential spikes in late 2008 (CIP basis blowout), and 1M forwards that span year-end can carry turn-of-year effects. These are real, tradable prices and are kept, but they affect carry rankings in those months.
- **For Stage 3:** option signals at month-end must use the same `source_date` as the FX month-end values of that currency.
- **FOMC dates** need to be collected externally for Stage 6.
- **Stage 7 data-quality screen:** before any evaluation-period computation, rerun on 2021-07 to 2026-06:
  - stale runs and jumps;
  - forward-point scale consistency;
  - crossed quotes;
  - the CIP gap time-series screen, with the pre-committed thresholds and treatment (D0.12).

  Any evaluation-period CIP or rate analysis must use OIS or SOFR, because LIBOR stops in 2021 to 2024. PHIREF stops in 2023-06.

**Gate status (outline Section 6, Stage 0):**
- *Quote conventions verified with spot checks on several currency pairs:* **satisfied** (11 known-event checks, worked inversion examples, RR sign checks).
- *Sample split dates recorded in the decision log:* **satisfied** (D0.1).
- *Theo can state from memory the number of currencies, G10 and EM lists, option coverage, macro series, frequencies, sample start and end:* **deferred by Theo** (2026-12-18). The facts are in `outputs/stage_0_summary.md`, Section 2. Workflow step 3 (Theo explains the notebooks in his own words) is also deferred.
  - *Change on 2026-12-19 (Theo):* this item was first planned as a short quiz before the Stage 1 review. It is now moved, together with the self-review, to the **end-of-project review** (D1.16), so that the project moves faster. Nothing else about the gate changed.

**Variants added to log:** 0 (running total 0).

---

## Stage 1: Baselines

**Date:** design choices agreed by Theo on 2026-12-18 (D1.1 to D1.11) and 2026-12-19 (D1.12), before the Stage 1 prompt was written. Run by Claude Code on 2026-12-19. Reviewed in chat on 2026-12-19; D1.13 to D1.16 added by Theo on 2026-12-19.

**What was done:**
- Housekeeping from Stage 0: H1 (THB 2008-09 episode text in `cip_gap_episodes.csv`) and H2 (NDF ratio-test wording in notebook 01). Notebook 01 was rerun; the regression check still shows 0 differing cells.
- Notebook 02 (`02_baseline_carry.ipynb`):
  - carry signals and monthly currency returns, with the D1.7 exit rule;
  - unscaled carry baselines on G10, EM, Combined and Options;
  - the k grid and the D1.8 checks;
  - stress episodes, the benchmark comparison and the KRW thin-month count.
- Notebook 03 (`03_vol_targeting_baseline.ipynb`):
  - daily returns (D1.5) and the daily-to-monthly identity;
  - ex-ante volatility (D1.6) and the vol-targeted baselines;
  - the uncapped and EWMA diagnostics, and forecast versus realized volatility.
- Shared code in `src/data.py`, `src/signals.py`, `src/backtest.py` and `src/metrics.py`. Full report: `outputs/stage_1_summary.md`.

**Key results** (gross; discovery = return months 2007-02 to 2018-06, T = 137; validation = 2018-07 to 2021-06, T = 36):
- **Unscaled Sharpe ratio, discovery / validation:** G10 0.15 / 0.23, EM 0.45 / 0.33, Combined 0.47 / 0.42, Options 0.42 / 0.24. The approximate standard errors are about 0.30 / 0.58. Skewness is negative in every cell. The crashes are 2008-10, the 2013 taper tantrum and 2020-03.
- **Vol-targeted, on the common sample from 2007-05, discovery / validation:** G10 0.06 / −0.04, EM 0.27 / 0.18, Combined 0.48 / 0.23, Options 0.38 / 0.06.
  - It does not improve on the unscaled baseline. Every difference is within one standard error.
  - It helps in long crises (2008) and hurts in sudden crashes from calm markets (2013, 2015-01, 2020-03), because the scale is above 1 just before them.
  - $\sigma^*$ = 8.77% / 7.04% / 6.54% / 7.34% (G10 / EM / Combined / Options). The 2x cap binds in 0 to 5 of 171 months. Without the cap, the Sharpe ratio is exactly invariant to $\sigma^*$.
- **Combined** is mostly long EM against short low-yield G10: 7.6 of 8 long slots are EM, and G10 fills two thirds of the short slots.
- **Benchmark correlations:** G10 vs DBHVG10U 0.94; Combined vs DBHVBUSI 0.85; Combined vs FXCTEM8 0.68. DBHVG10U and DBHVBUSI are frozen from 2020-03-24 and used only up to the 2020-02 return.
- **D1.8 checks** change Sharpe ratios by at most 0.08. The THB diagnostic (from 2008-05-30, not tradable) slightly lowers the EM result, so the class-A exclusion does not flatter the main result.
- **D1.5 identity:** 4,548 of 4,617 currency-months match exactly. The 69 mismatches all come from D0.6 fallback source dates.
- **Daily versus monthly volatility:** daily-based volatility of the held portfolios exceeds monthly volatility on discovery (G10 10.6% against 8.8%, a variance ratio of about 0.69). See Open issues.

### Decisions and reasons

#### D1.1 Universes (LOCKED)

Baselines are run on four universes. Membership at each month-end comes from `outputs/tables/currency_metadata.csv` (`include_from`, `include_to`, `options_from`, `in_options_universe`):
- G10 (9);
- EM (16 to 18);
- Combined (25 to 27);
- Options universe (19 to 21).

Reason: outline Section 5.2 requires baselines on both the full universe and the options universe, so that option-signal strategies are compared on the same set of currencies. The G10 part of the options universe equals G10, so it needs no separate run. An EM-only options universe can be added later if Stage 3 or 4 needs it.

#### D1.2 Portfolio construction and k (LOCKED)

- At each month-end $t$, rank the currencies in the universe by carry $c_{i,t} = \log S_{i,t} - \log F_{i,t}$ (1M forward, USD per foreign).
- Go long the top $k$ and short the bottom $k$, with equal weights $+1/k$ and $-1/k$.
- The portfolio return is $r_{p,t+1} = \frac{1}{k}\sum_{\text{long}} r_{i,t+1} - \frac{1}{k}\sum_{\text{short}} r_{i,t+1}$, with $r_{i,t+1} = \log S_{i,t+1} - \log F_{i,t}$.
- Hold for one month.
- **k is fixed per universe:** G10 = 3, EM = 5, Combined = 8, Options = 6, roughly one third of each universe.

Reason: long 3 / short 3 is the classic G10 specification. A fixed k is more transparent than "one third each month", and the number of currencies in the portfolio stays constant when THB or CNH enter.

#### D1.3 k sensitivity (LOCKED; exploration)

| Universe | k values |
|---|---|
| G10 | {2, 3, 4} |
| EM | {3, 4, 5, 6, 7} |
| Combined | {6, 7, 8, 9, 10} |
| Options | {4, 5, 6, 7, 8} |

Run on the discovery period and log each run in `variant_log.csv` with `origin = grid`. Report the whole grid (outline 5.5), not the best cell.

#### D1.4 Rebalancing day and prices (LOCKED; follows D0.6)

- Rebalance at the last weekday of each month, using the D0.6 month-end rule and its `source_date`.
- Use the mid price; where mid is missing, use PX_LAST and flag the observation.
- The value-date mismatch between the 1M forward and the next month-end spot is a standard approximation. It is documented in the notebook, not corrected.

#### D1.5 Daily returns for volatility estimation (LOCKED)

Daily return of currency $i$ on day $d$ of the holding month after month-end $t$:
$$r_{i,d} = \Delta \log S_{i,d} + \frac{c_{i,t}}{N_{t+1}}$$
where $N_{t+1}$ is the number of weekdays in the holding period (after $t$, up to and including $t+1$).

The daily returns of a holding month then add up exactly to the monthly return $\log S_{i,t+1} - \log F_{i,t}$. This identity is a **required sanity check**, with any mismatch (for example from fallback dates) counted and explained. Daily mark-to-market of the held forward remains an open alternative for Stages 2 and 6.

#### D1.6 Volatility-targeting baseline (LOCKED)

- **Forecast (primary): ex-ante volatility of the current portfolio.**
  $$\hat\sigma_t = \sqrt{252\, w_t^\top \hat\Sigma_t\, w_t}$$
  where $w_t$ are the weights chosen at month-end $t$ and $\hat\Sigma_t$ is the sample covariance of the daily currency returns (D1.5) over the 63 trading days ending at $t$.
  - This equals the volatility of a pseudo-portfolio that held today's weights over the last 63 days.
  - Reason: the strategy's own past returns come from earlier, different holdings; today's weights describe the portfolio actually about to be held. This is common practice.
- **Alternative (exploration, logged):** EWMA covariance with $\lambda = 0.94$.
- **Scaling:** $s_t = \min(\sigma^* / \hat\sigma_t,\ 2)$, applied at month-end $t$ and held for the month.
  - $\sigma^*$ is the annualized realized volatility of the unscaled baseline's monthly returns over the discovery period, computed separately for each universe.
  - $\sigma^*$ uses the whole discovery period. Without the cap this changes only the level of returns, not the Sharpe ratio. With the 2x cap it matters slightly. This is documented.
- The same $\sigma^*$ is used in validation.
- Compare forecast and realized volatility, and comment on any systematic gap (daily-based forecasts versus monthly realized volatility).

#### D1.7 Missing data (LOCKED)

- **Missing at entry.** A currency enters the ranking at month-end $t$ only if it is in the universe at $t$ and has a valid carry at $t$ (spot and 1M forward under D0.6). Otherwise it sits out that month, and the portfolio is formed from the remaining currencies. This uses only information known at $t$.
- **Missing at exit.** If a held currency has no valid price at $t+1$ even after the D0.6 fallback, the position is closed at the latest available daily mid within the holding month, and the observation is flagged and counted.
- A currency is **never** excluded at $t$ because its price at $t+1$ is missing. That would use future information (survivorship bias).
- If there is no daily price at all after $t$, report it explicitly; it is not expected to occur.

#### D1.8 Robustness and diagnostic checks (LOCKED; from D0.5 and D0.11)

Run next to the main baselines on the affected universes:
- **Robustness checks:**
  - MYR dropped from 2016-11-30;
  - PEN dropped entirely;
  - CHF floor months (2011-09 to 2015-01) excluded.
- **Diagnostic only:** THB from 2008-05-30. It includes inconsistent months, so it is not tradable.

Log each run in `variant_log.csv` with `origin = pre-registered`.

#### D1.9 Benchmark comparison (LOCKED)

- **Pairs:**
  - G10 baseline vs `DBHVG10U` (DB G10 Currency Harvest);
  - EM and Combined baselines vs `DBHVBUSI` (DB Balanced Harvest) and `FXCTEM8` (Bloomberg EM-8 carry).
- Pre-evaluation data only: monthly return correlations, and cumulative returns side by side.
- Describe known methodology differences, with appropriate caution where details are not certain: currency set (the DB G10 index treats USD as one of the G10 currencies), rebalancing frequency, rate-based versus forward-based carry, and funding currency.

#### D1.10 Stress episodes (LOCKED; pre-evaluation only)

- **Episodes:**
  - 2008-09 to 2009-02 (global financial crisis);
  - 2011-08 (US downgrade and euro crisis);
  - 2013-05 to 2013-08 (taper tantrum);
  - 2015-01 (SNB removes the EURCHF floor);
  - 2015-08 (CNY devaluation);
  - 2020-03 (COVID).
- 2022 and 2024-08 are in the evaluation period and are not examined until Stage 7.

#### D1.11 Reporting periods and metrics (LOCKED)

- **Periods:** discovery, validation, and discovery plus validation, reported separately. Grids (D1.3, EWMA) run on discovery only.
- **Metrics:** those of outline Section 5.4 (annualized return, volatility, Sharpe ratio, maximum drawdown, 95% monthly expected shortfall, skewness, turnover), plus performance in the D1.10 episodes. Gross returns only: transaction costs start in Stage 2.

#### D1.12 Dating convention for signals, weights and returns (LOCKED)

Every stored series carries the date at which its content becomes known:
- **Signals, ranks and weights** are dated by their **formation month-end $t$**. The weights chosen at the close of 2015-01-30 are dated 2015-01-30.
- **Realized returns** (currency returns, portfolio returns, scaled returns) are dated by their **realization month-end $t+1$**. The return $\log S_{\text{2015-02-27}} - \log F_{\text{2015-01-30}}$ is the February 2015 return and is dated 2015-02-27.
  - The return row dated 2015-01-30 is therefore the **January** return: formed at 2014-12-31, realized at 2015-01-30.
- **Daily returns** are dated by the day on which they are realized.
- **Pairing a signal with its outcome.** This happens in portfolio returns and in predictive regressions, and is the only place where the two dates meet. The weights dated $t$ are paired with the returns dated $t+1$:
  - the shift is written explicitly in `src/` with a docstring;
  - every notebook that pairs signals and returns includes a sanity check that each month's portfolio return uses the weights of the previous month-end.
- Every table and figure states which convention its date column follows.

**Reasons.**
- Each row's date is the moment its content is known, which matches outline Section 5.6 ("2015-01" means the end of January 2015).
- `load_processed()` drops dates after 2021-06-30. With realization dating, the July 2021 return (formed at 2021-06-30) is dated 2021-07-30 and is filtered out automatically, as D0.2 requires. With formation dating it would be dated 2021-06-30 and leak into validation.
- Cumulative-return and drawdown charts place each month's return at the end of that month, so crises are not shifted one month early.
- Getting the pairing shift backwards is the most common source of look-ahead. Making it explicit in one place makes it checkable.

**Alternative rejected:** dating returns by the formation date, so that the signal and its next return sit in the same row. It is convenient for regressions, but it breaks the evaluation-period filter and shifts the charts.

#### D1.13 Prompt-level specifications P1.1 to P1.15 (LOCKED, 2026-12-19)

The Stage 1 prompt filled in details that D1.1 to D1.12 left open, labelled [P1.n]. They were applied as written (`outputs/stage_1_summary.md`, Section 5), checked against `docs/outline.md` (no contradiction), and are recorded here:
- **Calendar.** $t+1$ is always the next calendar month-end, never the next available row of a currency (P1.2).
- **Prices.** Mid, with PX_LAST as the fallback, for month-end spot, the 1M forward and daily spot (P1.1).
- **Metrics (P1.3):**
  - annualized return $12\bar r$ and volatility $\sqrt{12}\,\mathrm{sd}$;
  - approximate Sharpe standard error $\sqrt{12}\sqrt{(1+SR_m^2/2)/T}$, as information only (formal Sharpe tests start in Stage 4, outline 5.4);
  - additive (non-compounded) cumulative returns and drawdowns;
  - 95% ES = mean of the lowest $\lceil 0.05T\rceil$ months;
  - bias-corrected skewness;
  - two-way turnover $\times 12$, assigned to the period of the realization month, excluding forward rolls (rolls are costed in Stage 2).
- **Ties** broken alphabetically. If fewer than $2k$ currencies are valid, $k_t = \lfloor n_t/2\rfloor$ (P1.4); this never occurred.
- **Daily returns (P1.5).** Daily prices are forward-filled across holidays (backward-looking only), and the accrual $c/N$ is added on every weekday of the holding month.
- **Ex-ante volatility (P1.6).**
  - 63-weekday pairwise sample covariance with at least 42 observations per pair.
  - $s_t = 1$ under short history (occurred once: CNH, 2010-09-30).
  - The vol-targeted series starts at 2007-04-30 (first return 2007-05). Scaled and unscaled results are compared on the common sample.
- **EWMA** with pandas `ewm(alpha = 0.06, min_periods = 63)` (P1.7).
- **D1.8 windows** are defined on the formation date (P1.8). CHF is excluded at $t$ = 2011-09-30 to 2014-12-31, which keeps the 2011-09 return and drops the 2015-01 return. Each vol-targeted check uses its own $\sigma^*$.
- **Uncapped diagnostic** (P1.9); **variant-log scheme** `S1-nnn` with description tags (P1.10); **benchmark returns** as log changes of month-end levels (P1.11); **stress episodes** by realization month (P1.12); **36-month rolling Sharpe** (P1.13).
- **Storage (P1.14).** Currency-level panels go to `data/processed/`; portfolio-level CSVs carry `formation_date` or `realization_date`.
- **Zero-spread counts** (P1.15).

#### D1.14 Interpretations made by Claude Code in Stage 1 (LOCKED, 2026-12-19)

- **D1.7 exit return** = $\log S_{\text{exit}} - \log F_t$, the literal reading of D1.7.
  - It credits the full one-month forward discount even when a position closes early, so it slightly overstates carry. A trading-consistent alternative would credit only the elapsed part.
  - Theo accepted the literal rule because the effect is negligible: 9 exit cases, of which only 1 affects a held position (KRW in EM, formed 2017-08-31).
  - **Correction (Theo, 2026-12-19, after the Stage 2 review):** the count above is wrong. Stage 2 (notebook 04, Step 6) found that **6 of the 9 exits hit a held position** in at least one universe, 9 universe-positions in the unscaled baselines: HUF formed 2008-04-30 (EM, Combined, Options), CLP 2012-01-31 (EM, Combined), PEN 2013-10-31 (Combined), IDR 2017-05-31 (Combined), KRW 2017-08-31 and KRW 2021-05-31 (EM). The Stage 1 count appears to have come from the KRW thin-month window only. In 5 of the 9 exits the exit day is the month-end itself (spot exists, the forward is missing), so the full month's carry is correct there; the overstatement is limited to a few days of carry in the other cases. The judgment "negligible" and the literal rule are kept; only the count is corrected. No Stage 1 result changes.
- **Missing carry.** A currency-month without a valid carry gets daily returns without accrual (flagged; 239 currency-days).
- **DB benchmarks.** Their monthly returns after the 2020-03-24 freeze are treated as missing. The benchmarks are a reference only. Theo decided that no further investigation is needed.

#### D1.15 KRW thin months: no 3M substitute (LOCKED, 2026-12-19)

The thin `KWO1M` data costs KRW 3 formation months (sitting out) and causes 1 early exit in EM. The baselines keep the 1M carry for KRW, as for every currency. No 3M-based carry is substituted.

#### D1.16 Gate recall items and self-review deferred to the end of the project (LOCKED, Theo, 2026-12-19)

- **What is deferred.** Gate items that test Theo's own recall or explanation are moved to an end-of-project review, together with workflow step 3 (Theo explains each notebook in his own words). Examples: Stage 0 "state from memory", and Stage 1 "Theo can explain why vol targeting changes the return profile".
- **How the review works.** Theo goes back to each stage's chat and does the quiz and the explanation there.
- **Why.** To move the project forward faster.
- **Unchanged.** Gate items that check the work itself (for example benchmark consistency) are still checked before a stage advances.

### Open issues / revisit later

- **Daily versus monthly volatility.**
  - The daily-based volatility of the held portfolios exceeds their monthly volatility on discovery: variance ratio about 0.69 (G10), 0.72 (EM), 0.67 (Options). The gap remains with the GFC months removed (G10 9.0% against 7.5%).
  - Notebook 03 attributes it to lag-1 autocorrelation of −0.02 to −0.08. That alone would give a variance ratio of only about 0.85, and "bid-ask bounce" does not apply to mid prices, so the explanation is incomplete.
  - Candidate causes: sampling noise with fat tails; genuine intramonth mean reversion; asynchronous closing snapshots across currencies (the New York 5 pm close is an assumption, not verified); stale EM quotes.
  - It matters for the Stage 3 risk targets and the Stage 6 daily triggers. A variance-ratio diagnostic is part of the Stage 2 housekeeping (`docs/handoff_notes.md`).
  - *Done in Stage 2 (notebook 03, Step 6b):* see the Stage 2 key results below.
- **Vol-targeting baseline as the H5 hurdle.**
  - It is weaker than the unscaled baseline in validation and within noise on discovery.
  - Every H5 scaling strategy is reported against **both** baselines (outline Stage 4).
  - The discovery/validation difference of a LOCKED baseline is reported, not acted on. The split matters for selecting among variants (Stage 4 onward), not for judging a fixed baseline.
- **Weak G10 hurdle.** The G10 Sharpe ratio is 0.15 (s.e. 0.30). Keep standard errors next to every G10 comparison.
- **Options k zig-zag.** The discovery Sharpe ratio across $k$ = 4 to 8 is 0.41, 0.28, 0.42, 0.32, 0.28, so the main $k$ = 6 sits at the top. When Stage 4 compares option signals with this baseline, also show $k$ = 5 and 7.
- **Zero spreads** (PHP spot 237 days, COP 164, IDR 67, PEN 65, KRW 39) are handled in Stage 2 (D2.4).

**Gate status (outline Section 6, Stage 1):**
- *Baseline behavior consistent with published carry benchmarks and the literature, with any material differences explained:* **satisfied.**
  - Positive average return, negative skew and crash episodes are all present.
  - G10 tracks DBHVG10U at 0.94.
  - The differences are explained by methodology: USD as a possible leg and 2:1 leverage in the DB G10 futures index (if DBHVG10U is that index), rate-based versus forward-based ranking, and long-only USD-funded FXCTEM8.
- *Theo can explain why vol targeting changes the return profile:* **deferred to the end-of-project review** (D1.16). The material is in notebook 03, Steps 5, 6 and 10, and in `outputs/stage_1_summary.md`, Section 3.2.

**Variants added to log:** 50 (S1-001 to S1-050; running total 50).
- 8 pre-registered / ex-ante (4 unscaled and 4 vol-targeted baselines);
- 24 pre-registered / none (4 uncapped diagnostics, 20 D1.8 checks);
- 14 grid / none (k grid);
- 4 grid / ex-ante (EWMA).

---

## Stage 2: Transaction costs

**Date:** design choices D2.1 to D2.6 agreed by Theo on 2026-12-19, before the Stage 2 prompt was written (the items first marked PROPOSED were confirmed unchanged the same day). Run by Claude Code on 2026-12-19: the first run stopped at D2.4 (ILS forward points), Theo decided D2.7, and the run was completed. Reviewed in chat on 2026-12-19; D2.8 to D2.11 and the D1.14 correction added by Theo on 2026-12-19; D2.12 confirmed by Theo on 2026-12-20.

**What was done:**
- **Housekeeping from Stage 1:** a variance-ratio diagnostic of daily versus monthly volatility in notebook 03 (Step 6b, statistics in `src/stats.py`), with the Step 6 and closing-summary text corrected; small doc fixes. No Stage 1 table or figure changed, not even byte-wise.
- **Notebook 04 (`04_transaction_costs.ipynb`):**
  - rebuild of the 8 gross baselines; daily log half-spreads of spot, forward points and the 1M forward;
  - the D2.4 zero-spread diagnosis (first run stopped on ILS forward points, 53% against the 80% rule; Theo's decision D2.7) and the backward-looking replacement;
  - spreads by group, over time and on month-ends, plus a report-only diagnostic of a spot quote break on 2016-09-21 (D2.9);
  - D2.1 costs and net results, multipliers and break-even, the cost decomposition, D2.2, D2.5 and net stress episodes; 14 sanity checks pass.
- Shared cost code in `src/backtest.py` (functions appended; no existing function changed). Full report: `outputs/stage_2_summary.md`.

**Key results** (discovery = return months 2007-02 to 2018-06, T = 137; validation = 2018-07 to 2021-06, T = 36; Sharpe s.e. about 0.30 / 0.58; vol-targeted on the common sample from 2007-05):

| Unscaled baseline | Gross Sharpe (disc / val) | D2.1 0.5x net (primary, D2.10) | D2.2 1x net | D2.1 1x net (upper bound) | D2.1 1x cost per year (disc / val) |
|---|---|---|---|---|---|
| G10 | 0.15 / 0.23 | −0.01 / −0.06 | 0.13 / 0.18 | −0.16 / −0.34 | 2.69% / 4.65% |
| EM | 0.45 / 0.33 | 0.11 / −0.01 | 0.25 / 0.22 | −0.24 / −0.35 | 4.88% / 6.10% |
| Combined | 0.47 / 0.42 | 0.18 / 0.09 | 0.31 / 0.33 | −0.11 / −0.25 | 3.80% / 5.16% |
| Options | 0.42 / 0.24 | 0.16 / −0.07 | 0.32 / 0.18 | −0.11 / −0.37 | 3.87% / 5.55% |

- **Vol-targeted, discovery / validation:** D2.1 0.5x net G10 −0.11 / −0.33, EM −0.06 / −0.15, Combined 0.18 / −0.09, Options 0.12 / −0.24; D2.2 1x net G10 0.02 / −0.13, EM 0.05 / 0.03, Combined 0.30 / 0.10, Options 0.27 / −0.04.
- **Break-even multiplier** $m^*$ of D2.1 (unscaled, discovery / validation): G10 0.48 / 0.40, EM 0.65 / 0.48, Combined 0.80 / 0.63, Options 0.80 / 0.39. Under D2.2: 2.2 (EM) to 7.9 (G10) in discovery.
- **What drives the D2.1 cost.** The spot spread is 87% to 99% of it: every position pays the spot half-spread twice a month (inside the forward ask or bid at $t$, and at the close at $t+1$). The cost depends on gross exposure, not turnover; the vol-targeted cost is exactly $s_t$ times the unscaled cost.
- **D2.2** costs 6% (G10) to 30% (EM) of D2.1 in discovery. **D2.5** (fixed discovery medians) is cheaper on average than D2.1, but D2.1 costs 3.5x to 4.2x the fixed level in the GFC.
- **G10 against EM (gate item).** Median discovery half-spreads: spot 1.88 bp (G10) against 3.94 bp (EM); 1M forward 2.04 against 6.19 bp. NDF currencies have tight spot but wide forward points (median points half-spread 2.24 bp against 0.65 bp for deliverable EM). Spreads widen in the GFC (EM 2.6x to 2.7x, G10 2.0x to 2.2x their discovery median). Month-end spot spreads are 1.41x the all-day mean in G10 and 1.10x in EM.
- **D2.4.** 41 of 42 currency-components with zero spreads pass the 80% rule; ILS forward points fail (D2.7). The treatment raises trade-day spreads by at most about 0.25 bp; positions using any replaced spread carry at most 2.6% of the cost. No trade day uses an unresolved spread.
- **Variance-ratio diagnostic (notebook 03, Step 6b).** Single currencies have $VR(21)$ close to 1 (EUR 1.06 on discovery; none of 27 significantly below 1). The long-short portfolios are at 0.69 to 0.83 on discovery but not significantly below 1 (Lo-MacKinlay $z^*$), and above 1 in validation. Eight EM currencies (MYR, KRW, THB, IDR, INR, PHP, ILS, CLP) are recorded before the New York close (lag +1 correlation with EUR 0.11 to 0.31); this explains about a third of the EM portfolio gap. Sampling noise is a sufficient explanation for the rest. Four one-day bad prints in daily spot (PEN 2011-01-14, 2011-01-24, 2012-02-01; PHP 2010-10-04) fall on no month-end.

**Theo's framing (2026-12-19):** the main question of the project is which methods improve the strategy. Transaction costs are a secondary layer that must be reported honestly, but they are not where effort should go. So the cost model follows a standard, conservative academic convention, rather than modelling execution in detail.

### Decisions and reasons

#### D2.1 Primary cost model: conservative full round trip every month (LOCKED; primary multiplier set to 0.5x by D2.10)

- **Rule.** Every position is treated as **opened and closed every month**, whether or not the currency stays in the portfolio. It opens at the forward bid or ask at month-end $t$ and closes at the spot bid or ask at $t+1$.
- **Net log return per unit of notional** (USD per foreign, bid and ask as converted in Stage 0, D0.8):
  - long ($w_{i,t} > 0$): $r^{\text{net}}_{i,t+1} = \log S^{\text{bid}}_{i,t+1} - \log F^{\text{ask}}_{i,t}$;
  - short ($w_{i,t} < 0$): $r^{\text{net}}_{i,t+1} = \log F^{\text{bid}}_{i,t} - \log S^{\text{ask}}_{i,t+1}$.
- **Portfolio level.** Net return = gross mid return minus $\sum_i |w_{i,t}|\,(h^F_{i,t} + h^S_{i,t+1})$:
  - $h$ is the log half-spread (ask side for a buy, bid side for a sell), with $F$ the 1M outright forward and $S$ spot;
  - for vol-targeted portfolios, $w$ is the scaled weight $s_t w_t$.
- **D1.7 early exits** close at the spot bid or ask of the exit day.
- **Reason.** Much of the academic carry literature uses this convention, and it is simple and transparent. It is an **upper bound** on the cost of a monthly forward strategy:
  - in practice a continuing position in a deliverable forward is rolled with an FX swap, which pays only the forward-point spread;
  - an NDF settles at the fixing without a spread.
  - Because every position pays every month, the cost depends on gross exposure $\sum_i |w_{i,t}|$, not on turnover.
- **Alternative rejected as primary:** the trading-realistic model (D2.2). Claude proposed it; Theo chose the conservative convention because it is the literature standard and costs are secondary.
- **Monthly only.** The model needs no daily mark-to-market of the held forward. That method stays open for Stage 6 only.

#### D2.2 Trading-realistic cost model as a robustness check (LOCKED; proposed by Claude, confirmed by Theo 2026-12-19)

A lower-cost reference, reported next to D2.1 so that readers see the range:
- **Deliverable currencies.** The part of a position that continues with the same sign from $t-1$ to $t$, $\min(|w_{i,t-1}|, |w_{i,t}|)$, is rolled with an FX swap and pays only the forward-point half-spread. A position that is reduced or closed pays the spot half-spread at $t$. A position that is new or increased pays the outright forward half-spread at $t$.
- **NDF currencies** (BRL, CLP, COP, IDR, INR, KRW, PEN, PHP). The maturing NDF settles at the fixing, which has no spread. Every position $|w_{i,t}|$ pays the half-spread of a new NDF at $t$.
- The exact formulas are written in the Stage 2 prompt.

#### D2.3 Cost multipliers and break-even cost (LOCKED; D2.10 makes 0.5x the primary level)

- **Multipliers.** Results are reported with all quoted half-spreads multiplied by 0.5, 1 and 2:
  - quoted Bloomberg spreads can overstate what large institutions pay (0.5x);
  - large trades add market impact beyond the quoted spread, especially in EM (2x).
- **Break-even.** For each baseline, the multiplier $m^*$ at which the mean net return reaches zero, and the implied average monthly round-trip cost in basis points.
- **Reason.** The project has no trade size and no volume data, so market impact cannot be modelled. Reporting the range and the break-even level lets a reader compare with their own costs.

#### D2.4 Zero and missing spreads (LOCKED; parameters proposed by Claude, confirmed by Theo 2026-12-19)

**Diagnose first (LOCKED).** Before any net return is computed, test, on pre-evaluation data, whether the zero-spread days (bid = ask) are data artifacts. Check whether they coincide with:
- local holidays or forward-filled prices;
- the Stage 0 stale runs (`stale_runs_fx.csv`);
- days with bid = ask = PX_LAST, or isolated single days.

Report the share of zero-spread days in each category, per currency.

**Reason.** In an illiquid OTC market dealers widen their quotes, so a true zero spread is not expected. The zero-spread days concentrate in the least liquid EM currencies (PHP, COP, IDR, PEN, KRW), while G10 has almost none. This points to composite-quote artifacts (one contributor, stale quotes, one price filled into both sides). Theo questioned whether zero spreads must be artifacts, so this is tested rather than assumed.

**Decision rule:**
- If at least 80% of a currency's zero-spread days fall in at least one artifact category, all its zero spreads are treated as missing quotes.
- Otherwise, stop and report to Theo before computing net returns for that currency.

**Treatment of missing quotes** (zero spreads judged to be artifacts, crossed quotes set to missing in Stage 0, and missing bid/ask such as ZAR 1M in 2007-09 to 2008-06):
- **LOCKED:** replace with a **backward-looking** typical spread, using only days up to the trade day.
- **Window:** the median of positive relative half-spreads over the 20 weekdays ending at the trade day, with at least 5 positive observations; otherwise 60 weekdays; otherwise 250; otherwise stop and flag.
- **Component level:** apply this separately to the spot spread and to the forward-point spread. The outright forward spread is built from both, so a zero spot spread also understates the forward spread.

#### D2.5 Fixed-cost robustness check (LOCKED; level proposed by Claude, confirmed by Theo 2026-12-19)

- **LOCKED (Theo's proposal):** a version with a constant cost level, as a robustness check next to the time-varying quoted spreads.
- **Reason it is not the primary model.** Spreads widen in crises (2008, 2020-03), exactly when carry crashes and vol-targeted portfolios trade most. A constant cost would understate crisis costs, which matters when comparing scaling strategies.
- **Level:** for each currency and instrument (spot, 1M forward), the median quoted half-spread over the discovery period, after D2.4, held constant. This isolates the effect of time variation in spreads without choosing an arbitrary number. It uses a discovery-period statistic, which is acceptable for a cost robustness check (not a signal or trading rule) and is documented.
- **Fees.** FX forwards and NDFs are OTC instruments with no separate exchange fee or commission. The dealer is paid through the spread, so the quoted spread is the main cost. Brokerage and collateral costs are ignored, as is usual in research.

#### D2.6 Scope and reporting (LOCKED; proposed by Claude, confirmed by Theo 2026-12-19)

- **Strategies.** Net results for the 8 Stage 1 baselines (4 universes × unscaled and vol-targeted), on discovery, validation and both. Gross and net are shown side by side.
- **Decomposition** (for the gate item): cost by currency and by component (spot versus forward); average quoted half-spreads over time for G10 and EM, including 2008 and 2020-03.
- **Not new variants.** Cost scenarios (0.5x, 1x, 2x; D2.2; D2.5) are reporting conditions, not strategy variants, and are not added to `variant_log.csv`. From Stage 2 on, every new variant is logged with net metrics under D2.1 at 1x. *Amended by D2.10 (2026-12-19): logged net metrics use D2.1 at 0.5x, with D2.2 at 1x alongside.*
- **Shared code.** The cost model goes in `src/backtest.py`, so all later stages use it (outline Stage 2).

#### D2.7 ILS forward-point zero spreads treated as missing (LOCKED, Theo, 2026-12-19)

- **Problem.** ILS forward points failed the D2.4 80% rule: 53% of their 131 zero spreads (2007: 51, 2008: 55, 2011: 25) fall in at least one artifact category. The 61 uncategorized days are all in 2007-2008. They come in blocks of consecutive days in which bid = ask moves every day and PX_LAST differs from it, so they are neither repeated, stale, bid = ask = last, nor isolated.
- **Decision.** The ILS zero points spreads are treated as missing quotes and replaced under D2.4. The diagnosis itself is not changed.
- **Reasons** (Claude Code's recommendation, accepted by Theo): the pattern looks like one contributor's price filled into both sides of the composite, an artifact that none of the five LOCKED categories describes; treating zeros as missing raises the cost (the conservative direction); the effect is negligible either way (about 0.2 bp in 7 held portfolio-months).

#### D2.8 Log points component floored at zero (LOCKED, Theo, 2026-12-19; proposed by Claude Code)

- On 76 days the raw points spread is positive but $h^P = h^F - h^S \le 0$ in logs (TRY 33, ZAR 24, MXN 9, others; down to −4.23 bp).
- **Cause.** The definition $h^P := h^F - h^S$ (Stage 2 prompt, P2.2, written by Claude) is exact only up to a second-order term: when the forward points are large relative to the spot spread, the log ratio of the outright forward ask to bid can fall slightly below that of spot.
- **Rule.** $h^P_{\text{eff}} = 0$ on these days, so $h^F_{\text{eff}} = h^S_{\text{eff}}$ (conservative), and the day is not used as a positive observation in the D2.4 replacement windows.

#### D2.9 Spot quote break on 2016-09-21: recorded, not corrected (LOCKED, Theo, 2026-12-19; proposed by Claude Code)

- From 2016-09-21 the quoted spot half-spreads of the most liquid pairs widen (median over the following year against the year before: GBP 7.9x, CAD 4.8x, JPY 3.9x, EUR 3.1x), while several EM spot spreads narrow (PHP 0.40x, IDR 0.44x, BRL 0.45x) and forward points do not move. This is read as a change in how the spot composite is built (contributors or source), not a market event.
- **Rule.** D2.1 and D2.2 keep the quoted spreads. The break is reported next to every cost comparison across periods. It inflates the measured G10 cost after 2016 (G10 D2.1 1x: 2.42% a year in 2007-02 to 2016-09, 4.20% in 2016-10 to 2018-06, 4.65% in validation), and therefore G10 validation net levels.
- Optional: Theo checks the BGN pricing source of `GBP Curncy` and `EUR Curncy` around 2016-09-21 on a terminal. No rule depends on the answer.

#### D2.10 Cost reporting from Stage 4 on: D2.1 at 0.5x primary, D2.2 at 1x alongside (LOCKED, Theo, 2026-12-19)

**What changed.** D2.1 stays the primary cost model, but its primary level is **0.5x the quoted half-spreads** instead of 1x. D2.2 at 1x is reported next to it for every strategy. D2.1 at 1x stays in the reports as the upper bound. Amends D2.1, D2.3 and D2.6.

**Rules:**
- **Primary:** D2.1 at 0.5x.
- **Alongside, for every strategy and baseline from Stage 4 on:** D2.2 at 1x.
- **Upper bound:** D2.1 at 1x (and 2x where D2.3 requires it).
- **Conclusion rule:** a strategy is said to improve net performance only if D2.1 at 0.5x and D2.2 at 1x agree in direction. Otherwise the result is reported as cost-dependent.
- **Variant log:** net metrics in `variant_log.csv` use D2.1 at 0.5x (D2.6 amended), with D2.2 at 1x in the metrics tables.
- D2.2 is kept at 1x, not 0.5x: D2.2 already removes the full-round-trip upper bound, and halving its spreads as well would stack two favorable assumptions.

**Why 0.5x.**
- Quoted FX spreads are known to exceed effective spreads (Lyons 2001). Menkhoff, Sarno, Schmeling and Schrimpf (2012, JFE, "Currency momentum strategies") impose the full quoted spread in their main cost table but state that it is too large relative to effective spreads. The same authors, in later work on currency order flow, follow Goyal and Saretto (2009) and use 50% of the quoted spread as the effective spread, noting that even this seems conservative and citing Gilmore and Hayashi (2011), who find costs likely much lower than the 50% rule.
- Our quotes are Bloomberg BGN composites at the New York close on month-ends, which look wider than executable spreads: month-end spot spreads are 1.41x the all-day mean in G10, and the quoted spreads widened at the 2016-09-21 composite break (D2.9). So 0.5x of these quotes is still conservative relative to the literature's data.

**Why D2.2 alongside.** D2.1 charges every position a full round trip every month, so its cost depends on exposure and on which currencies are held, but not on turnover. Scaling it by 0.5 does not change that. As the only yardstick for comparing strategies, it would understate the cost disadvantage of high-turnover strategies (momentum, H6; intra-month de-risking, H7) and of strategies whose scale changes often (H5), while rewarding strategies that hold low-spread currencies. D2.2 charges by trades, so the two models together cover both failure modes.

**What information was looked at.** The change was made **after seeing the Stage 2 results**: under D2.1 at 1x every baseline is unprofitable net in both periods; under D2.1 at 0.5x the unscaled Combined, Options and EM baselines are positive in discovery (G10 about zero) and mixed in validation. No evaluation-period data was looked at, and no strategy selection depends on the cost level yet. The change is recorded openly for that reason.

**Alternatives considered and rejected:** D2.2 as the primary model (cleaner economically, but a larger change after seeing results); D2.1 at 1x as the only primary measure (turnover-blind and far above executable cost on these quotes); rebalancing on a day other than month-end to avoid month-end spreads (Theo, not pursued: changes gross returns through rebalancing-timing luck, needs a rebuild of the Stage 1 calendar, and the month-end widening is more likely a feature of the New York 5 pm composite than of month-end trading itself).

**Implementation.** No rerun is needed: `net_performance.csv` and `net_returns_monthly.csv` already hold the `d21_0.5x` and `d22_1x` scenarios. Notebook 04's text, the methods notes and the artifact registry are updated in the Stage 3 housekeeping.

#### D2.11 Prompt-level specifications P2.1 to P2.12 (LOCKED, 2026-12-19)

The Stage 2 prompt fixed details that D2.1 to D2.6 left open, labelled [P2.n]. Theo sent the prompt unchanged; Claude Code applied them as written (`outputs/stage_2_summary.md`, Section 5):
- **P2.1** variance-ratio diagnostic (overlapping sums within subperiods, Lo-MacKinlay robust $z^*$, autocorrelations, lead-lag correlations, subperiods 2007-02 to 2009-06, 2009-07 to 2018-06, validation).
- **P2.2** log half-spreads $h^S$, $h^F$ and $h^P := h^F - h^S$; zero and negative points spreads detected in the raw quote direction (see D2.8).
- **P2.3** the five artifact categories, with holidays from the `holidays` package (pinned 0.111) and the next day allowed in the "isolated" category (diagnosis, not trading).
- **P2.4** stop rule applied literally (it stopped the first run on ILS points).
- **P2.5** replacement on every weekday from positive observed values only; unresolved days allowed only off trade days (94 days, all at the start of a series).
- **P2.6** trade-day spreads on the D0.6 source dates; early exits at the exit day; the whole round trip formed at $t$ charged to the return dated $t+1$.
- **P2.7** currency-level spread and cost panels local only; **P2.8** multipliers and break-even definitions; **P2.9** D2.2 formulas (no terminal liquidation); **P2.10** D2.5 levels from each currency's `include_from` to 2018-06-29; **P2.11** scenarios are not variants; **P2.12** spreads by group over time.

#### D2.12 Interpretations made by Claude Code in Stage 2 (LOCKED, confirmed by Theo 2026-12-20)

- **Holiday calendars:** EUR = TARGET; CNH = China plus Hong Kong; raw points rounded to 6 decimals for exact comparisons.
- **D2.2 early exits:** all six held exits pay the exit-day spot half-spread, and the position counts as new at the next formation date.
- **D2.2 monthly timing:** in 4 single vol-targeted months the D2.2 cost exceeds D2.1 (D2.2 charges a reduction at $t$, D2.1 at $t+1$ of the previous position); totals are always lower.
- **Arithmetic versus geometric mid:** the half-spread formula is exact around the geometric mid, while gross returns use the arithmetic mid (D1.4); the gap is reported (median 0.0016 bp, maximum 1.24 bp), not corrected.
- **Report-only additions:** Step 5b (2016 break) and the month-end versus all-day spread comparison.

### Open issues / revisit later

- **Stage 3 housekeeping:** notebook 04 text, methods notes and artifact registry for D2.10; any Stage 1 notebook text that states "1 held early exit" corrected (D1.14 correction; no result changes). Listed in `docs/handoff_notes.md`.
- **Stage 3, daily risk targets.** The variance-ratio result supports daily realized volatility as a monthly risk target for single currencies. For portfolios that mix time zones, the asynchronous part must be handled (for example lag-1 cross-covariances, or two-day returns). The rule is fixed in the Stage 3 prompt.
- **Bad prints in daily spot** (PEN 2011-01-14, 2011-01-24, 2012-02-01; PHP 2010-10-04): one-day spikes that reverse fully the next day. A pre-specified rule for daily inputs is fixed in the Stage 3 prompt. Stage 1 and Stage 2 results stay unchanged (none falls on a month-end).
- **Extreme quoted spreads off trade days** (for example PHP forward 11,649 bp on 2010-02-11). Irrelevant for monthly trading; Stage 6 daily trades need a rule before running.
- **Stage 6 cost rule.** D2.1 is defined for monthly round trips only. How intra-month de-risking trades are costed under D2.1 at 0.5x and D2.2 at 1x must be fixed before Stage 6 runs.
- **Close-time assumption** corrected in `docs/data_dictionary.md` for the eight EM currencies recorded before the New York close. An earlier snapshot is not a look-ahead risk (it holds less information), but it matters for daily cross-currency statistics and daily signals.

**Gate status (outline Section 6, Stage 2):**
- *Net performance of both baselines reported:* **satisfied** (`net_performance.csv`, `net_returns_monthly.csv`, `cost_breakeven.csv`; notebook 04, Steps 7, 8, 10, 11).
- *Theo can explain how costs differ between G10 and EM and why:* **deferred to the end-of-project review** (D1.16). The material is in notebook 04, Steps 5, 5b and 9, and in `outputs/stage_2_summary.md`, Section 2.3.

**Variants added to log:** 0 (cost scenarios are reporting conditions, D2.6; running total 50).


## Stage 3: Regressions (return and risk predictability)

**Date:** design choices D3.1 to D3.12 agreed by Theo on 2026-12-20, before the Stage 3 prompt was written.
- Claude proposed the defaults.
- Theo extended the macro feature list (D3.4), extended the option aggregates to all four portfolios (D3.5), and excluded GDP (D3.4).

### Decisions and reasons

#### D3.1 Risk targets (LOCKED)

**Daily inputs.** D1.5 daily returns after D3.2.
- **Single currencies:** only observed (non-filled) days count, and $N$ is the number of observed days. If a month has fewer than 15 observed days, its target is missing.
- **Portfolios:** the held unscaled baseline, $r_{p,d}=\sum_i w_{i,t} r_{i,d}$.

**Currency targets.**
- $RV_{i,t+1}=\sqrt{(252/N)\sum r_{i,d}^2}$, not demeaned.
- Regression target: $\log RV$.
- Secondary target: downside semi-vol.

**Portfolio targets.**
- **Primary:** two-day subsampled RV, the average of the two block offsets. It equals $\sum r_d^2+\sum r_d r_{d-1}$ and is never negative.
- **Robustness:** plain RV.
- **Secondary:** downside semi-vol.

**Return targets.** Gross monthly returns. All targets are dated $t+1$.

**Reason.**
- The Stage 2 variance-ratio diagnostic supports daily RV as a timing target.
- Eight EM currencies are snapped before the New York close. The two-day estimator absorbs their lag-1 cross-covariances in portfolios, and it cannot go negative.
- Single currencies are not affected by asynchronous snapshots.
- Vol-targeted portfolios need no separate target, because their log RV differs only by $\log s_t$.

#### D3.2 Bad prints in daily spot (LOCKED)

**Rule.** Day $d$ is a bad print if both hold:
- $|r_d| > 8\hat\sigma$, where $\hat\sigma$ is the standard deviation over the 63 weekdays ending at $d-1$;
- $|r_d+r_{d+1}|\le 0.10|r_d|$.

**Treatment.** The price on day $d$ is treated as missing and forward-filled.

**Scope.**
- It is a data-validity rule (it uses day $d+1$), not a trading rule.
- It applies to daily inputs from Stage 3 on. Stage 1 and 2 results are unchanged.

**Checks.** The four known cases (PEN 2011-01-14, 2011-01-24, 2012-02-01; PHP 2010-10-04) must be caught, and no hit may fall on a month-end source date. Otherwise the run stops.

**Reason.** The four known cases are 20σ or more. The 26 plausible crisis reversals found in Stage 2 are about 3 to 4σ relative to crisis volatility. The threshold separates the two groups.

#### D3.3 HAR baseline for risk (LOCKED)

**Model.** $\log RV_{t+1}$ on $\log RV$ over the 5, 21 and 63 weekdays ending at $t$ (weekly, monthly, quarterly). The same three terms are used for currencies and portfolios.

**Portfolio lags.** Computed for a pseudo-portfolio: the current weights $w_t$ applied to past daily returns (as in D1.6), using the same estimator as the target.

**Reference.** The D1.6 63-day forecast is reported as a reference forecast.

**Reason.**
- HAR in logs is the standard risk benchmark.
- What needs predicting is the risk of the portfolio about to be held.

#### D3.4 Macro features (LOCKED)

**List.** 29 features, fixed before running, in two tiers.

- **Core (15), from the outline's list:**
  - levels: VIX, MOVE, JPM FX vol Global, G7 and EM (all three for every portfolio), BFCI, EMBI spread, US 2s10s, AFD (the universe's average forward discount, i.e. dollar carry);
  - 1M log returns: DXY, MSCI World, MSCI EM, BCOM;
  - drawdowns from the 252-day high: MSCI World, MSCI EM.
- **Extended (14), added by Theo:**
  - SPX, NDX and RTY: 1M returns and drawdowns;
  - WTI, Brent, copper and gold: 1M returns;
  - US CPI YoY and M2 YoY: levels with the D0.9 lag;
  - UST 2Y and 10Y: 1M changes.

**Excluded, with reasons:**
- **GDP** (Theo): a single revised vintage, not known in real time.
- **CPI NSA:** duplicates CPI YoY.
- **Fed funds and 3M bill levels:** near zero in 2009 to 2015, so the rolling z-score degenerates.
- **SOFR:** starts 2018-04.
- **Foreign yields:** country-specific, and already reflected in carry.
- **Carry benchmarks:** D0.10, never used as signals.

**Standardization.** Rolling 60-month z-score.
- The window ends at and includes $t$, with ddof = 1.
- No extra lag: every input is known at the close of $t$, and CPI and M2 are already lagged under D0.9.
- Minimum window 24 months (primary; the first outcome is about 2009-01). Robustness: 12 months, which brings the GFC into the sample.

**Reason (Theo).** The added series are not substitutes for the core ones: small caps, tech, oil for commodity currencies, copper for growth, gold as a safe haven. The data exist, so they are tested. The multiple-testing cost is handled in D3.9.

#### D3.5 Option signals (LOCKED)

**Currency level.**
- Signals: 1M ATM vol, 25D RR (aligned), 25D BF, and VRP = ATM minus the trailing 21-weekday realized vol (in vol points).
- Each signal is taken on the currency's FX `source_date`, with a fallback of up to 3 earlier weekdays (never after the source date).
- 3M tenor as robustness, with VRP 3M using a 63-day realized vol.
- Delta conventions differ across pairs; this is recorded as a limitation.

**Portfolio aggregates (all four baselines, Theo).**
- For each signal: the long-leg mean minus the short-leg mean, and the mean over all held positions.
- Means are taken over the held currencies that have options.
- If either leg's coverage is below 50%, the month is missing.
- Coverage is reported.
- The aggregates are z-scored like the macro features.

**Coverage** (measured in chat from `baseline_weights.csv`):
- EM: 78% (long) and 77% (short) on average; the short leg is below 50% in 14 months.
- Combined: 69% (long, minimum 50%) and 90% (short).

**Limitation.** In Combined, the uncovered part of the long leg is mostly high-carry EM currencies without options.

#### D3.6 Cross-sectional processing (LOCKED)

**Groups.**
- G10 (9);
- EM-options (10 to 12);
- Pooled options universe (19 to 21), with an EM dummy.

**Standardization.**
- Within month and within class: z-score clipped at ±3. Ranks as robustness.
- All regressors are standardized, controls included.
- The interaction term is the product of the z-scores.
- Targets are not standardized.

**Sample.** At least 8 currencies per month.

**Specifications.** Return regressions control for carry; risk regressions control for HAR. Each of the four signals enters alone, and once with a carry × signal interaction. Risk regressions also test carry alone.

**Robustness.** Panel regressions with month fixed effects, and with month and currency fixed effects. The currency-FE version separates timeable variation from persistent differences between currencies.

#### D3.7 Standard errors (LOCKED)

- **Newey-West** with the Bartlett kernel, lag $\lfloor 4(T/100)^{2/9}\rfloor$. Fama-MacBeth uses Newey-West on the coefficient series.
- **Robustness for the primary cross-sectional specs:**
  - two-way clustered standard errors (currency × month);
  - a wild cluster bootstrap with currency clusters, Webb six-point weights and 999 replications.

#### D3.8 Out-of-sample design (LOCKED)

- **Estimation.** Expanding window, at least 60 training months. Common out-of-sample window 2014-01 to 2021-06, reported as the discovery part and validation separately.
- **Benchmarks.** Each model is compared with its control model: carry spread for returns, HAR for risk. The control models are also compared with the historical mean.
- **Measures.** $R^2_{OOS}$ (MSE) for both. For risk, QLIKE as well, with a lognormal correction.
- **Test.** Clark-West, one-sided, with a Newey-West standard error.
- **In-sample regressions** use discovery only.

#### D3.9 Test log and multiple testing (LOCKED)

- **Test log.** Regressions are not strategies, so they go into a new `outputs/tables/test_log.csv` (IDs `S3-nnn`, with `origin`/`mechanism` tags), not into `variant_log.csv`.
- **Families:**

  | Family | Number of tests |
  |---|---|
  | H1 | 24 |
  | H2-IS | 148 |
  | H3TS-IS | 148 |
  | H3CS-IS | 27 |
  | H2-OOS (Clark-West) | 148 |
  | H3TS-OOS (Clark-West) | 148 |

- **Corrections.** Benjamini-Hochberg (primary, $q \le 0.05$, with 0.10 also reported) and Holm (robustness).
- **Primary conclusion.** BH over the full family. BH within the core tier only is supplementary.
- **Outside the families.** Robustness, secondary and reference tests are logged but not counted.

#### D3.10 Software (LOCKED)

- Newey-West, Fama-MacBeth, Clark-West, BH, Holm, QLIKE, clustering and the wild bootstrap are hand-written in `src/stats.py`, so that Theo can follow every line.
- `statsmodels` is pinned and used only to verify the hand-written code in sanity checks.

#### D3.11 Summary table (LOCKED)

`stage3_hypothesis_summary.csv` places H1, H2 and H3 side by side (gate item). Every hypothesis uses the same metrics: number of tests, BH and Holm survivors, median $|t|$, and the best test. The time-series hypotheses add Clark-West survivors and $R^2_{OOS}$.

#### D3.12 Stage 3 housekeeping (LOCKED)

- D2.10 text and table in notebook 04 (rerun with a regression check).
- Methods notes on the 0.5x convention.
- D1.14 text correction: one sentence in notebook 02 Step 3 (markdown only, no rerun).
- Artifact registry update.

### Stage 3 results and review (2026-12-20)

#### What was done

**Notebook 05: targets and features**
- bad-print rule
- currency and portfolio RV targets
- HAR terms
- option signals and portfolio aggregates
- 29 macro features

**Notebook 06: time-series tests, H2 and H3**
- 37 features × 4 portfolios
- in-sample with Newey-West standard errors
- out-of-sample with Clark-West tests

**Notebook 07: cross-sectional tests, H1 and H3-CS**
- Fama-MacBeth with panel robustness
- summary table

1,589 tests are logged. Full report: `outputs/stage_3_summary.md`.

#### Key results

**Returns (H1, H2): null.**
- No test survives BH in H1 (0 of 24) or H2 (0 of 148).
- The few leads reverse in validation, including the carry × option interactions.

**Currency-level risk (H3-CS): robust.**
- ATM vol and VRP predict next-month RV beyond HAR in every group.
- This holds under ranks, the 3M tenor, currency fixed effects and the wild bootstrap. 17 of 27 tests survive.
- This is a cross-sectional result. Month standardization and month fixed effects remove the common time component, so it does not on its own support time-series exposure scaling.

**Portfolio-level risk (H3-TS): weak.**
- In-sample, 23 of 148 tests survive on the two-day target and none on plain RV.
- Out-of-sample, none survives. The best out-of-sample R² over HAR is about 0.06.
- Survivors largely lose significance on downside semi-vol (3 of 23).

**Persistence of portfolio RV.**
- For EM, Combined and Options, the correlation with last quarter's RV is weak. It is about 0.55 in 2007–2013, falls to 0.16–0.25 in validation, and stays near 0.5 for G10.
- HAR beats the historical mean by only 4–7% out-of-sample for these portfolios.
- G10's HAR out-of-sample R² of 0.48 is largely due to a historical-mean benchmark biased upward by 2008.

#### D3.13 Bad prints (LOCKED; Theo)

Six hits were found:
- the four known cases;
- PEN 2010-10-19;
- THB 2007-04-13.

All six are treated as bad prints. None falls on a source date.

#### D3.14 Late out-of-sample starts (LOCKED)

Models that cannot start by 2013-12 use their own window to 2021-06 and are flagged `starts_late`. This applies to 212 of 296 models, mostly one or two months late.

#### D3.15 Singular rank cross-sections (LOCKED)

In the rank robustness, a cross-section where two regressors have identical rank orderings is skipped and counted. There are 98 such cross-sections.

#### D3.16 Pooled standardization (LOCKED)

Within-class z-scores in the Pooled group are not a pure rescaling of the controls. The coefficient invariance therefore holds exactly only in G10 and EM-options. This is a property of D3.6.

#### D3.17 Primary portfolio risk target: plain RV (LOCKED; Theo; supersedes the portfolio part of D3.1)

Portfolio targets and portfolio HAR terms use plain daily RV. The two-day subsampled estimator becomes robustness.

Reasons:
- The asynchrony the two-day estimator was meant to absorb is not visible: two-day/plain variance ratios are about 0.98–0.99.
- The two-day estimator is noisier, with lower persistence than plain RV.
- Plain RV is the FX carry literature standard. It also matches D1.6 and the currency targets.
- Theo approved D3.1 without knowing the estimator was non-standard. Claude's proposal had overstated its support.

Recorded caveats:
- The switch was made after Stage 3 results were seen.
- It weakens the risk evidence, from 23 in-sample survivors to 0.
- Both versions are reported.

#### D3.18 No feature tiers (LOCKED; Theo; amends D3.4 and D3.9)

All 29 macro features are treated alike. Core and extended labels and the core-only BH are removed. The conclusion already rested on the full-family BH, so results are unchanged.

#### D3.19 Additional risk targets (LOCKED; Theo)

**Absolute next-month return, $|r_{t+1}|$**
- Uses the same controls (plain HAR) and specifications as the H3 primary.
- Currency level: family `H3CS-ABS` (27 tests).
- Portfolio level: family `H3TS-ABS` (148 tests), in-sample only.

**Lower-10% tail indicator**
- Definition: $\mathbb 1\{r_{t+1} \le q^{10}\}$, where $q^{10}$ is the series' own 10th percentile.
- Primary threshold: fixed over discovery. Robustness: an expanding real-time threshold with at least 24 months.
- Currency level: linear probability model inside Fama-MacBeth, family `H3CS-TAIL` (27 tests).
- Portfolio level: descriptive only (tercile event rates), because there are only about 14 events per portfolio.

**Labelling**
- These targets were added after the Stage 3 results were seen.
- Each is its own family, kept separate from the original families.

#### D3.20 Contemporaneous exposure regressions (LOCKED; Theo)

**Model**
- Portfolio return over month $t$ on same-month moves in six variables: ΔVIX, ΔJPM Global FX vol, ΔEMBI, and the MSCI World, MSCI EM and DXY returns.
- Univariate regressions plus one regression with all six.
- Newey-West standard errors.

**Status**
- Descriptive only, family `none`.
- They show exposure, not predictability. All predictive tests remain $t \to t+1$.

#### D3.21 Carry-slope diagnostic (LOCKED; Theo)

Fama-MacBeth of next-month return on within-month rank and z-score carry, for G10, EM and Combined. For EM, also the raw slope without the top-carry currency.

These are reference rows. They explain why the raw-carry EM slope is about 0.

#### D3.22 Missing BF25 (LOCKED)

Three member-months have no BF25 after the 3-day fallback: HUF 2011-01, and CNH 2011-03 and 2011-04. They are treated as missing.

In those months, the Options BF25 aggregate uses 5 of 6 positions, which is above the 50% coverage rule.

#### Open issues and things to revisit later

**Stage 4 should pre-register two kinds of risk use separately:**
- cross-sectional risk allocation, supported by H3-CS;
- time-series exposure scaling, for which the Stage 3 evidence is weak.

**Point to state in Stage 4 reports:** for EM-heavy portfolios, vol targeting mainly normalizes the risk level and has little timing value.

**Test count:** no new strategy variants; the running total stays at 50.
### Stage 3b results and review (2026-12-20)

#### What was done

Stage 3b (commits `917a8cd` to `5250da9`) applied D3.17 to D3.22:
- plain RV as the primary portfolio risk target, with two-day RV as robustness;
- no feature tiers;
- absolute-return and lower-10% tail targets;
- contemporaneous exposure regressions;
- the rank and z-score carry-slope diagnostic;
- documentation fixes: hypotheses blocks in notebooks 06 and 07, the full model description and results table in 06, and a test log written per notebook.

Every regression check passed and every Stage 3 number reproduced exactly. No Stage 1 or Stage 2 output changed, and `variant_log.csv` still has 50 rows.

Full report: `outputs/stage_3b_summary.md`. `outputs/stage_3_summary.md` is kept as history.

#### D3.23 Stage 3b results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-20)

**Portfolio-level risk (H3-TS) on plain RV (D3.17).**
- In-sample: 0 of 148 survive. The smallest $q$ is 0.105.
- Out-of-sample: none survive.
- The 23 survivors from the two-day target keep their signs, and 20 still have $p<0.05$, but none reaches $q \le 0.10$.
- The two-day set is kept as a robustness row.
- **Conclusion:** no portfolio-level feature adds significantly to HAR.

**The HAR control itself (useful for Stage 4).**
- Out-of-sample, HAR beats the historical mean in all four portfolios. $R^2_{OOS}$: 0.453 (G10), 0.124 (EM), 0.066 (Combined), 0.062 (Options); Clark-West $p \le 0.0023$.
- HAR has lower MSE and lower QLIKE than the D1.6 63-day forecast in all four portfolios.

**Currency-level absolute return (H3CS-ABS).**
- 5 of 27 survive, all in Pooled: ATM, RR25, BF25, VRP, and carry in spec (c).
- ATM, BF25 and VRP survive currency fixed effects; RR25 does not.
- The currency-level risk finding of H3-CS therefore extends, more weakly, to the absolute return between two month-end prices.

**Currency-level tail indicator (H3CS-TAIL).**
- 0 of 27 survive. Only 1 has $p<0.05$, about what chance would give.
- **Caveat (Claude).** Single-currency returns are against USD, so lower-10% months are mostly USD-rally months. Examples: 19 of 21 currencies were in their tail in 2012-05, and 65 of 135 Pooled months have no event at all.
- The target therefore mostly measures the dollar factor, which largely cancels in a long-short carry portfolio. The cross-sectional null is confounded by this. A dollar-neutral robustness check is deferred to Stage 4 (D3.26).
- At the portfolio level, where the dollar factor largely cancels, the tail descriptives show no feature that separates tail months.

**Portfolio-level absolute return (H3TS-ABS).** 0 of 148 survive.

**Contemporaneous exposures (D3.20, descriptive).**
- Every carry portfolio loses in months when VIX, JPM FX vol or the EMBI spread rise, and gains in months when equities rise. G10 is the most exposed, with a $t$ of −8.1 on ΔVIX.
- $R^2$ with all six variables is 0.43 to 0.60.
- The signs hold in validation, except DXY.
- **Reading.** Carry is strongly and stably exposed to risk shocks that no tested feature predicts.

**Carry-slope diagnostic (D3.21).**
- Rank and z-score carry slopes are small and insignificant in G10, EM and Combined. The EM rank slope has $t$ = 0.73.
- Dropping each month's top-carry EM currency does not raise the EM slope.
- **Amendment to D3.21's wording.** D3.21 said these rows explain why the raw EM slope is about 0. They rule out the magnitude explanation instead of confirming it: carry did not measurably separate EM currencies by return over 2007–2018.

**The carry premium itself is not statistically established in discovery (Claude).**
- Gross Sharpe ratios, each with a standard error of about 0.30: 0.15 (G10), 0.45 (EM), 0.47 (Combined), 0.42 (Options).
- This is consistent with the carry slopes above.
- **For Stage 4:** Sharpe differences of 0.1 to 0.2 cannot be detected. Risk metrics (volatility, maximum drawdown, ES) are measured far more precisely, and this has to shape how improvements are claimed.

**The single H2-OOS survivor.**
- EM option ATM spread, $q$ = 0.017.
- It is not supported in sample and rests mostly on 2015–2018: $R^2_{OOS}$ is 0.173 there, against 0.013 in validation.
- It is not pre-registered as a Stage 4 strategy on this evidence alone.

#### D3.24 Tail-threshold membership (LOCKED; Claude Code's interpretation, confirmed by Theo 2026-12-20)

Each currency's tail threshold is computed over its discovery months in which it is a member of the Combined universe (G10 ∪ EM, D1.1) at the formation date.

#### D3.25 Carry-slope classes (LOCKED; Claude Code's interpretation, confirmed by Theo 2026-12-20)

Rank and z-score carry slopes use one class per universe. In Combined, G10 and EM currencies are ranked together, as in the Combined carry sort.

#### D3.26 Dollar-neutral tail robustness deferred to Stage 4 housekeeping (LOCKED; Claude proposed, Theo decided 2026-12-20)

**Scope.** A robustness check of `H3CS-TAIL` (family `none`), run as part of the Stage 4 housekeeping rather than as a separate revision. It is a robustness check of a secondary target and does not affect the Stage 4 design.

**Proposed definition** (to be confirmed with the Stage 4 design choices):
- Use $r_{i,t+1}$ minus the within-month mean of the same class (G10 or EM), computed over the class members that have a return.
- The tail is the currency's own lower 10% of this series over discovery, with the D3.24 membership rule.
- The nine H3-CS specifications are re-estimated on this tail.

#### Open issues and things to revisit later

**Stage 4: what Stage 3 supports, kept separate.**
- **Cross-sectional risk allocation** is supported by H3-CS and H3CS-ABS: ATM and VRP rank currencies by next-month risk, including within currency.
- **Time-series exposure scaling** has weak support from features. The one supported time-series change is the HAR forecast, which beats D1.6 out-of-sample.
- An ATM-based portfolio-vol forecast has an ex-ante mechanism (implied vol forecasts future vol). So it is pre-registered if tested, not labelled `ex-post`; the weak Stage 3 evidence only lowers expectations.

**Evaluation power.** See D3.23: the carry premium is not statistically established, and Sharpe differences of 0.1 to 0.2 cannot be detected.

**Hedging overlay (Claude, not in the outline).** Stable same-month exposures (D3.20) combined with unpredictable shocks suggest hedging as a separate route to risk control, alongside timing. To be discussed with the Stage 4 design choices.

**Test count.** No new strategy variants; the running total stays at 50.

## Stage 4: Signal to strategy

**Date:** design choices D4.1 to D4.14 proposed by Claude and agreed by Theo on 2026-12-20, before the Stage 4 prompt was written. Theo accepted every proposal unchanged, including the trigger grid (D4.5), the deferral of the hedging overlay (D4.6) and the claim rule (D4.10).

### Decisions and reasons

#### D4.1 Scope: one change per variant; candidates not run (LOCKED)

- **One change per variant.** Every Stage 4 variant changes exactly one thing relative to a Stage 1 baseline (the ranking, the within-leg weights, or the portfolio scale). No combinations are run in Stage 4. Reason: the gate asks how much each channel adds beyond the baselines, which requires clean attribution.
- **Not run, and not logged as variants** (reason: Stage 3 found no return predictability, D3.23; the outline makes return-based scaling conditional on predictability, and the same condition is applied to ranking):
  - ranking on a composite of carry and a Stage 3 return forecast;
  - exposure scaling by a return forecast;
  - the single H2-OOS survivor (EM option ATM spread), as already decided in D3.23.

#### D4.2 H4, ranking channel: pre-registered candidates (LOCKED)

All are unscaled, long top $k$ / short bottom $k$, equal weights, with the D1.2 $k$ of the universe. Only the ranking score changes.

| ID tag | Score at month-end $t$ | Universes | Mechanism |
|---|---|---|---|
| R1 (risk-adjusted carry, RV) | $c_{i,t} / \hat\sigma^{RV}_{i,t}$, with $\hat\sigma^{RV}$ the currency's own plain RV over the 63 weekdays ending at $t$ | G10, EM, Combined, Options | ex-ante: carry per unit of own risk |
| R2 (risk-adjusted carry, ATM) | $c_{i,t} / \hat\sigma^{ATM}_{i,t}$, with $\hat\sigma^{ATM}$ the 1M ATM implied vol on the FX source date | G10, Options | ex-ante: as R1, with the forecast Stage 3 supports (H3-CS) |
| R3 (skew-penalized) | $z(c)_{i,t} - z(RR25)_{i,t}$, equal weights, cross-sectional z-scores within the ranking universe (one class, as in D3.25) | G10, Options | ex-ante: risk reversals price crash risk (Brunnermeier, Nagel and Pedersen 2008) |

- **Standard or not.** Pure carry ranking is the academic standard. Carry-to-risk ranking (R1, R2) is common in practice; its exact form here is Claude's choice. The equal-weight composite in R3 is Claude's choice.
- **R3 is kept as a pre-registered test of the null.** Stage 3 found no return information in RR (H1), but the outline listed this candidate in advance, and outline principle 5 requires symmetric treatment.

#### D4.3 H5, portfolio scaling: pre-registered candidates (LOCKED)

All scale the D1.2 unscaled baseline weights, $w^{s}_{t} = s_t w_t$, with $s_t = \min(\sigma^*/\hat\sigma_t, 2)$ as in D1.6. Only the forecast $\hat\sigma_t$ changes.

| ID tag | Forecast $\hat\sigma_t$ | Universes | Mechanism |
|---|---|---|---|
| S1 (fitted HAR) | HAR in logs (D3.3, plain RV, D3.17) on the current-weight pseudo-portfolio, re-estimated on an expanding window with at least 60 training months (as in D3.8) | G10, EM, Combined, Options | ex-ante: volatility persistence; supported by D3.23 (HAR beats D1.6 out of sample in all four portfolios) |
| S2 (fixed HAR-style) | $\exp\big(\tfrac13(\log RV^w_t + \log RV^m_t + \log RV^q_t)\big)$, no estimation | G10, EM, Combined, Options | ex-ante: as S1, without estimation, so that the sample includes the GFC (D4.7) |
| S3 (ATM portfolio vol) | $\sqrt{w_t^\top D_t R_t D_t w_t}$, with $D_t$ the diagonal matrix of 1M ATM implied vols and $R_t$ the 63-weekday sample correlation matrix of daily currency returns | G10, Options | ex-ante: implied vol forecasts future vol (Jorion 1995); weak Stage 3 support at the portfolio level only lowers expectations (D3.23) |

- **Standard or not.** HAR is the standard risk benchmark (Corsi 2009), and vol targeting is standard (Moreira and Muir 2017; Barroso and Santa-Clara 2015). Combining implied vols with historical correlations is a common approximation, because implied correlations are not available. The equal-weight HAR-style combination (S2) is Claude's choice.

#### D4.4 H5, within-leg weighting: pre-registered candidates (LOCKED)

The baseline selects the currencies (unchanged carry ranking). Within each leg, weights are proportional to $1/\hat\sigma_{i,t}$ and normalized so that each leg's absolute weights sum to 1 (gross exposure 2, as in the baseline). Unscaled.

| ID tag | $\hat\sigma_{i,t}$ | Universes |
|---|---|---|
| W1 (inverse RV) | own plain RV over 63 weekdays (as R1) | G10, EM, Combined, Options |
| W2 (inverse ATM) | 1M ATM implied vol (as R2) | G10, Options |

- **Mechanism:** ex-ante. W2 is the strategy form of the H3-CS result (ATM predicts which currencies will be riskier, beyond HAR, D3.23). W1 is its control: whether ATM adds anything over realized vol.
- **Standard or not.** Inverse-vol weighting ("naive risk parity") is common practice. The $1/\sigma^2$ alternative is not used.

#### D4.5 H5, macro-trigger overlays: pre-registered set plus a logged grid (LOCKED)

- **Rule (pre-registered).** On the unscaled baseline: $s_t = 0.5$ if the feature's rolling z-score (z24, D3.4) is beyond 1 in the stress direction at $t$, otherwise $s_t = 1$.
- **Features and stress direction:** VIX (high), JPM Global FX vol (high), EMBI spread (high), BFCI `us_fci` (low), MSCI World drawdown (low). Five features × four universes = 20 variants.
- **Why these five.** One representative of each idea group that appeared in Stage 3 (implied volatility, financial conditions, market falls, EM credit stress), with VIX as the outline's canonical indicator. The mechanism is ex-ante (carry unwinds when risk appetite falls). **Transparency note:** the grouping into ideas was informed by the Stage 3 two-day survivors; this is stated in each `mechanism_note`.
- **Grid (exploration, discovery only).** For each of the 20 feature-universe pairs, thresholds {0.5, 1.0, 1.5, 2.0} × reduced scale {0, 0.5}. The cell (1.0, 0.5) is the pre-registered variant, so the grid adds 7 × 20 = 140 variants, logged with `origin = grid`. The whole grid is reported (outline 5.5), not the best cell.
- **Standard or not.** No literature standard; the rule, threshold and scale are Claude's choice. The grid exists because the single threshold is arbitrary.

#### D4.6 Hedging overlay: deferred (LOCKED)

Not part of Stage 4. Recorded as an optional extension after Stage 6. Reasons: it needs excess returns and costs of non-FX instruments (for example equity index futures), which the cost model D2.1 to D2.10 does not cover, and a rolling hedge-ratio estimate, which is a separate research question.

#### D4.7 Real-time estimation and comparison samples (LOCKED)

- **S1** uses an expanding window with at least 60 training months, as in D3.8. The portfolio HAR terms are complete from formation 2007-04-30, so the first forecast is expected at formation 2012-04-30 (first return May 2012), possibly a month later in EM and Combined, where one CNH month is missing (D3.14).
- **S2** needs no estimation and starts with D1.6 (formation 2007-04-30, first return 2007-05).
- **Comparison months.** Every variant is compared with each baseline on exactly the same realization months (the intersection of the two series). Two tables are reported:
  - each variant against the baselines on its own available months;
  - all pre-registered variants on a common sample that starts at the latest first realization month among them (expected 2012-05).
- **Macro triggers** use z24 (D3.4 primary). No z12 version is run.
- **Rejected:** a shorter minimum window for S1 (it would still exclude the GFC and adds a choice).

#### D4.8 Coverage of ATM-based variants (LOCKED)

- R2, R3, S3 and W2 run on **G10 and Options only**, where every member has options. No hybrid (ATM where available, realized vol otherwise) is built for EM or Combined.
- **Reason.** ATM contains the variance risk premium, so it sits above realized vol on average. Mixing implied and realized vols in one cross-section or one portfolio would systematically underweight the currencies with options, for a reason that has nothing to do with risk. The Options universe contains 12 EM currencies, so EM option information is still tested.
- **Robustness.** These four variants are also run on Options with $k$ = 5 and 7 (handoff; D1.3 zig-zag), compared with the unscaled Options baseline of the same $k$. These rows are outside the test families.

#### D4.9 Metrics, matched-volatility reporting and tests (LOCKED)

- **Metrics for every variant and baseline:** annualized return, volatility, Sharpe ratio with its standard error, maximum drawdown, ES95, skewness, worst month, two-way turnover, mean gross exposure and mean scale. Cost scenarios per D2.10: D2.1 at 0.5x (primary), D2.2 at 1x, D2.1 at 1x (upper bound). Discovery and validation are reported separately.
- **Matched-volatility reporting.** For each comparison pair and period, the strategy's return series is multiplied by the constant that makes its realized volatility equal to the baseline's over the same months; maximum drawdown and ES are then compared. Both cost models are linear in the weights, so this is exactly equivalent to scaling the positions. It is a reporting device, not a trading rule; native (unmatched) numbers are reported as well. Standard practice in the volatility-managed literature (Moreira and Muir 2017 choose the scaling constant ex post to match unconditional volatility). Caveat recorded: Cederburg, O'Doherty, Wang and Yan (2020) find that most of the advantage of volatility-managed portfolios disappears in real-time implementation.
- **Sharpe difference test:** Ledoit and Wolf (2008), studentized circular block bootstrap (the test named in outline 5.4; standard).
- **Tail-risk test:** paired circular block bootstrap of the difference in ES95 at matched volatility, with a p-value and a 90% interval. The difference in maximum drawdown at matched volatility is reported with its interval, as information.
- **Where tests run.** Tests use discovery months. Validation (36 months) is reported with point estimates and signs only.

#### D4.10 Claim rule (LOCKED)

- **H4, Sharpe improvement:** the variant's net Sharpe ratio exceeds the unscaled baseline's with BH $q \le 0.05$ in its family ($q \le 0.10$ also reported).
- **H5, two separate claims, each against both baselines (unscaled and vol-targeted):**
  - **Sharpe improvement:** as for H4, in the H5-SR-U and H5-SR-V families.
  - **Tail-risk improvement at equal volatility:** ES95 at matched volatility is better (less negative) with BH $q \le 0.05$ in the H5-ES-U and H5-ES-V families, and the Sharpe point estimate is not lower than either baseline's.
- **Cost rule (D2.10).** Every condition must hold under both D2.1 at 0.5x and D2.2 at 1x. Otherwise the result is reported as cost-dependent.
- **Verdict labels:**
  - **supported:** the condition holds on discovery and the validation point estimates have the same sign (under both cost models, against every required baseline);
  - **discovery only:** the condition holds on discovery, but validation disagrees;
  - **not supported:** otherwise.
- **Expectation recorded in advance.** With Sharpe standard errors of about 0.30 (D3.23), no variant may pass. Null results are reported as findings (outline principle 5).

#### D4.11 Variant logging, test families and the deflated Sharpe ratio (LOCKED)

- **Variant log.** Every variant goes into `variant_log.csv` with ID `S4-nnn`, `origin` (`pre-registered` or `grid`) and `mechanism`. Logged net metrics use D2.1 at 0.5x (D2.10).
- **Test results** go into a new table `outputs/tables/strategy_tests.csv`. `test_log.csv` stays reserved for regressions (D3.9).
- **Families.** BH is computed within each family and separately for each of the two decision cost scenarios (D2.1 at 0.5x, D2.2 at 1x).

| Family | Content | Tests per scenario |
|---|---|---|
| H4-SR | H4 variants against the unscaled baseline, Sharpe difference | 8 |
| H5-SR-U | H5 variants against the unscaled baseline, Sharpe difference | 36 |
| H5-SR-V | H5 variants against the vol-targeted baseline, Sharpe difference | 36 |
| H5-ES-U | H5 variants against the unscaled baseline, ES95 difference at matched vol | 36 |
| H5-ES-V | H5 variants against the vol-targeted baseline, ES95 difference at matched vol | 36 |
| H5-GRID-SR, H5-GRID-ES | the 160 grid cells (including the 20 pre-registered cells) against the unscaled baseline, discovery | 160 each |

- The $k$ = 5 and 7 robustness rows are outside the families.
- **Deflated Sharpe ratio** (Bailey and López de Prado 2014): computed for every Stage 4 variant as information, with the number of trials equal to the running total of `variant_log.csv`. Its formal use is at the Stage 7 freeze.
- **Expected count:** 44 pre-registered + 8 robustness + 140 grid = 192 new variants; running total 242.

#### D4.12 Scaling mechanics (LOCKED)

- $\sigma^*$: the D1.6 value of each universe for every scaled variant (no new full-sample statistic). Cap 2. Monthly rebalancing at the D1.4 month-end.
- Triggers: $s_t \in \{0.5, 1\}$; the grid also uses 0.
- Within-leg weights (W1, W2): each leg's absolute weights sum to 1.
- Costs: the scaled or reweighted weights enter both cost functions directly.
- New forecasts use daily returns after the D3.2 bad-print rule. The D1.6 baseline itself is unchanged.

#### D4.13 D3.26 dollar-neutral tail: definition confirmed (LOCKED)

As proposed in D3.26: the currency return minus the within-month mean of its class (G10 or EM) over the class members that have a return; the tail is the currency's own lower 10% of that series over discovery, with the D3.24 membership rule; the nine H3-CS specifications are re-estimated in each of the three groups (27 tests, family `none`). Run in notebook 07 as Stage 4 housekeeping, with a regression check that every other Stage 3 and 3b row is unchanged.

#### D4.14 Role and layout of Stage 4 (LOCKED)

- Stage 4 reports; it does not freeze the Stage 7 primary set. The stage summary lists possible candidates. The freeze happens before Stage 7 (outline 5.5).
- The D1.8 robustness checks (MYR, PEN, CHF floor) are not rerun for Stage 4 variants.
- One notebook, `08_signal_to_strategy.ipynb`, with an H4 part and an H5 part. Shared code (strategy wrapper, cost helper, matched-volatility scaling, Ledoit-Wolf test, block bootstrap, deflated Sharpe ratio) goes in `src/`.

### Open issues / revisit later

- **Hedging overlay** (D4.6): optional extension after Stage 6.
- **Stage 6 and Stage 7 reminders** are unchanged (see the Stage 2 and Stage 3 open issues and `docs/handoff_notes.md`).

**Variants added to log:** 192 (52 pre-registered, including 8 $k$ = 5/7 robustness rows; 140 grid); running total 242 (D4.15).

### Stage 4 results and review (2026-12-22)

#### What was done

Stage 4 (commits `c708863` to `d46d37f`) ran under D4.1 to D4.14:
- **H1 housekeeping:** the D3.26 dollar-neutral tail check in notebook 07, Step 3c (27 rows, family `none`);
- **`src/` additions** (append only), including the shared cost helper `strategy_net_returns`;
- **notebook `08_signal_to_strategy.ipynb`:** 192 variants, 2,880 rows in `strategy_tests.csv`, 80 verdicts;
- the docs and `outputs/stage_4_summary.md`.

Every regression and sanity check passed. No pre-existing row of any Stage 1 to 3 table changed; `variant_log.csv` gained 192 rows.

**Claude's review (2026-12-22).**
- Read the new `src/` code, notebook 08 in full and the notebook 07 changes.
- Checked the Ledoit-Wolf gradient by hand, the S1 training window (pairs realized by $t$; a missing target at $t+1$ never removes a month) and the dating of the trigger z-scores.
- Recomputed from `strategy_returns_monthly.csv`, outside the notebook:
  - the baseline net returns, which equal `net_returns_monthly.csv` exactly;
  - the discovery and validation $\Delta$Sharpe of R1 Combined, W1 Combined, R3 Options and S2 Combined, which match the summary (differences in the third decimal come from ddof).
- No bug and no look-ahead found.

#### D4.15 Stage 4 results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

**Counts.**
- Variants added to the log: 192 (52 pre-registered, including 8 $k$ = 5/7 robustness rows; 140 grid). Running total 242.
- Strategy tests: 2,880 rows in `strategy_tests.csv`. Regression tests: +27 (D3.26), total 2,196 in `test_log.csv`.

**Verdicts (D4.10).** All 80 claims are **not supported**: 8 H4 Sharpe claims, 36 H5 Sharpe claims and 36 H5 tail-at-equal-volatility claims. None is "discovery only" or "cost-dependent", because no discovery condition holds under either cost model. No test survives BH at $q \le 0.10$ in any family, and there is no Holm survivor.
- **H4 not supported.** Minimum $q$ 0.858 (D2.1 0.5x) and 0.819 (D2.2 1x).
- **H5 not supported**, for both claims and against both baselines. The 3 ES tests with $p < 0.05$ (W2 Options, VIX trigger G10, EMBI trigger EM) all point the wrong way.

**How much each channel adds** (discovery net $\Delta$Sharpe against the unscaled baseline, median [range]):

| Channel | D2.1 0.5x | D2.2 1x | vs vol-targeted, D2.1 0.5x |
|---|---|---|---|
| Ranking (H4) | −0.038 [−0.26, +0.11] | −0.056 | n/a |
| Scaling | −0.008 [−0.14, +0.05] | −0.027 | +0.016 |
| Weighting | +0.001 [−0.05, +0.11] | −0.028 | +0.023 |
| Triggers | −0.030 [−0.11, +0.02] | −0.047 | +0.011 |

Each channel adds roughly zero. For scale: the median Ledoit-Wolf standard error of a Sharpe difference is 0.079 (range 0.023 to 0.41).

**Individual variants worth recording.**
- **R1 Combined (S4-003)** is the only variant positive against the unscaled baseline in both periods under both cost models: discovery +0.109 / +0.078, validation +0.187 / +0.204, with $q$ 0.86 / 0.93.
- **R3 Options (S4-008)** is clearly worse: −0.26 in discovery, −0.49 in validation. Its annual turnover is 13.6, against 3.9 for the baseline.

**Trigger grid.**
- 160 cells (140 new); 24 never fire.
- Median $\Delta$SR −0.041. 10% of cells have $\Delta$SR > 0, and 0.6% improve both Sharpe and matched ES95.
- No stable good region.
- False-trigger shares in discovery (a triggered month followed by a positive baseline return): VIX 67–78%, JPM FX vol 67–83%, EMBI 44–61%, BFCI 75–100%, MSCI drawdown 50–67%.

**Forecasts versus strategies.**
- ATM-based forecasts track realized risk best. Portfolio log-correlation with next-month RV, discovery common months: S3 0.58 (G10) and 0.62 (Options), against D1.6 0.51 and 0.49. Currency Spearman: $\sigma^{ATM}$ 0.69 and 0.83, against $\sigma^{RV}$ 0.63 and 0.81.
- The forecast gains did not become net performance.

**Stress episodes** (D1.10, net D2.1 0.5x, native).
- **GFC:** 5 of the 6 scaling variants that cover it (S2 ×4, S3 ×2) lost less than the unscaled baseline, median +3.6 pp.
- **COVID:** median trigger improvement +3.2 pp.
- Over whole periods these gains are offset by carry lost in normal and recovery months.

**D3.26 (H1).** The H3CS-TAIL null is unchanged on dollar-neutral returns: 1 of 27 tests with $p < 0.05$; median $|t|$ 0.44, against 0.94 for the raw indicator.
- Pooled months without an event: 15 of 135, against 65 before.
- The class means correlate −0.945 (G10) and −0.802 (EM) with the DXY return.
- The Stage 3 null was therefore not an artefact of common dollar moves.

**Why each channel failed (Claude).** The causes differ, so they are recorded separately.
- **R3: cost.** The skew-penalized ranking changes often, so D2.2 hurts it most.
- **Triggers: timing.** A z-score level dated $t$ is high after a shock, when carry tends to rebound. This is consistent with D3.20: large same-month exposures to shocks that are not predictable.
- **Scaling: forecast gains too small.** The forecasts improve, but by too little to offset the carry given up in recoveries. This is consistent with Cederburg, O'Doherty, Wang and Yan (2020).

**Volatility tilts lower volatility but worsen tails (Claude).** The most informative result of Stage 4.

| Discovery, D2.1 0.5x | Ann. vol | Sharpe | Skewness | ES95 at matched vol |
|---|---|---|---|---|
| Combined unscaled baseline | 6.55% | 0.18 | −0.39 | −4.32% |
| R1 Combined (S4-003) | 5.54% | 0.27 | −0.75 | −4.40% |
| Options unscaled baseline | 7.35% | 0.16 | −0.32 | −4.69% |
| W2 Options (S4-024) | 6.91% | 0.12 | −0.82 | −5.13% ($p$ = 0.03, $q$ = 0.28) |

- W1 Options behaves the same way (skewness −0.82).
- **Mechanism.** Tilting towards low-vol currencies concentrates the portfolio in managed currencies whose low volatility hides jump risk. For example, on 2015-12-31 W2 gives INR 30% and CNH 24% of the Options long leg, BRL 7%.
- **Link to Stage 3.** ATM predicts which currencies will be more volatile next month (H3-CS), but nothing predicts which will crash (H3CS-TAIL, unchanged after D3.26).
- **Conclusion.** Volatility forecasting works, but volatility is not a measure of carry's crash risk.

#### D4.16 Stage 4 interpretations (LOCKED; Claude Code's interpretations, accepted by Claude, confirmed by Theo 2026-12-22)

1. **Identical bootstrap paths.** A path in which a trigger variant equals its baseline gives se* = 0 (Sharpe) or $\Delta ES^*$ = 0. It is counted as an exceedance, which can only raise $p$ (conservative). The count is stored per test (`n_identical_paths`). For the pre-registered triggers it is at most 4.9% of paths.
2. **Common sample.** It starts at 2012-06-29 (73 discovery months), set by S1 EM and Combined, one month later than expected (one CNH month is missing, D3.14).
3. **[P4.22], "append".** It means append, replacing notebook 08's own `S4-` rows on a rerun (commit `0cd6dcf`), so the notebook can be rerun alone.
4. **Grid stability table.** The best cell is chosen among the cells that trigger. The 24 never-triggered cells equal the baseline and are reported separately.
5. **Stress-episode table.** The matched-vol rows use the discovery $\lambda$, also for the validation episode (COVID).
6. **DSR.** Computed on each variant's own months, with $V$ the cross-sectional variance of the 192 Stage 4 discovery Sharpe ratios and $N$ = 242. $SR_0$ is 0.136 monthly, so every DSR is below 0.5. The highest DSRs belong to rarely firing G10 grid cells that start in 2009, which is an effect of the start date, not of the rule.

#### D4.17 Stage 4 review decisions and Stage 7 reminders (LOCKED; Claude proposed, Theo confirmed 2026-12-22)

- **No revision.** Stage 4 is accepted as run; the project proceeds to Stage 5.
- **The Stage 7 primary set is not fixed now** (D4.14). It is frozen before Stage 7, after Stages 5 and 6.
- **When it is frozen:**
  - **R1 Combined** is at most a weak-prior candidate. Being positive in both periods is a weak filter: if none of the 8 H4 variants had a true effect and each had about a 1-in-4 chance of being positive in both periods, the chance that at least one would be is about 90% ($1 - 0.75^8$; rough, since the variants are correlated). Its Sharpe gain also comes with more negative skewness (D4.15). If it is carried forward, skewness and matched-vol ES are reported next to its Sharpe ratio.
  - **W1 Combined** is cost-dependent (positive under D2.1 0.5x only), so a secondary candidate at most.
  - **S3** is a candidate only if Stage 7 is meant to test the risk channel directly.
  - **Triggers and R3** are not recommended.
- **DSR at the freeze** uses a common start date, or the reference baseline over the same months, not each variant's own months.
- **No crash-month scaling variants in Stage 5.** The idea came from looking at the Stage 4 results (ex post). The observation behind it is carried to the Stage 6 design as a motivation for H7, where intra-month triggers would be pre-registered: monthly scaling and month-end triggers react only after a crash has started.
- **Hedging overlay:** stays deferred (D4.6).

#### Open issues and things to revisit later

- **Stage 5 design choices:** listed in `docs/handoff_notes.md`; to be settled before the Stage 5 prompt.
- **Stage 5 housekeeping:** the comparison helpers of notebook 08 (`compare`, `es95_rows`, `mdd_rows`, the matched-vol factor per bootstrap path) live in the notebook. Stage 5 needs the same tests, so they move to `src/` (append only), with a regression check that reproduces the Stage 4 rows of `strategy_tests.csv`.
- **Stage 6:** the motivation from D4.17, plus the open Stage 2 items (costing intra-month trades, extreme off-month-end spreads).
- **Stage 7:** the D4.17 reminders, plus the earlier ones (`docs/handoff_notes.md`).
- **Test count:** 242 strategy variants; 2,880 strategy-test rows; 2,196 regression tests.

---

## Stage 5: Extensions (momentum, LASSO)

**Date:** design choices D5.1 to D5.11 agreed by Theo on 2026-12-22, before the Stage 5 prompt was written.
- Claude first listed the open choices from `docs/handoff_notes.md`, each with a default and a reason.
- Theo asked for a filtered set ("only what is necessary") built around a clear logic chain. Claude proposed the set below; Theo accepted it, including three explicit deviations: no risk-parity blend (D5.4), scikit-learn as the LASSO solver (D5.8), and a conditional strategy step for the forecasts (D5.10).

### Decisions and reasons

#### D5.1 Scope: two closing questions (LOCKED)

Stage 5 answers only the two questions that Stages 1 to 4 leave open.
- **Question A (momentum, H6): if crashes cannot be predicted, can they be diversified?**
  - Stage 4 found that volatility is predictable but crash risk is not, and that monthly rules react only after a crash has started (D4.15, D4.17).
  - Currency momentum is the literature's standard complement to carry. Menkhoff, Sarno, Schmeling and Schrimpf (2012, JFE; MSSS) find momentum and carry returns roughly uncorrelated, slightly positive skewness for momentum against negative skewness for carry, and similar return levels and volatilities for the two long-short portfolios.
- **Question B (LASSO): is the forecasting null an artefact of testing features one at a time?**
  - Stage 3 added each feature alone to the control model (D3.9); none survived BH for portfolio risk or returns (D3.23).
  - LASSO and Elastic Net use all features at once, with regularization against overfitting. If they cannot beat HAR out of sample, the null is robust to how the features are combined.
- **How each outcome is read (recorded in advance):**
  - A supported: carry's crash risk is better handled by combination than by timing. A not supported: costs or losses in rebound months offset the diversification.
  - B not supported: the null is robust. B supported: one-at-a-time tests missed information that only appears in combination.
- **Cut for focus (Theo):** the momentum formation-window grid, spot-only momentum variants, the risk-parity and composite-ranking blends, the all-penalized and 1-SE LASSO versions, and the DSR in Stage 5. The reasons are given in the decisions below.

#### D5.2 Momentum signal (LOCKED)

- **Score** at formation month-end $t$: the average monthly excess return $r_{i,s} = \log S_{i,s} - \log F_{i,s-1}$ over the $f$ return months ending at $t$ (realization dates $t-f+1, \dots, t$; D1.12). The return dated $t$ is known at the close of $t$.
- **Pre-registered windows:** $f = 1$ (MOM1) and $f = 12$ (MOM12), with no skip month.
- **Missing months:** at least $\lceil 2f/3 \rceil$ of the $f$ months must have a return (MOM1: 1; MOM12: 8). An average rather than a sum keeps a missing month from pulling the score towards zero. D1.7 early-exit returns count as observed.
- **Valid months only:** a return enters a score only if the currency was a member of the Combined universe at that return's formation date (`currency_metadata.csv`). THB's months before 2009-07-31 (class A, D0.11) never enter a score.
- **Start:** the first score is at the first month-end at which the whole $f$-month window lies inside the return history: MOM1 at 2007-02-28 (first holding return 2007-03), MOM12 at 2008-01-31 (first holding return 2008-02). Momentum therefore covers the GFC.
- **Standard or not.** Excess-return momentum with 1- and 12-month formation periods and no skip month is the FX standard: MSSS sort on lagged excess returns, and their MOM(1,1) has the highest gross Sharpe ratio (0.95) and the highest turnover. Skipping the latest month is an equity convention that Asness, Moskowitz and Pedersen (2013) apply across asset classes. The $\lceil 2f/3 \rceil$ rule and the membership rule are Claude's choices.
- **Rejected:** a formation-window grid (3, 6, 9 and 12-1 months), because it adds tests without answering Question A; spot-only variants, because whether momentum is carry in disguise is answered descriptively (D5.5).

#### D5.3 Momentum portfolio (LOCKED)

- Long the top $k$ / short the bottom $k$ by score, equal weights $\pm 1/k$, with the D1.2 $k$ (G10 3, EM 5, Combined 8). Monthly rebalancing at the D1.4 month-end, one-month holding. Ties are broken alphabetically (P1.4). Combined ranks G10 and EM together (one class, as D3.25).
- **Eligibility at $t$:** member of the universe at $t$, valid carry at $t$ (a tradable 1M forward, D1.7), and a valid score.
- **Universes:** G10, EM, Combined. Momentum uses no option signal, so the same-universe rule of outline 5.2 does not require an Options run.
- D1.7 applies; the D1.8 robustness checks are not rerun (as D4.14).
- **Standard or not.** Top/bottom-$k$ sorts with $k$ about one third of the universe are close to the tercile end of the literature's quantile sorts (MSSS use six portfolios). Using the carry $k$ keeps the two strategies comparable in breadth and cost.

#### D5.4 Carry-momentum blend: static 50/50 only (LOCKED; drops the outline's risk-parity example)

- **B1:** $w^{B1}_{i,t} = \tfrac12 w^{\text{carry}}_{i,t} + \tfrac12 w^{\text{mom}}_{i,t}$, with the unscaled carry baseline and the momentum portfolio of the same universe. Weights are added per currency, so offsetting positions are netted before costs (the trade a real portfolio would make).
- Run with MOM1 and with MOM12, in G10, EM and Combined: 6 variants.
- **Reason.** A static split has no estimated parameter, which makes it the cleanest test of diversification. Asness, Moskowitz and Pedersen (2013) combine factors 50/50.
- **Rejected:**
  - **Risk parity** (the outline's "e.g."). The two sleeves are built the same way (same $k$, equal-weight long-short), MSSS report similar volatilities for momentum and carry portfolios, so inverse-volatility weights would stay close to 50/50; and Stage 4 found that volatility estimates add nothing (D4.15).
  - **Ranking on $z(\text{carry}) + z(\text{momentum})$.** It is a ranking change of the H4 type, and the composite ranking R3 raised turnover (D4.15).
- **Gross exposure.** Netting makes B1's gross exposure at most 2 and often less. Sharpe ratios do not depend on scale; tail comparisons use matched volatility (D4.9).

#### D5.5 Descriptive analyses for Question A (LOCKED)

- **Is momentum carry in disguise?**
  - correlation of monthly net returns of MOM1 and MOM12 with the carry baseline;
  - mean monthly Spearman correlation between the momentum score and carry;
  - position overlap: share of momentum long slots that are also carry long slots, the same for short slots, and the share held in opposite directions.
- **Carry crash and rebound months.**
  - Crash months are the D3.19 lower-10% months of the gross unscaled carry baseline (fixed discovery threshold, `tail_discovery`).
  - Rebound months are the months above the 90th percentile of the same series over discovery.
  - For each set: mean net return of carry, MOM1, MOM12 and B1, hit rate, and the correlation of momentum with carry inside the set against outside it.
  - Rebound months are included because momentum tends to crash in rebounds after crises (Daniel and Moskowitz 2016, equity evidence).
- **D1.10 episodes:** carry, momentum and B1, native and at matched volatility (discovery $\lambda$, as D4.16).
- These month sets are defined on the full discovery sample. They are descriptions, not trading rules, and are not tested (about 14 events per portfolio). The formal tail test is D5.6 (b).

#### D5.6 H6 claim rule and test families (LOCKED)

- **Two claims for each B1 variant, against the unscaled carry baseline of the same universe, on identical months:**
  - **(a) Sharpe:** the net Sharpe ratio is higher, with BH $q \le 0.05$ in family **H6-SR** ($q \le 0.10$ also reported);
  - **(b) Tail:** ES95 at matched volatility is better (less negative), with BH $q \le 0.05$ in family **H6-ES**, and the Sharpe point estimate is not lower than the baseline's.
- Tests, cost rule, validation sign and verdict labels follow D4.9 and D4.10: Ledoit-Wolf Sharpe test and paired block bootstrap on discovery; every condition under both D2.1 at 0.5x and D2.2 at 1x; "supported", "discovery only", "not supported", and "cost-dependent" where the two cost models disagree.
- **H6 holds in full** only if (a) and (b) hold for the same variant, because H6 states both.
- **Baseline.** Only the unscaled carry baseline. B1 is a combination, like the H4 selection channel; D4.10 requires both baselines only for H5 scaling. Comparisons with the vol-targeted baseline are reported as matched-volatility metrics, without tests.
- **Momentum alone** (MOM1, MOM12) is reported, not claimed: net Sharpe ratio with its standard error, turnover, correlation with carry.
- **Family sizes per decision scenario:** H6-SR 6, H6-ES 6.
- **Expectations recorded in advance.**
  - The median Stage 4 standard error of a Sharpe difference was 0.08, so power is limited.
  - Momentum turnover is high, and MSSS find that momentum portfolios lean towards high-cost currencies, so D2.2 is decisive.
  - MSSS's later work reports that FX momentum was not profitable for major currencies in the decade before 2012: a prior against G10 momentum.

#### D5.7 LASSO targets and features (LOCKED)

- **Targets:** the next-month log plain RV (D3.17) and the next-month gross return of the four unscaled baselines (G10, EM, Combined, Options), exactly as in notebook 06, with one procedure for both (outline principle 5).
- **Features at $t$ (41):** the three portfolio HAR terms ($\log RV^w, \log RV^m, \log RV^q$), the carry spread, the 29 macro z24 features (with the AFD of the portfolio's own universe) and the portfolio's 8 option aggregates (z24): the 37 Stage 3 features plus the 4 controls.
- **Controls unpenalized.** The HAR terms for the risk target and the carry spread for the return target are not penalized; every other feature is (including the other target's control).
  - LASSO is then "the control model plus selected features", which matches the Stage 3 question and nests the control model, as the Clark-West test requires.
  - Claude's choice. The literature does both: some studies penalize every feature, others leave a benchmark model unpenalized.
- **Standardization** inside each training window: training mean and standard deviation, also applied to the forecast row.
- **Missing z-scores** are set to 0, the "no information" value of a z-score, and counted. This covers the drawdown features before 2009-09-30, the return features at 2008-12-31, the EM option aggregates in the 14 months below 50% leg coverage (including 2021-03), and any other gap. A missing control at $t$ means no forecast at $t$.
  - Claude's choice. Dropping incomplete rows would delay the first forecast to about 2014-10 and leave 2021-03 without a forecast.

#### D5.8 LASSO real-time design (LOCKED; scikit-learn deviates from D3.10)

- **Training rows** start at formation 2008-12-31 (the start of most z24 features). Expanding window; only pairs realized by $t$; at least 60 training pairs (D3.8). The first forecast is at formation 2013-12-31, so the out-of-sample window is 2014-01 to 2021-06, identical to the Stage 3 common window (54 discovery and 36 validation months).
- **Penalty:** time-series cross-validation inside each training window.
  - Forward chaining with 5 folds: the training rows are split into 6 consecutive blocks; fold $j$ trains on blocks 1 to $j$ and validates on block $j+1$ (scikit-learn's `TimeSeriesSplit` default).
  - $\lambda$ minimizes the mean validation MSE over the folds. Grid: 100 log-spaced values from $\lambda_{\max}$ to $10^{-3}\lambda_{\max}$.
  - Standardization and the control adjustment are redone inside every fold.
- **Models:** LASSO, and Elastic Net with the mixing parameter (l1_ratio) chosen jointly with $\lambda$ from {0.1, 0.5, 0.9} (Zou and Hastie 2005; the `ElasticNetCV` convention).
- **Selection frequency:** for each penalized feature, the share of out-of-sample windows in which its coefficient is non-zero, by portfolio, target and model (gate item).
- **Standard or not.** Forward chaining is the literal form of time-series cross-validation; blocked $k$-fold is the main alternative (Bergmeir, Hyndman and Koo 2018). Five folds and the $\lambda$ grid are common defaults chosen by Claude. With 60 training months the first fold trains on 10 months, which pushes the choice towards a larger $\lambda$ (closer to the control model): a conservative bias.
- **Software.** Nested cross-validation needs about 17,000 regularization paths, too slow in hand-written Python. scikit-learn (pinned) solves them. A short hand-written coordinate-descent LASSO in `src/stats.py` is checked against it on several windows, so that one implementation can be read line by line (the purpose of D3.10).

#### D5.9 Forecast benchmarks and tests (LOCKED)

- **Against the control model** (HAR for risk, carry spread for returns), fitted on the same training rows: Clark-West, one-sided, Newey-West (D3.8), on the out-of-sample window as in Stage 3, with $R^2_{OOS}$ for the full window, the discovery part and validation. The risk target also reports MSE and QLIKE.
- **Families** in `test_log.csv`: **H3TS-LASSO** and **H2-LASSO**, 8 tests each (2 models × 4 portfolios). BH $q \le 0.05$ is primary ($q \le 0.10$ reported); Holm is the robustness check.
- **Best single-feature model, chosen in real time:** in each training window, among the 37 "control plus one feature" OLS models, the one with the lowest cross-validated MSE on the same folds. It is compared with LASSO and Elastic Net by $R^2_{OOS}$ (family `none`). Stage 3's out-of-sample results are never used to choose it.
- **Reference rows (family `none`):** the return forecasts against the historical mean (as D3.8); the control model fitted on the same rows against the S1 HAR fitted from 2007.

#### D5.10 Strategy use of the forecasts: conditional (LOCKED; changes an outline task)

- **Rule, for both targets:** a forecast is traded only if it beats its benchmark out of sample: Clark-West BH $q \le 0.05$ within its comparison set, and $R^2_{OOS} > 0$ in both the discovery part and validation. This extends the D4.1 condition from return forecasts to risk forecasts.
- **Risk.** For each (model, portfolio) whose log-RV forecast passes against the control model in H3TS-LASSO, a vol-targeting variant is run:
  - $\hat\sigma_t = \exp(f_t + v_t/2)$, with $v_t$ = training SSR / $(n - df)$ and $df$ = 1 + number of controls + number of non-zero penalized coefficients;
  - $s_t = \min(\sigma^*/\hat\sigma_t, 2)$ with the D1.6 $\sigma^*$ and the D4.12 mechanics;
  - compared with the unscaled and vol-targeted baselines under the H5 rule of D4.10, in families **H5L-SR-U, H5L-SR-V, H5L-ES-U, H5L-ES-V** (at most 8 tests each), and with S1 on identical months (tested, family `none`).
  - At most 8 variants.
- **Returns.** The comparison set is LASSO and Elastic Net against the historical mean (8 rows, BH within them). If any forecast passes, Claude Code stops and reports; a strategy rule is then designed with Theo and labelled as designed after seeing results. Otherwise nothing is run or logged.
- **Reason.** A risk forecast that does not beat HAR yields a noisier version of S1, which Stage 4 already tested (D4.15). The outline's "plug forecasts into vol targeting" therefore becomes conditional.

#### D5.11 Logging, counts and housekeeping (LOCKED)

- **Variants:** IDs `S5-nnn` in `variant_log.csv`, net metrics under D2.1 at 0.5x (D2.10). 12 momentum variants (6 standalone, 6 B1; `pre-registered`, `ex-ante`), plus at most 8 conditional LASSO variants. Running total 254 (at most 262).
- **Tests:** strategy tests in `strategy_tests.csv`, with BH within each family and decision scenario (D4.11); regression tests in `test_log.csv`.
- **DSR:** not computed in Stage 5. It is computed for the whole candidate list at the Stage 7 freeze, on a common start date (D4.17).
- **Housekeeping (handoff):** the notebook 08 comparison helpers (`compare`, `es95_rows`, `mdd_rows`, the per-path matched-volatility factor) and the D4.10 verdict logic move to `src/` (append only). Notebook 08 is rerun, and every output must stay byte-identical.
- Stage 5 does not freeze the Stage 7 primary set (D4.14).

### Open issues / revisit later

- Stage 6 and Stage 7 reminders are unchanged (`docs/handoff_notes.md`).

**Variants added to log:** 12 in the Stage 5 run (S5-001 to S5-012; 6 momentum, 6 blends; no conditional LASSO variant, D5.10 not met), plus 3 in Stage 5b (S5-013 to S5-015, REV12, D5.15). Running total 254 after the run, 257 after Stage 5b.

### Stage 5 results and review (2026-12-22)

#### What was done

Stage 5 (commits `3cb1028` to `31e50df`) ran under D5.1 to D5.11:
- **Housekeeping:** the notebook 08 comparison helpers and the D4.10 verdict logic moved to `src/stats.py`; notebook 08 rerun with byte-identical outputs.
- **Notebook `09_momentum.ipynb`** (Question A): MOM1 and MOM12 in G10, EM and Combined; the six 50/50 blends B1; H6 tests and verdicts; overlap, crash and rebound months, D1.10 episodes.
- **Notebook `10_lasso_vol_forecast.ipynb`** (Question B): LASSO and Elastic Net for log RV and returns of the four baselines; benchmarks; selection frequency; the D5.10 condition.
- Docs and `outputs/stage_5_summary.md`.

**Claude's review (2026-12-22).**
- Read `signals.momentum_score`, the LASSO section of `src/stats.py` and notebooks 09 and 10.
- Checked: the momentum window (returns dated $t-f+1$ to $t$, calendar months, membership rule, no partial windows at the start); the LASSO training set (pairs realized by $t$ only); standardization and Frisch-Waugh residualization redone inside every fold; the fold prediction $C b + X g$.
- Recomputed from committed CSVs, outside the notebooks: B1 gross = 0.5 carry + 0.5 momentum (error about 1e-16); every momentum and B1 Sharpe ratio in the summary; $\Delta$Sharpe of B1-MOM1 G10 (+0.262 / +0.128) and matched $\Delta$ES95 of B1-MOM12 EM (−0.0121 / −0.0124); all 16 LASSO and Elastic Net $R^2_{OOS}$ and Clark-West $t$ statistics.
- No bug and no look-ahead found.

#### D5.12 Question A (H6) results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

**Verdicts.** All 12 H6 claims (6 Sharpe, 6 tail at matched volatility) are **not supported** under D2.1 at 0.5x and D2.2 at 1x; `h6_full` is False for every blend; none is cost-dependent.
- **H6-SR:** no $q \le 0.10$ (minimum 0.39 under D2.1 0.5x, 0.25 under D2.2 1x). The only positive difference, B1-MOM1 G10 (+0.26 / +0.13), is not significant and is negative in validation (−0.51 / −0.77).
- **H6-ES:** the only BH survivor is B1-MOM12 EM, and it is a **worse** tail at matched volatility (−1.2% a month, $q$ 0.044 / 0.047).

**Momentum alone** (net discovery Sharpe, D2.1 0.5x): MOM1 0.23 (G10), −0.15 (EM), −0.34 (Combined), about −1.0 in validation; MOM12 −0.42 to −0.75, negative in validation. Turnover 30 to 33 a year (MOM1) and 9 to 10 (MOM12), against 2.4 to 6.7 for carry.

**Not carry in disguise.** Score-carry Spearman 0.05 to 0.14; long-slot overlap 36% to 40% against about 30% at random.

**Crash and rebound months** (descriptive, D5.5; 14 discovery crash months per universe): carry loses 3.2% to 4.8% a month, MOM1 earns +0.7% to +1.9%, and B1-MOM1 roughly halves the loss. In rebound months MOM1 loses 0.6% to 1.3%.

**Why MOM1 hedges crash months: a lagged reaction (Claude's review; descriptive, ex post, computed from `momentum_returns_monthly.csv`; reproduced in notebook 09 by Stage 5b, D5.15).**
- The sign of MOM1's exposure to carry flips with last month's carry return. Discovery correlation of MOM1 with carry: after a positive carry month +0.57 (G10), +0.34 (EM), +0.21 (Combined); after a negative one −0.62, −0.68, −0.65.
- Its crash-month gains come from crashes that follow a bad carry month (10, 6 and 8 of the 14 crash months): MOM1 then earns +3.5%, +2.3% and +2.6% a month on average. In crash months that follow a good carry month it loses (−1.9%, −0.5%, −0.4%).
- **Mechanism.** MOM1 is long last month's winners. After a bad carry month those are the funding currencies, so MOM1 is effectively short carry for one month. It is a one-month timing rule on carry, not independent diversification.
- **Link to the earlier stages.** This is the same pattern as vol targeting (Stage 1) and the Stage 4 scaling and trigger rules: they help when a crash persists (the GFC), and fail when a crash starts from calm (2013, 2015-01, 2020-03) or when carry rebounds. Every method in Stages 1 to 5 that helps in crashes is a reaction to the previous month. This motivates Stage 6 (H7): whether a faster, intra-month reaction helps.

**Power (Claude).** The Sharpe-difference standard errors of the blends are 0.22 to 0.27, not the 0.08 recorded in advance in D5.6 from Stage 4: the blends differ much more from carry than the Stage 4 variants did. Only differences of about 0.45 could be detected. The H6 result is "no evidence, with negative validation signs", not "shown to fail".

**MOM12 and reversal (Claude, after Theo's question).**
- MOM12's negative gross discovery Sharpe is not significant ($t$ −0.90, −1.44, −1.02 in G10, EM, Combined).
- Reversed (−MOM12), the net discovery Sharpe would be 0.13, 0.14, 0.01 (D2.1 0.5x) and 0.21, 0.22, 0.11 (D2.2 1x); validation 0.03, −0.16, −0.23 (D2.1 0.5x). These numbers were computed before the reversal was registered (D5.15).

#### D5.13 Question B results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

- **Risk (H3TS-LASSO):** $R^2_{OOS}$ against HAR from −4.7% (Elastic Net, Combined) to +0.23% (LASSO, G10). No $p < 0.05$; smallest BH $q$ 0.29; no Holm survivor.
- **Returns (H2-LASSO):** $R^2_{OOS} \le 0$ against the carry-spread control in every portfolio; every $q$ = 1.00. Against the historical mean the smallest $q$ is 0.51.
- **Selection.** Cross-validation chooses a penalty at or near $\lambda_{\max}$ in most windows: no penalized feature is kept in 78% to 100% of out-of-sample windows, except Combined risk (55% LASSO, 37% Elastic Net).
- **Stage 3 leads do not survive cross-validation (Claude).** The real-time best single-feature search often picks the Stage 3 in-sample leads (VRP level for G10 risk 48%, VIX for G10 returns 49%, EM ATM spread for EM returns 73%), but LASSO rarely or never keeps them.
- **D5.10:** 0 of 16 rows pass; no LASSO strategy was run or logged; the return stop was not triggered.
- **Reading:** the Stage 3 null for portfolio risk and returns is not an artefact of one-at-a-time testing ("B not supported", D5.1).

#### D5.14 Stage 5 interpretations (LOCKED; Claude Code's interpretations, checked by Claude, confirmed by Theo 2026-12-22)

1. **Penalized features:** 38 for risk (the carry spread plus the 37 Stage 3 features) and 40 for returns (the three HAR terms plus the 37), as D5.7 states; selection frequency is reported for every penalized feature.
2. **EM and Combined** start one month late (their 2010-09-30 row has no $\log RV^q$): first forecast 2014-01-31, evaluated on 89 months, flagged `starts_late` (as D3.14).
3. **Numerical zeros:** penalized coefficients with $|g| \le 10^{-12}$ are treated as zero (68 residues of order $10^{-17}$ at $\lambda_{\max}$; the next-smallest is $6.7 \times 10^{-5}$).
4. **Identical forecasts:** where no penalized feature is selected, the LASSO forecast is set equal to the control forecast in the evaluation (floating-point differences up to $1.9 \times 10^{-14}$ otherwise give arbitrary Clark-West statistics); where a model equals its benchmark in every month (EM returns), $p = 1$ is recorded. Claude's recomputation with the same rule reproduces every row.
5. **Convergence warnings:** 90, all in inner-fold paths at small $\lambda$, none in a final refit; reported, not removed.

#### D5.15 Stage 5 review decisions and Stage 5b (LOCKED; Claude proposed, Theo decided 2026-12-22)

- **No change to the Stage 5 design or results.** Both gate items are satisfied: momentum results net of costs with crash-period analysis (notebook 09); the LASSO out-of-sample comparison against HAR with a selection frequency table (notebook 10).
- **Stage 5b, a small revision run** (Theo: fix the known small problems now rather than in Stage 6):
  - **(a) Row ownership.** Notebook 08 rewrote `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv` in full, so a rerun of 08 alone deleted the Stage 5 rows. It now replaces only its own rows, in place; rerunning 08 alone must leave all three files byte-identical. The rerun-order note in the README is removed.
  - **(b) Correction.** `outputs/stage_5_summary.md`, Section 5, describes Stage 6 as "event and announcement effects". H7 is intra-month (daily) de-risking triggers (outline 5.3, Stage 6). Corrected in Stage 5b.
  - **(c) MOM1 timing diagnostic** (D5.12) added to notebook 09 as a descriptive step, labelled as added after the review and ex post, so that the numbers can be reproduced inside the repo.
  - **(d) REV12** added to notebook 09 (below).
- **REV12, an ex-post candidate for the Stage 7 secondary set (Theo proposed; specification by Claude).**
  - Weights $w^{REV12}_{i,t} = -w^{MOM12}_{i,t}$ (same $k$, same formation dates), in G10, EM and Combined: variants S5-013 to S5-015. No other window, no skip month, no blend with carry.
  - `origin` = `grid` (found by exploration, not registered before the Stage 5 run), `mechanism` = `ex-post`. Mechanism note: long-horizon reversal, related to the currency value factor (Asness, Moskowitz and Pedersen 2013). A PPP-based value factor cannot be built here (US CPI only), so −MOM12 is the stand-in.
  - Metrics only: no test, no family, no claim. Its costs equal MOM12's by construction (checked).
  - **Transparency:** the idea came after seeing the Stage 5 MOM12 results, and its discovery and validation numbers (D5.12) were computed before it was registered.
  - **Stage 7 commitment:** REV12 (all three universes, this specification) enters the secondary set at the freeze. Expectation recorded in advance: with 60 evaluation months (Sharpe standard error about 0.45) and a net discovery Sharpe of 0.01 to 0.14, it is unlikely to be distinguishable from zero. Its value is the process: an ex-post pattern tested on data not used to find it.
- **Rule for future ex-post candidates (Claude proposed, Theo agreed):** an idea found after seeing results may enter the Stage 7 secondary set only if (i) its mechanism is written down before it is computed in a notebook, (ii) its specification is frozen without tuning, and (iii) it is run on every universe of the original variant, not only the best one. It is logged with `mechanism` = `ex-post`.
- **Stage 7 candidates:** Stage 5 adds none to the primary set. B1-MOM1 G10 is the only blend with a positive discovery $\Delta$Sharpe; it is not significant and negative in validation.

#### D5.16 Stage 5b results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

Stage 5b (commits `86695ba` to `612178d`, `outputs/stage_5b_summary.md`) applied D5.15 (a) to (d). No Stage 5 design or result changed.
- **Row ownership (a).** Notebook 08 replaces only its `S4-` rows in `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv`, in place, through `stats.replace_own_rows` (earlier stages, then its rows, then later stages; other rows written back as text). Rerun alone with the Stage 5 rows present, it left every output and all three shared files byte-identical. Notebook 09 keeps its explicit-ID helper (S5-001 to S5-015), because the `S5-` prefix is shared with notebook 10. Notebooks 08, 09 and 10 can each be rerun alone.
- **Correction (b).** `stage_5_summary.md`, Section 5, now states that H7 (Stage 6) tests intra-month daily de-risking triggers. The same wrong description was also corrected in the notebook 09 header, and the notebook 10 text on the variant total.
- **MOM1 timing diagnostic (c).** Notebook 09, Step 10b reproduces every D5.12 discovery value. In validation, the "after a bad carry month" pattern repeats in all three universes (correlation of MOM1 with carry −0.81 G10, −0.67 EM, −0.69 Combined); the "after a good month" pattern repeats only in G10 (+0.69; EM −0.02, Combined −0.03). MOM1's mean net return in validation is negative after both kinds of month: the hedge repeats, but it does not earn money. Descriptive and ex post.
- **REV12 (d).** S5-013 to S5-015 logged (`grid`, `ex-post`). Gross return = −MOM12 and cost = MOM12 cost in every month and scenario (difference exactly 0). Net discovery Sharpe 0.13, 0.14, 0.01 (D2.1 0.5x) and 0.21, 0.22, 0.11 (D2.2 1x), s.e. 0.31; validation 0.03, −0.16, −0.23 (D2.1 0.5x). Turnover 9 to 13 a year. Metrics only; Stage 7 secondary set, specification frozen (D5.15).
- **Notebook 10** rerun byte-identical; check 10 now compares file contents instead of fixed row counts.
- **Counts.** 257 variants; 2,988 strategy-test rows; 92 verdict rows; 2,240 regression tests.

**Claude's review (2026-12-22).** Read the five commits and `stats.replace_own_rows`. Confirmed from `git diff 31e50df HEAD --numstat` that the only output changes are pure appends (`momentum_returns_monthly.csv`, `momentum_metrics.csv`, three `variant_log.csv` rows) plus the new `momentum_timing_diagnostic.csv`. Recomputed from the committed CSVs the REV12 identities (exactly 0), the REV12 Sharpe ratios and the six validation correlations of Step 10b; all match. No problem found.

**Note for Stage 6.** Notebook 08 sets `STAGE_ORDER = ["S1-", "S4-", "S5-"]`, and `replace_own_rows` raises an error for an unknown prefix. Once Stage 6 writes `S6-` rows, rerunning notebook 08 would stop with that error (a loud failure, not a silent one). Stage 6 housekeeping adds `"S6-"` and `"S7-"`.

**Workflow note.** D5.12 to D5.15 were committed after the Stage 5b run rather than before it. Claude Code found them in the working tree, used that text, and left the file for Theo to commit. The content it used is the committed content.

#### Open issues and things to revisit later

- **Stage 6:** the design should start from D5.12's reading (every crash-helping rule so far is a one-month-lagged reaction) together with D4.17; the open Stage 2 items (costing intra-month trades, extreme off-month-end spreads), FOMC dates and daily mark-to-market remain.
- **Stage 7:** REV12 in the secondary set (D5.15); the D4.17 reminders.
- **Stage 6 housekeeping:** `STAGE_ORDER` in notebook 08 gains `"S6-"` and `"S7-"` (D5.16).
- **Test count:** 257 strategy variants; 2,988 strategy-test rows; 92 verdict rows; 2,240 regression tests.

---

## Stage 6: Intra-month risk management (daily)

**Date:** design choices D6.1 to D6.14 agreed by Theo on 2026-12-22, before the Stage 6 prompt was written.
- Claude first listed the open choices from `docs/handoff_notes.md`, each with a default, a reason and a note on whether it is standard.
- Theo then set two principles for the design: (1) prefer the more mainstream choice with clearer logical support; (2) do the research that is necessary, with the resume and interviews as the main purpose and learning as a secondary one.
- Claude rebuilt the stage around one question: speed up the rules that already failed at monthly frequency, and add the standard intra-period rule of the literature, a stop-loss. Theo accepted the structure, the 2×2 vol-targeting table (D6.3) and the same-close diagnostic (D6.2), and set the stop-loss reduction to 0.5, as in Stage 4 (D6.5).

### Decisions and reasons

#### D6.1 Scope: Question C and how each outcome is read (LOCKED)

- **Question C.** Every rule in Stages 1 to 5 that helps in crashes reacts to the previous month: vol targeting (Stage 1), the Stage 4 scaling and trigger rules, and one-month momentum (D5.12). They help when a crash persists and fail when it starts from calm or when carry rebounds. Does the same kind of reaction, made faster (inside the month, decided at the close of day $d$ and executed at $d+1$), reduce expected shortfall and drawdown at equal volatility, net of costs, relative to monthly-only rebalancing?
- **Design logic.** Take rules that already failed at monthly frequency and change only their frequency (Rule A, vol targeting, D6.3; Rule B, the Stage 4 VIX trigger, D6.4), and add the standard intra-period rule studied in the literature, a stop-loss (Rule C, D6.5). Each Stage 6 variant changes one thing relative to a monthly rule that was already tested.
- **Readings recorded in advance.**
  - **Supported:** the lag was the problem; intra-month risk control is an effective channel, distinct from selection, month-end timing and combination.
  - **Not supported**, with two possible causes, separated by the crash-month table (D6.13): (a) the signals are late even within the month (most of the loss is realized before the execution day, or carry rebounds after the cut); (b) the signals are timely, but the extra trades cost more than they save under D2.2.
- **Known limit.** A one-day jump from calm (2015-01-15, SNB) cannot be caught by any rule that trades at $d+1$. The test concerns crashes that unfold over days or weeks. At daily frequency several crashes that were sudden at monthly frequency did unfold that way (2013-05 to 2013-06; 2020-02 to 2020-03).
- **Priors recorded in advance.**
  - Kaminski and Lo (2014): a stop-loss raises the expected return only if returns are positively autocorrelated; under a random walk it lowers it. The carry portfolios' variance ratios of daily-based to monthly volatility are 0.66 to 0.77 in discovery (the mean-reversion direction, not significant; notebook 03, Step 6b). This is a mild prior against Rule C.
  - Stage 4's month-end triggers: the 3 ES tests with $p < 0.05$ all pointed the wrong way (D4.15). Monthly vol targeting did not beat the unscaled baseline (Stage 1).
  - Power: a rule that changes exposure on few days gives a difference series that is mostly zero, so small effects will not be detectable.

#### D6.2 Execution timing (LOCKED; clarifies D0.2)

- **Rule.** A signal computed from data at the close of day $d$ is executed at the close of the next weekday $d+1$, at the prices and spreads of $d+1$. The new exposure earns from the return dated $d+2$; the return dated $d+1$ is earned at the old exposure.
- **Month-end rebalancing is unchanged.** Monthly weights and their month-start scale are formed and traded at the month-end snapshot $t$, as in every earlier stage (D1.4, outline 5.6). Only intra-month changes follow the $d+1$ rule.
- **Same-close diagnostic (`-SC`).** Each pre-registered variant is also run with its intra-month trades executed at the close of the signal day $d$ (earning from $d+1$).
  - It is **not tradable**: for the stop-loss the signal is the closing price itself, and eight EM currencies are recorded hours before the New York close (data dictionary, "Close times"), so their price of day $d$ cannot be traded after the New York close of $d$ is seen.
  - It measures what one day of lag costs, and it serves as the gate's timing check (outline Stage 6: "trigger timing verified").
- **Clarification of D0.2 (what changed, why, what was looked at).** D0.2's bullet "a position decided at the close of day $t$ earns the return of day $t+1$" describes execution at the signal's own close. From Stage 6 on, that sentence describes only the `-SC` diagnostic; tradable rules follow `CLAUDE.md` ("trades triggered by daily signals execute at t+1"). D0.2's text is not edited. Why: the two readings differ by one day, which is exactly what Stage 6 measures, so the convention must be explicit. Information looked at: none; the clarification was made before any Stage 6 computation.
- **Standard or not.** At least one day of implementation lag is the usual conservative convention for daily rules. The diagnostic is Claude's choice.

#### D6.3 Rule A: faster volatility targeting, a 2×2 table (LOCKED)

- **Estimator × frequency:**

  | | Monthly | Weekly |
  |---|---|---|
  | 63-day sample covariance (D1.6) | the vol-targeted baseline | `VTW-63` (pre-registered) |
  | EWMA, $\lambda = 0.94$ | `VTM-EW` (reference) | `VTW-EW` (pre-registered) |

- **Weekly rule.** On the last weekday of each calendar week inside a holding month, $\hat\sigma$ is re-estimated for the current month's weights with the same estimator and the same inputs as its monthly counterpart, and $s = \min(\sigma^*/\hat\sigma, 2)$ with the D1.6 $\sigma^*$ of the universe. The change is executed under D6.2. The month-end scale is the monthly rule's scale, so at every month-end the weekly variant holds exactly what its monthly counterpart holds. The ranking is unchanged.
- **Why two estimators.** The 63-day window moves slowly, so re-estimating it more often changes little. EWMA is the standard fast estimator. The table separates the effect of the estimator from the effect of the frequency.
- **`VTM-EW`** is the Stage 1 variant S1-037 to S1-039 (`ewma094_cap2`, a D1.6 exploration). Stage 6 recomputes its net returns under D2.10 and uses it as the reference; it is not logged again.
- **No 1W forwards.** Changing the scale adjusts the 1M forwards already held (costs in D6.8). 1W forwards would only be needed to re-open the positions every week.
- **Standard or not.** Vol targeting is standard (Moreira and Muir 2017, at monthly frequency). EWMA with $\lambda = 0.94$ is the RiskMetrics standard. Weekly or daily re-estimation is common in practice (Harvey et al. 2018 study vol targeting across asset classes). The outline names weekly re-estimation as the comparator.

#### D6.4 Rule B: the Stage 4 VIX trigger, checked daily (LOCKED)

- **Rule.** The D4.5 VIX trigger (S4-025 to S4-027: scale 0.5 when the VIX z-score is above 1, otherwise 1), with only its frequency changed.
  - At month-end $t$ the scale is set exactly as in Stage 4, from z24 at $t$.
  - On each weekday $d$ inside the month, $z_d = (\text{VIX}_d - m_t)/sd_t$, where $m_t$ and $sd_t$ are the rolling 60-month mean and standard deviation of month-end VIX that define z24 at $t$ (known at $t$; at $d = t$ the formula gives z24 itself).
  - The scale target is 0.5 if $z_d > 1$ and 1 otherwise, executed under D6.2, so the scale can go down and back up within the month.
- **Mechanism (ex ante).** Carry losses coincide with rising VIX (Brunnermeier, Nagel and Pedersen 2008; D3.20: same-month ΔVIX $t = -8.1$ for G10). The question is whether the first part of a VIX rise anticipates the rest of the month's loss.
- The comparison with S4-025 to S4-027 isolates the effect of the frequency (reference rows, D6.11).
- **Start.** z24 exists from 2008-12-31, so Rule B covers only the end of the GFC, as in Stage 4.

#### D6.5 Rule C: intra-month stop-loss (LOCKED)

- **Rule.** On the unscaled baseline. Let $R_{t,d} = \sum_{\tau \in (t,d]} \sum_i w_{i,t}\, r_{i,\tau}$ be the cumulative daily return since month-end $t$ of the held weights at full size. If $R_{t,d} \le -c\,\hat\sigma_t/\sqrt{12}$, where $\hat\sigma_t$ is the D1.6 forecast of the same weights at $t$, the scale is cut to 0.5 (executed under D6.2). It stays at 0.5 until the next month-end, where it returns to 1 with the new ranking. At most one cut per month.
- **Pre-registered:** $c = 1$ (one forecast monthly standard deviation).
- **Reduction 0.5, not a full exit (Theo).** The same reduction as Rule B and the Stage 4 triggers, so that differences between the rules come from when they trigger, not from how much they cut. Kaminski and Lo define a stop-loss as a full exit. Partial stops are common in practice, and their result (a stop-loss helps only with positive autocorrelation) applies in the same direction, scaled by the size of the cut.
- **Sensitivity (logged as `grid`):** $c \in \{0.5, 1.5\}$, scale 0.5, in all three universes. The three thresholds are reported together.
- **No path dependence.** The signal is computed on the full-size baseline holdings, not on the overlay's own position.
- **Standard or not.** Stop-loss rules are the standard intra-period rule in the literature (Kaminski and Lo 2014). A threshold in units of forecast volatility is common practice. The value of $c$ and the 0.5 reduction are choices.

#### D6.6 Not run (LOCKED)

- **FOMC-day trigger.** It needs data outside the Bloomberg set, and it is an event-risk rule, which answers a different question from reacting faster to an unfolding crash. Of the D1.10 episodes only 2013 relates to the Fed, and its key day (2013-05-22) was congressional testimony, not a meeting.
- **Short-to-long EWMA volatility ratio trigger.** A discrete, thresholded form of vol targeting; its mainstream continuous form is Rule A.
- **Threshold grids for Rules A and B.** They inherit their parameters from D1.6 and D4.5, and Stage 4 already ran the trigger grid. Only Rule C has a new parameter (D6.5).
- **Also not run:** an alternative re-entry rule for Rule C; vol targeting combined with a trigger (two changes; "faster vol targeting" is Rule A); the Options universe (no option signal is used, as D5.3); daily mark-to-market of the held forward (D6.7).

#### D6.7 Daily returns (LOCKED; closes the Stage 0 open item on daily forward returns)

- D1.5 daily returns: spot log return plus the carry accrual $c_{i,t}/N_{t+1}$. A position reduced inside the month earns only the elapsed part of the carry, not the full-month carry of the D1.7 exit rule.
- The D3.2 bad-print rule is applied to the daily returns used for intra-month P&L and for the Rule C signal (a data-validity rule, as D0.12 and D3.2). The estimators of Rule A use exactly the inputs of their monthly counterparts, so that the month-end scales reproduce Stage 1. D3.2 hits that fall in held positions are counted.
- **Daily mark-to-market of the held forward: not done.** Its difference from D1.5 is the change in the 1M carry within the month times the remaining fraction of the month (a 1 pp change in the rate differential is about 0.08% times that fraction), about an order of magnitude smaller than daily spot moves. Stage 0's suggestion of a G10 check is withdrawn as not necessary.

#### D6.8 Costs of intra-month trades (LOCKED; closes the Stage 2 open item)

- **Both cost models, with the D2.10 multipliers** (D2.1 at 0.5x primary, D2.2 at 1x, D2.1 at 1x as the upper bound):
  - an intra-month reduction of $|\Delta w|$ pays the spot half-spread $h^S$ of the execution day (the D1.7 and D2.12 early-exit rule);
  - an intra-month increase (Rules A and B) pays the 1M outright forward half-spread $h^F$ of the execution day (a new forward).
- **Month-end, D2.1:** the position opened at $t$ pays $h^F_t$; the position still held at $t+1$ pays $h^S_{t+1}$, so a reduced position closes only what is left.
- **Month-end, D2.2:** the roll rule uses the position actually held at the end of the month, after intra-month changes, as the previous position.
- All costs of a holding month are charged to the return dated $t+1$ (D1.12).
- **Why D2.2 decides here.** Under D2.1 an intra-month reduction only moves part of the closing trade from $t+1$ to the execution day, so the D2.1 cost barely changes. Under D2.2 a position that could have been rolled cheaply must be closed and later reopened. This is the turnover blindness of D2.1 that D2.10 anticipated for H7.
- **Standard or not.** No literature standard. A direct extension of D2.1, D2.2 and the D1.7 precedent (Claude's choice).

#### D6.9 Extreme quotes on intra-month trade days (LOCKED; closes the Stage 2 open item)

- **Rule.** On an intra-month execution day $e$, an effective half-spread (after D2.4) is a suspected bad quote if it exceeds 10 times the median of the positive values over the 63 weekdays ending at $e-1$, and the value of the next weekday is back within 2 times that median. It is then replaced by that median. Otherwise it is used as quoted: crisis widening is about 2 to 4 times the median and lasts for days (Stage 2).
- It uses day $e+1$, so it is a data-validity rule (as D3.2), not a trading rule. Month-end trade days are not screened (no extreme quote fell on one, Stage 2), so the baselines are unchanged. Every hit is reported with its effect on costs.
- **Known cases (Stage 2):** PHP forward 11,649 bp (2010-02-11), PEN spot 762 bp (2011-01-14), CLP spot 722 bp (2008-11-06), THB forward 774 bp (2019-04-25).
- **Standard or not.** No standard; the logic of D3.2 (extreme and reversed the next day). Claude's choice.

#### D6.10 Asynchronous snapshots (LOCKED)

- Signals use every currency's data as recorded, without an adjustment.
  - For the eight EM currencies recorded before the New York close, the earlier snapshot holds less information, not more, so it is not a look-ahead risk. Their trade at $d+1$ is at their $d+1$ snapshot, which comes after the New York close of $d$.
  - Rule C uses a cumulative sum, in which asynchrony only shifts part of a day's move to the next day. Rule A uses the Stage 1 estimators. Rule B uses no FX data.
- No two-day measure: D3.17 rejected it as non-standard, with two-day to plain variance ratios of 0.98 to 0.99.

#### D6.11 Universes, baselines and comparisons (LOCKED)

- **Universes:** G10, EM, Combined, with the D1.2 $k$.
- Rules B and C overlay the unscaled baseline (one change per variant, D4.1). Rule A changes the frequency of the vol-targeted baseline and of its EWMA version.
- Every variant is compared with **both monthly baselines** (unscaled and vol-targeted, same universe) on identical realization months, with ES and drawdown at matched volatility (D4.9), and native numbers as well.
- **Reference comparisons that isolate the frequency** (tested, family `none`): `VTW-EW` against `VTM-EW`; `VIX-D` against the Stage 4 VIX trigger of the same universe. `VTW-63` against the vol-targeted baseline is already in the H7 families.

#### D6.12 H7 claim rule, families and logging (LOCKED)

- **Claim.** H7 is stated in terms of drawdown and expected shortfall, so each variant has one claim: ES95 at matched volatility is better (less negative) with BH $q \le 0.05$, and the Sharpe point estimate is not lower, against both baselines, under both D2.1 at 0.5x and D2.2 at 1x, with the validation signs agreeing. Verdict labels as D4.10: supported, discovery only, cost-dependent, not supported.
  - Sharpe-difference tests are run and reported, but are not part of the verdict.
  - Maximum drawdown at matched volatility is reported with its interval, as information (D4.9).
- **Tests:** the Ledoit-Wolf Sharpe test and the paired block bootstrap on discovery (D4.9, `stats.compare_strategies`); validation point estimates and signs.
- **Families, per decision scenario:**
  - `H7-SR-U`, `H7-SR-V`, `H7-ES-U`, `H7-ES-V`: 12 tests each (VTW-63, VTW-EW, VIX-D, SL-1.0 × 3 universes);
  - `H7-SL-SR`, `H7-SL-ES`: 9 tests each (SL-0.5, SL-1.0, SL-1.5 × 3 universes, against the unscaled baseline, discovery only). Reported, not part of the verdict.
- **Reported for every variant:** turnover including intra-month trades; cost by component (month-end and intra-month); scale changes per year; the share of days at reduced scale; for Rules B and C the share of false triggers (a cut is false if the baseline's cumulative return over the days spent at the reduced scale is $\ge 0$).
- **Variants:** IDs `S6-nnn`. 12 pre-registered; 6 Rule C sensitivity cells (`grid`); 12 `-SC` diagnostics (`pre-registered`, mechanism `none`, not tradable). 30 new variants, running total 287. Logged net metrics use D2.1 at 0.5x (D2.10).
- **Deflated Sharpe ratio:** not computed in Stage 6 (as D5.11); it is computed at the Stage 7 freeze.
- **Stage 7:** Stage 6 does not freeze the primary set (D4.14).

#### D6.13 Crash-month analysis (LOCKED; descriptive)

- **Months:** the D5.5 crash months (the lower 10% of the gross unscaled baseline over discovery, 14 per universe) and the D1.10 episode months, including 2020-03 in validation.
- **For each month and universe:**
  - the baseline's loss;
  - the sign of the previous month's baseline return (the D5.12 reading);
  - the share of the month's loss on its worst day (the daily speed of the crash);
  - for each pre-registered rule: the execution day of its first intra-month change, the baseline's loss after that day, and the rule's return minus the baseline's, net under both decision cost models.
- Summaries by the previous month's sign and by the worst-day share. Descriptive only, not tested.

#### D6.14 Housekeeping (LOCKED)

- `STAGE_ORDER` in notebook 08 gains `"S6-"` and `"S7-"` (D5.16). Notebook 08 rerun alone must leave every output byte-identical.
- **Notebook 09's own row helper (found while preparing Stage 6).** It writes its rows after every row that does not start with `S5-` and before the later `S5-` rows. Once Stage 6 rows exist, a rerun of notebook 09 alone would move the Stage 5 rows after the Stage 6 rows (content unchanged, order changed). Fix: rows of later stages (`S6-`, `S7-`) are placed after the Stage 5 rows. Rerun alone, notebook 09 must leave the shared files byte-identical.
- Notebook 11 writes the shared tables with `stats.replace_own_rows` (prefix `S6-`).

### Open issues / revisit later

- **Stage 7:** unchanged (`docs/handoff_notes.md`).
- **Hedging overlay** (D4.6): optional extension after Stage 6.

**Variants added to log:** 30 in the Stage 6 run (S6-001 to S6-030), running total 287; 12 planned in Stage 6b (S6-031 to S6-042, D6.19), running total 299.

### Stage 6 results and review (2026-12-22)

#### What was done

Stage 6 (commits `c8577de` to `31e73e8`, `outputs/stage_6_summary.md`) ran under D6.1 to D6.14:
- **Housekeeping (D6.14):** notebook 08 `STAGE_ORDER` gains `S6-` and `S7-`; notebook 09 writes its shared rows in stage order (its check 10 was made stage-aware as well). Both rerun alone with byte-identical outputs.
- **`src/` additions** (append only): the timing engine `backtest.intra_month_scale_paths`, `intra_month_strategy_returns`, `trading_realistic_costs_held`, `screen_intra_month_spreads`; `signals.vix_daily_z`, `signals.month_to_date_return`.
- **Notebook `11_daily_risk_management.ipynb`:** Rules A, B and C, the same-close diagnostics, tests, verdicts, trigger statistics, crash months and episodes; 13 of 13 sanity checks pass.
- Docs (methods notes, data dictionary Section 14, artifact registry, README) and the stage summary.

**Claude's review (2026-12-22).**
- Read the new `src/` code and notebook 11. Checked: signal days strictly inside the holding month; execution at the next weekday, void at or after the month-end; per-currency delay on days without an observed price; in-force scale from the return day after the execution close; D2.1 closing leg on the position left at the month-end; D2.2 roll on the position actually held; the daily VIX z with window moments frozen at $t$; the month-to-date return from returns dated $\le d$.
- Recomputed from the committed CSVs, outside the notebook: all 72 discovery ES95 differences at matched volatility of the 12 pre-registered variants against both baselines (largest gap $1.2 \times 10^{-16}$) and their Sharpe differences (third decimal, ddof); the BH $q$ of one family; the gross identity in every month without an intra-month trade (Rule C against the unscaled baseline and Rule B against S4-025 to S4-027: difference exactly 0); execution lags of all 8,874 portfolio decisions (exactly one weekday for tradable variants, zero for `-SC`); at most one Rule C cut a month; no output date after 2021-06-30.
- No bug and no look-ahead found.
- **Two problems found.** (i) The reading of the 2×2 table in notebook 11 and the summary ("the tail improves mostly through the estimator, not the frequency") does not match the table's own numbers (D6.15). (ii) The docstring of `signals.vix_daily_z` says VIX closes at 16:15 New York "after the FX snapshot"; 16:15 is before the 17:00 FX snapshot (data dictionary). Neither changes a number. Both are corrected in Stage 6b (D6.18).

#### D6.15 Stage 6 results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

**Counts.** 30 variants (S6-001 to S6-030), running total 287; `strategy_tests.csv` +1,269 rows (4,257); `strategy_verdicts.csv` +12 rows (104).

**Verdicts (D6.12).** All 12 pre-registered claims are **not supported**, under both decision cost models; none is "discovery only" or "cost-dependent".
- `H7-ES-U`: two tests at $q \le 0.05$ under both cost models: **SL-1.0 EM** (ES95 at matched volatility +0.0050 / +0.0043, $q$ 0.005 / 0.020; validation agrees) and **VIX-D Combined** in the wrong direction (−0.0058 / −0.0067, $q$ 0.034 / 0.012).
- `H7-ES-V`: none at $q \le 0.10$ (smallest 0.104 / 0.105), although 11 and 10 of 12 estimates are positive.
- `H7-SR-U`, `H7-SR-V`: none at $q \le 0.05$; against the unscaled baseline 10 and 11 of 12 Sharpe differences are negative.
- `H7-SL-ES`: SL-0.5 EM and SL-1.0 EM (and SL-0.5 Combined under D2.1 0.5x) at $q \le 0.05$, all positive.

**SL-1.0 EM, the closest case.** It fails against the vol-targeted baseline ($q$ 0.104 / 0.105), and its D2.2 Sharpe point estimate is 0.04 below the unscaled baseline's. Discovery, gross: skewness −0.15 (unscaled baseline) → +0.08, ES95 −4.1% → −3.5%, volatility almost unchanged (7.0% → 6.9%). Turnover rises from 6.7 to 11.2 a year, so D2.2 lowers its net Sharpe from 0.25 to 0.19.

**Rule A, the 2×2 table (corrected reading; discovery, 134 common months, D2.1 0.5x).** Improvement of matched ES95 against the monthly 63-day cell, in percentage points of a monthly return:

| | estimator only (monthly, EWMA) | frequency only (weekly, 63-day) | both (weekly, EWMA) |
|---|---|---|---|
| G10 | +0.33 | +0.38 | +1.06 |
| EM | −0.12 | +0.02 | +0.24 |
| Combined | +0.33 | +0.04 | +0.47 |

- Only the corner where both are fast improves the tail consistently: it has the least negative matched ES95 in all 6 universe × period cells, under both cost models. Neither speed-up alone is consistent.
- The effect is small (0.2 to 1.2 pp) and not significant against the vol-targeted baseline (VTW-EW $q$ 0.10 to 0.35). The one significant reference test, VTW-EW against VTM-EW in G10 (ES95 +0.007, $p$ 0.012 / 0.010), is a **frequency** effect given EWMA.
- Weekly re-estimation does not raise the Sharpe ratio, and weekly EWMA roughly doubles turnover (G10 5.7 → 12.3 a year).
- **Correction.** Notebook 11 and `stage_6_summary.md` state that the gain comes "mostly through the estimator". That holds for Combined in discovery only; in G10 the frequency step given EWMA is the larger one.
- **Correction of the table (Stage 6b review, D6.21; Claude's error).** The G10 values are +0.37 (frequency only) and +1.05 (both), not +0.38 and +1.06: Claude rounded the base cell to −0.065 before subtracting. Exact values from `daily_rm_vt_2x2.csv`, G10 / EM / Combined: estimator only +0.325 / −0.122 / +0.328; frequency only +0.371 / +0.020 / +0.044; both +1.052 / +0.236 / +0.469. The reading does not change.

**Rule B is worse daily than at month-ends.** Against the Stage 4 trigger of the same universe (D2.1 0.5x / D2.2 1x): Combined Sharpe −0.12 / −0.15 ($p$ 0.032 / 0.022) and ES95 −0.004 / −0.005 ($p$ 0.022 / 0.009); G10 and EM Sharpe −0.09 to −0.13 ($p$ 0.035 to 0.10).
- 75% of its 24 discovery cuts are false; the unscaled baseline earns +15 to +21 bp a day on its half-size days, against +0.3 to +0.9 bp on other days.
- The cuts cluster in a few episodes (discovery: 7 in 2011, 6 in 2016, 4 in 2015). In validation (25 cuts, 13 of them in 2019) the 60-month window spans a calm period, so modest VIX rises give $z > 1$ (32% of validation days at half size).

**One day of lag.** Same-close minus tradable: discovery Sharpe −0.04 to +0.05, matched ES95 within ±0.003.

**Crash months (descriptive).** SL-1.0 cuts after most of the month's loss: of the mean crash-month loss in months where it acts, 89% (G10), 64% (EM) and 71% (Combined) comes before its execution day. No rule moves before 2015-01-15.

#### D6.16 Reading of Question C (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

- **H7 is not supported.** Reacting inside the month does not reduce expected shortfall at matched volatility against both monthly baselines, net of costs.
- **Mainly cause (a) of D6.1, timing:** the stop-loss acts after most of a crash month's loss; the fastest crashes (2015-01, 2015-08) are one- or two-day jumps; VIX spikes are followed by carry rebounds; weekly vol targeting acts early but changes exposure by little.
- **Not mainly cause (b), costs:** the two decision cost models agree on every verdict, and the rules are not ahead before costs either. D2.2 widens the gap for the high-turnover rules.
- Low power adds to this (the largest tail effects are 0.5 to 1 pp of monthly ES95).
- **The logic chain, completed:** carry crashes can be neither predicted (Stages 3 to 5) nor escaped by reacting faster (Stage 6). The one hint is the stop-loss in EM, significant against the unscaled baseline only.

#### D6.17 Stage 6 interpretations (LOCKED; Claude Code's interpretations, checked by Claude, confirmed by Theo 2026-12-22)

1. A trade on a D1.7 exit day itself is allowed (none matters; 9 exits in the sample).
2. Turnover ignores the D1.7 exit zeroing, as `backtest.turnover` in Stages 1 to 5.
3. The crash-month summaries use the discovery crash months; the month table also lists the episode months, including 2020-03.
4. The SL-1.0 rows in `H7-SL-SR` and `H7-SL-ES` carry `sample` = `own (grid cell)`, so that `claim_verdict` does not read them twice.
5. Notebook 09's check 10 was made stage-aware as part of D6.14; its outputs are unchanged.
6. VTM-EW (S1-037 to S1-039) is reproduced against Stage 1 on discovery only; its validation months are computed for the first time in Stage 6, with the Stage 1 code.
7. A currency may trade on a market holiday on which its price is observed (for example 2016-01-01). The D6.9 screen handles the extreme quotes; the effect on tradable variants is at most 2 bp a year. Kept.

#### D6.18 Stage 6 review decisions and Stage 6b (LOCKED; Claude proposed, Theo decided 2026-12-22)

- **No change to the Stage 6 design or results.** The gate item "trigger timing verified" is satisfied (notebook 11, check 4).
- **Stage 6b, a small revision run** (Theo: fix the known small problems now):
  - **(a) Text corrections:** the 2×2 reading (D6.15) in notebook 11 and `stage_6_summary.md`; the docstring of `signals.vix_daily_z`. No number changes.
  - **(b) Daily versions of the other four Stage 4 triggers** (D6.19). Theo asked for them after seeing the Stage 6 results, because only the VIX trigger had been tested at daily frequency.
  - **(c)** A descriptive table of trigger cuts by calendar year (D6.15, Rule B), so that the clustering can be read in the notebook.
- **Copper was discussed and not added.** Theo asked whether copper, which an earlier analysis had found informative, was missed. Claude's evaluation: copper's 1M return was tested in Stage 3 and Stage 5. It has no information about returns (smallest $q$ 0.56). For EM portfolio risk it is a lead in sample ($t$ −2.82, $p$ 0.005, rank 3 of 37) that does not survive BH ($q$ 0.14) or out of sample ($q$ 0.28), and LASSO never keeps it for risk. It was not a Stage 4 trigger, so a daily copper rule would need new choices (direction, transformation, threshold). Theo asked for the four Stage 4 triggers only.
- **Possible Stage 7 candidates (not a freeze, D4.14):**
  - **SL-1.0 in all three universes as one block** (S6-010 to S6-012), with EM stated in advance as the case with discovery support. Carrying EM alone would select a universe after seeing results, which the D5.15 rule (iii) excludes. Primary or secondary set is decided at the freeze.
  - **VTW-EW** (S6-004 to S6-006), secondary set: consistent direction in all six cells, mainstream mechanism, but no significant test and twice the turnover.
  - **Not candidates:** VIX-D (worse than its monthly version), the `-SC` diagnostics (not tradable), the SL grid cells (discovery-only grid). The D6.19 triggers are judged after Stage 6b.
- **The VIX-rebound pattern** (Rule B's half-size days are the baseline's best days) is recorded as a descriptive finding, found ex post, with two sources: rebounds after VIX spikes, and a 60-month window that makes modest VIX rises look large in calm periods. It does not become a rule; any rule built on it would fall under D5.15.

#### D6.19 Stage 6b: daily versions of the other four Stage 4 triggers (LOCKED; Theo asked, specification by Claude)

- **Rules.** The four Stage 4 month-end triggers other than VIX (D4.5, threshold 1, scale 0.5), with only their frequency changed, exactly as Rule B (D6.4):

  | Tag | Feature (D3.4) | Stress direction | Stage 4 counterpart (G10, EM, Combined) |
  |---|---|---|---|
  | `FXV-D` | JPM Global FX volatility (level) | high | S4-029 to S4-031 |
  | `EMBI-D` | EMBI Global spread (level) | high | S4-033 to S4-035 |
  | `FCI-D` | Bloomberg US Financial Conditions Index (level) | low | S4-037 to S4-039 |
  | `MDD-D` | MSCI World drawdown from its 252-weekday high (log points) | low | S4-041 to S4-043 |

  - At month-end $t$ the scale is the Stage 4 scale (from z24 at $t$).
  - On each weekday $d$ inside the month, $z_d = (x_d - m_t)/sd_t$, with $m_t$ and $sd_t$ the rolling 60-month mean and standard deviation of the month-end feature that define its z24 at $t$. For `MDD-D`, $x_d = \log X_d - \log \max(X \text{ over the 252 weekdays ending at } d)$ (at least 200 observations), the daily form of the notebook 05 definition.
  - Target 0.5 if $z_d$ is beyond 1 in the stress direction, otherwise 1; execution, costs, the spread screen and the engine as in D6.2 to D6.9. A missing $x_d$ gives no new decision.
- **Universes:** G10, EM, Combined. 12 variants, S6-031 to S6-042. No same-close diagnostics.
- **Labels.** `origin` = `grid` (not registered before the Stage 6 run); `mechanism` = `ex-ante` (the D4.5 mechanism, written before Stage 4), with the note that the daily versions were added after the Stage 6 results.
- **Tests.** As Rule B: against both monthly baselines, in their own families `H7X-SR-U`, `H7X-SR-V`, `H7X-ES-U`, `H7X-ES-V` (12 tests each per decision scenario), plus reference rows against each Stage 4 counterpart (family `none`). The D6.12 claim rule is applied and recorded with `hypothesis` = `H7X` (exploratory). **The H7 families, $q$ values and verdicts of D6.15 do not change.**
- **Expectation recorded in advance.** The Stage 4 versions had 44% to 100% false triggers (D4.15), and the daily VIX trigger was worse than its monthly version (D6.15). No improvement is expected.
- **Counts:** 12 new variants; running total 299.

### Stage 6b results and review (2026-12-22)

#### What was done

Stage 6b (commits `6b9f0db` to `eb8f521`, `outputs/stage_6b_summary.md`) applied D6.18 and D6.19:
- **(a) Text corrections:** the `signals.vix_daily_z` docstring (VIX closes before the FX snapshot; the function serves any daily level feature) and the 2×2 reading in notebook 11 and `stage_6_summary.md` (marked "corrected in Stage 6b, D6.18").
- **(b)** `signals.daily_drawdown` (append only) and the four daily triggers `FXV-D`, `EMBI-D`, `FCI-D`, `MDD-D` (S6-031 to S6-042) in notebook 11, Step 6b, with tests in the `H7X-...` families and exploratory verdicts.
- **(c)** `daily_rm_cuts_by_year.csv` and the figure `11_daily_triggers_extension.png`.
- 19 of 19 sanity checks pass. Every Stage 6 row, figure, family and verdict is byte-identical to its copy (`__v1_20261222`, `__v3_20261222`); every table only gained rows.

**Claude's review (2026-12-22).**
- Recomputed from the committed CSVs: all 48 discovery tests of the new variants against both baselines (largest gap $1.5 \times 10^{-15}$); the BH $q$ of all eight `H7X` family × scenario sets; the gross identity with the Stage 4 counterparts in every month without an intra-month trade (difference exactly 0); execution lags of the 456 new decisions (exactly one weekday); the `H7-` rows of `strategy_tests.csv` identical to the `__v3` copy.
- No bug and no look-ahead found.
- **Found in review:** (i) a rounding error by Claude in D6.15 (corrected there); (ii) two statements in Claude Code's draft of D6.20, edited below: the COVID gain of the daily FCI and MDD triggers is not a daily effect (their month-end versions do as well), and the stop-loss in EM is a second weak hint besides weekly EWMA vol targeting.

#### D6.20 Stage 6b results (LOCKED; drafted by Claude Code, edited by Claude, confirmed by Theo 2026-12-22)

- **Text corrections (D6.18)** applied; no number changed.
- **The four daily triggers (D6.19), S6-031 to S6-042, exploratory (`H7X`): 0 of 12 supported.**
  - Against the unscaled baseline the matched ES95 is worse in 11 of 12 (D2.1 0.5x) and 12 of 12 (D2.2 1x) cells (median −0.21 pp); the two lowest $q$ are both unfavourable (EMBI-D EM 0.079 / 0.055, FXV-D EM 0.079 / 0.073). The Sharpe difference is negative in all 12 cells (median −0.11 / −0.13).
  - Against the vol-targeted baseline: 8 of 12 ES95 differences favourable, smallest $q$ 0.61 / 0.62.
  - **Against their Stage 4 month-end versions** (reference rows): the Sharpe ratio is lower in all 12 discovery cells (−0.025 to −0.124; smallest $p$ 0.047, FCI-D EM under D2.2), and the matched tail does not improve (−0.004 to +0.0001). Turnover rises from 2.6 to 7.1 a year to 4.7 to 9.4.
  - The expectation recorded in advance (no improvement) holds.
- **Descriptive.**
  - Discovery false-trigger shares are 62% to 100%, and the half-size days are the baseline's best days (+2.4 to +24.2 bp a day, against −0.3 to +1.3 bp), as for VIX-D (D6.15).
  - Cuts cluster in 2016 (every trigger) and 2018 (FCI-D, MDD-D).
  - In validation the cuts precede losses more often, on 2 to 10 cuts per universe; seen after registration, descriptive only.
  - **COVID (matched, D2.1 0.5x):** FCI-D and MDD-D roughly halve the loss (G10 −3.7% / −3.9%, Combined −3.2% / −3.8%, against −7.1% and −6.5% unscaled). Their Stage 4 month-end versions do as well (FCI G10 −3.7%, MDD Combined −3.3%). The gain comes from the trigger already being on at the end of 2020-02, not from checking daily.
  - **2015-08:** MDD-D and FCI-D cut at or after the worst day and lose 1.1 to 1.5 pp more than the baseline.
- **H7.** The answer of D6.15 is unchanged: checking the macro triggers daily does not help either; it is worse than checking them at month-end, as for VIX. Within Stage 6 a faster reaction shows only two weak hints, each holding in part of the comparisons: weekly EWMA vol targeting (consistent but small and not significant against the vol-targeted baseline) and the stop-loss in EM (significant against the unscaled baseline only).
- **Counts.** 12 variants (running total 299); `strategy_tests.csv` +648 rows (4,905); `strategy_verdicts.csv` +12 rows (116).

#### D6.21 Stage 6b review decisions and the end of Stage 6 (LOCKED; Claude proposed, Theo decided 2026-12-22)

- **Stage 6 is complete** (with Stage 6b). No further revision. The gate item "trigger timing verified" is satisfied (notebook 11, checks 4 and 17); "Theo can explain whether the improvement, if any, survives costs and why" is deferred to the end-of-project review (D1.16).
- **D6.15 rounding:** corrected in D6.15 with a marked note (Claude's error); the reading does not change.
- **Repeated keys in `daily_rm_spread_screen.csv`** (three Stage 6b hits on days already screened in Stage 6): kept as they are; merging them would break the byte-identity of the Stage 6 rows for no change in any result.
- **Stage 7 candidates (not a freeze, D4.14):** none of S6-031 to S6-042. The list of D6.18 is unchanged: SL-1.0 in all three universes as one block (EM stated in advance), VTW-EW in the secondary set.
- **The validation pattern** of the daily triggers is recorded as descriptive only; any rule built on it would fall under D5.15.
- **Hedging overlay (D4.6): not pursued.** It was recorded as an optional extension after Stage 6. It needs returns and costs of non-FX instruments outside the D2.x cost model and a rolling hedge-ratio estimate, and it does not answer the project's question (which methods improve the carry strategy within FX). Recorded as considered and not done (Theo's principle: only what is necessary).

**Variants added to log (Stage 6 total):** 42 (S6-001 to S6-042); running total 299.

---

## Stage 7: Final evaluation and write-up

**Date:** design choices D7.1 to D7.13 proposed by Claude and agreed by Theo on 2026-12-23, before the Stage 7 prompt was written and before any evaluation-period computation. **This entry is the freeze of outline Section 5.5.** It is committed before Stage 7a runs; notebook 12 records the commit.
- Claude listed the open choices from `docs/handoff_notes.md`, filtered under Theo's two principles (the more mainstream choice with clearer logical support; only the research that is necessary), each with a default, a reason and a note on whether it is standard.
- Theo accepted every default, including the three optional ones: the risk-forecast replication is run (D7.5), W1 Combined is not in the secondary set (D7.4), and 2025-04 is added to the stress episodes (D7.10).
- Theo then accepted the eight details Claude listed before writing this entry (the DSR inputs, the EVAL-H3 specification, the stop after 7a, the CIP tenors and rates, no same-close diagnostics, unchanged bootstrap settings, the benchmark check, the 2022 window); they are recorded in D7.2 and D7.5 to D7.10.

### Decisions and reasons

#### D7.1 Scope: two questions and how each outcome is read (LOCKED)

- **Question A (strategies).** Do the few weak candidates left by Stages 4 to 6 (0 of 116 verdicts supported) still beat their baselines on 60 months that played no part in choosing them?
- **Question B (forecasts).** Does the project's only positive finding, that volatility is predictable (logic chain step 3: HAR beats the historical mean and the D1.6 forecast; ATM and VRP predict which currencies will be more volatile, D3.23), hold on the same months?
- **Data.** Evaluation period 2021-07 to 2026-06 (D0.1): 60 monthly returns, the first the July 2021 return formed at 2021-06-30 (D0.2, D1.12). Run once.
- **Power, recorded in advance.**
  - The standard error of an annualized Sharpe ratio over 60 months is about 0.45.
  - Scaled from discovery (standard error × $\sqrt{T_{disc}/60}$): R1 Combined's Sharpe difference against its baseline has a standard error of about 0.21 (discovery estimate +0.11). SL-1.0 EM's matched ES95 difference has a standard error of about 0.25 pp against the unscaled baseline and 0.4 pp against the vol-targeted baseline (discovery estimates +0.50 and +0.68 pp).
  - The evaluation can detect failure and overfitting; it cannot prove a small improvement. SL-1.0 EM is the only candidate with real power if its discovery effect is true (roughly an even chance before correction; less after BH, with both baselines required, and given the usual shrinkage of a selected effect).
- **Readings, recorded in advance.**
  - **A confirmed** for a candidate: the effect replicates on held-out data. It is reported with its interval as one test among few, not as proof.
  - **A not confirmed, same sign as discovery:** consistent with a small effect that 60 months cannot detect; no claim.
  - **A not confirmed, reversed sign:** the discovery (and validation) result was noise.
  - **B confirmed:** volatility predictability holds out of sample; step 3 of the logic chain ("volatility is predictable, crashes are not") is strengthened.
  - **B not confirmed:** the forecasting result was specific to 2007–2021; step 3 is qualified in the write-up.
- **Expectation, recorded in advance.** Question A: "not confirmed" for every candidate is the most likely outcome. Question B: the currency-level ATM and VRP tests (discovery $t$ 4.6 to 17.3) are expected to replicate, HAR against the historical mean probably as well.

#### D7.2 Run structure: Stage 7a and 7b, three notebooks (LOCKED; changes the outline)

- **Stage 7a, notebook `12_evaluation_checks.ipynb`:** the freeze record (D7.3 to D7.6 as tables, with the commit of this entry), the deflated Sharpe ratios (D7.7, pre-evaluation data only) and the evaluation-period data checks (D7.8). **No evaluation-period return of any currency, portfolio or strategy is computed.** Claude Code stops after Stage 7a, whatever the checks show.
- **Review between 7a and 7b.** Theo approves the class of every evaluation-period CIP episode (D0.12) and decides on anything else the checks flag. The decisions are recorded in the decision log before the Stage 7b prompt.
- **Stage 7b:** notebook `13_final_evaluation.ipynb` (the single evaluation run, D7.3 to D7.6, D7.9, D7.10) and notebook `14_summary.ipynb` (D7.12).
- **What changed and why.** The outline planned two notebooks (`12_final_evaluation`, `13_summary`). The D0.12 pre-commitment requires Theo's approval before any evaluation-period return is computed, so the run needs a stop point. A separate notebook keeps "each notebook does one thing" and makes the order checkable in the commit history. Decided before any evaluation-period computation.
- **Standard or not.** Claude's choice.

#### D7.3 Primary set (LOCKED)

| Candidate | IDs | Baselines (same universe, D1.2 $k$) | Claim (the rule of its stage) | Stated in advance |
|---|---|---|---|---|
| R1 Combined: carry-to-realized-risk ranking | S4-003 | unscaled Combined | H4 (D4.10): net Sharpe higher | weak prior (D4.17): positive in both periods under both cost models but $q$ 0.86 / 0.93; more negative skewness than the baseline (discovery −0.75 against −0.39) |
| SL-1.0: intra-month stop-loss, $c$ = 1, cut to 0.5 | S6-010 (G10), S6-011 (EM), S6-012 (Combined) | unscaled and vol-targeted | H7 (D6.12): ES95 at matched volatility better against both baselines, Sharpe point estimate not lower | one block of three universes (D5.15 (iii), D6.18). EM is the case with discovery support (ES95 against the unscaled baseline $q$ 0.005 / 0.020; against the vol-targeted baseline $q$ 0.104 / 0.105). G10 and Combined are expected not to be confirmed |

- **Baselines.** The unscaled and vol-targeted carry baselines (D1.2, D1.6; $\sigma^*$ the discovery value; cap 2) are run in all four universes (G10, EM, Combined, Options) and reported descriptively: gross, net under the three cost scenarios, break-even multiplier (D2.3), stress episodes (D7.10). Tests use only the baselines each candidate needs.
- **Specifications are frozen as run** in Stages 4 and 6 (the `src/` code and notebooks 08 and 11). Skewness and matched-vol ES are reported next to R1's Sharpe ratio (D4.17).
- **Not in the primary set: S3** (ATM portfolio vol targeting; D4.17 made it a candidate only for a direct test of the risk channel). The risk channel is tested where it worked, at the forecast level (D7.5); at the strategy level S3 had no Sharpe or tail gain (discovery net Sharpe −0.06 in G10, 0.11 in Options).
- **Four candidates, fewer than the outline's target of about five,** on purpose: fewer tests keep power after correction (outline 5.5).
- **Standard or not.** A small pre-registered confirmatory set is standard practice. The candidates follow D4.17, D6.18 and D6.21.

#### D7.4 Secondary set (LOCKED; interprets outline 5.5)

- **The rule.** Outline 5.5 defines the secondary set as "every other variant that passed validation". Read mechanically, the set is empty or degenerate:
  - no variant has the verdict "supported" or "discovery only" (116 verdict rows);
  - "net Sharpe difference against the unscaled baseline positive in discovery and validation under both decision cost models" passes 1 of 94 compared variants, R1 Combined, which is primary (computed in chat from `strategy_tests.csv`);
  - against the vol-targeted baseline the same filter passes 28 of 72, which reflects the weakness of that baseline (Stage 1 open issues) rather than the variants.
- **"Passed validation" is therefore read as: named as a candidate in a stage review before any evaluation data were seen** (D4.17, D5.15, D6.18, D6.21).
- **The set:**
  - **REV12** (S5-013 to S5-015; `grid`, `ex-post`): committed by D5.15 with its specification frozen; all three universes.
  - **VTW-EW** (S6-004 to S6-006): weekly EWMA vol targeting (D6.18); all three universes.
- **Not in the set:**
  - **W1 Combined** (S4-021): cost-dependent already in discovery (negative under D2.2 at 1x), so not an improvement under D2.10; and the same mechanism as R1 (a tilt towards low-volatility currencies), which is primary. Offered as an alternative and not chosen.
  - S3 (D7.3); the triggers, R3, the blends, VIX-D, the `-SC` diagnostics, the SL grid cells and S6-031 to S6-042 (D4.17, D5.15, D6.18, D6.21).
- **Labelling.** Every secondary result is labelled exploratory. Conclusions rest on the primary set (outline 5.5).
- **Standard or not.** The interpretation is Claude's, recorded openly here.

#### D7.5 Risk-forecast replication, family EVAL-H3 (LOCKED; not in the outline)

- **Portfolio level (4 tests):** HAR (D3.3, plain RV, D3.17) against the historical mean of log RV, for the four unscaled baselines.
  - HAR is re-estimated on an expanding window from the first training pair in 2007, with only the pairs realized by $t$, across the split (real time, as D3.8). The forecasts formed at 2021-06-30 to 2026-05-29 are evaluated against the realized log RV of 2021-07 to 2026-06.
  - Test: Clark-West, one-sided, Newey-West standard error with the D3.7 lag rule. Reported with $R^2_{OOS}$.
  - Reported, not tested: MSE and QLIKE of HAR against the D1.6 63-day forecast (the non-nested comparison of D3.23).
- **Currency level (6 tests):** Fama-MacBeth of next-month log RV on the signal plus the HAR terms, specification (a) of D3.6, for 1M ATM and 1M VRP, in G10, EM-options and Pooled.
  - Monthly cross-sections on the 60 evaluation months only; within-month, within-class z-scores clipped at ±3 (D3.6); at least 8 currencies a month; options on the FX source date with the D3.5 fallback; Newey-West on the coefficient series (D3.7).
  - Claim direction: positive coefficient. All six were positive in Stage 3 ($t$ 4.6 to 17.3).
- **Why.** Step 3 of the logic chain is the project's only positive finding and rests on 2007–2021 (D3.23). This block is also the direct test of the risk channel that D4.17 reserved for S3.
- **Standard or not.** All methods are the Stage 3 methods. Adding the block is Claude's proposal.

#### D7.6 Tests, families, claim rules and verdicts in the evaluation period (LOCKED)

- **Tests (D4.9, unchanged):** the Ledoit-Wolf studentized circular block bootstrap for Sharpe differences; the paired circular block bootstrap for differences of ES95 at matched volatility ($\lambda$ computed on the evaluation months, a reporting device); block length 6, 4,999 paths, seed 20261220; two-sided $p$-values; 90% intervals. REV12 is a stand-alone strategy, so its claim is tested with a Newey-West $t$ test of its mean net monthly return (Sharpe ratio above zero).
- **Families.** BH (primary, $q \le 0.05$; $q \le 0.10$ also reported) and Holm (robustness) within each family and each decision cost scenario: D2.1 at 0.5x and D2.2 at 1x; D2.1 at 1x is reported as the upper bound without $q$ (D2.10).

  | Family | Tests per scenario |
  |---|---|
  | `EVAL-PRIMARY` | 7: R1 Combined, Sharpe against the unscaled baseline; SL-1.0 × 3 universes × ES95 against the unscaled and against the vol-targeted baseline |
  | `EVAL-SECONDARY` | 9: REV12 × 3 universes, mean above zero; VTW-EW × 3 universes × ES95 against the unscaled and against the vol-targeted baseline |
  | `EVAL-H3` | 10, no cost scenario (D7.5) |

- **Reported outside the families** (family `none`): the Sharpe differences of SL-1.0 and VTW-EW against both baselines (needed for "Sharpe not lower", as D6.12); matched MDD differences with their intervals (D4.9); ES90 at matched volatility.
- **Evaluation verdict labels (new):**
  - **confirmed:** the claim holds in the evaluation period ($q \le 0.05$ in the stated direction, and the Sharpe point estimate not lower for ES claims, against every required baseline) under both D2.1 at 0.5x and D2.2 at 1x;
  - **cost-dependent:** it holds under one of the two decision cost models only;
  - **not confirmed:** otherwise.
  - There is no validation-sign condition: the evaluation period is the last block.
  - Every test also carries a **direction** label, "same sign as discovery" or "reversed", for the readings of D7.1.
- **ES95 stays the claim** although with 60 months it is the mean of the worst 3 months. The bootstrap interval reports that uncertainty; switching the claim to ES90 now would add a choice made after the discovery results. ES90 and matched MDD are reported as information.
- **Standard or not.** The tests are standard (D4.9). The family structure and the labels are Claude's.

#### D7.7 Deflated Sharpe ratio at the freeze (LOCKED; information only)

- Computed in notebook 12 from the committed pre-evaluation return tables, for the 10 primary and secondary series and, as reference rows, the unscaled and vol-targeted baselines of G10, EM and Combined.
- **Common months:** return months 2008-02 to 2021-06 (the latest first month among the candidates is REV12's, 2008-02), net under D2.1 at 0.5x (D2.10).
- **Inputs to `stats.deflated_sharpe_ratio`:**
  - $N$ = 299, the running total of `variant_log.csv`;
  - $V$ = the cross-sectional variance (ddof 1) of the monthly discovery net Sharpe ratios (D2.1 at 0.5x, own months) of every tradable Stage 4 to 6 variant: S4-001 to S4-192, S5-001 to S5-015 and the S6 variants without the 12 `-SC` diagnostics, 237 values. Stage 1 variants are left out because their logged metrics are gross.
- **Use: information, not a selection gate.** The candidates were chosen by documented reasoning. Expected in advance: every DSR below 0.5 (Stage 4's $SR_0$ was 0.136 monthly, about 0.47 annualized, against candidate net Sharpe ratios of at most 0.27). The write-up states it plainly: by DSR no candidate beats the expected best of 299 trials of noise; they are carried to test weak priors, not as established effects.
- **Standard or not.** The DSR is standard (Bailey and López de Prado 2014); the common start follows D4.17; the population of $V$ is Claude's choice.

#### D7.8 Evaluation-period data checks before any return (LOCKED; applies the D0.12 pre-commitment)

Run in Stage 7a on 2021-07 to 2026-06; look-back windows may read earlier dates, but pre-evaluation results are not changed.
- **FX availability and quotes:** coverage per series; month-end fallbacks and missing months (D0.6); crossed quotes (D0.8); the share of days with PX_LAST inside the bid-ask range.
- **Stale runs:** 5 or more identical PX_LAST values (`data.stale_runs`) on spot and on the 1M and 3M forward points, compared with the pre-evaluation shares.
- **Forward-point scale consistency:** implied 1M and 3M differentials at every evaluation month-end with the D0.7 scales; the notebook 01 level-break and joint-break screen; the 1M–3M correlation.
- **Jumps:** the D3.2 bad-print rule on daily spot. A hit on a month-end source date is a blocking item (as D3.2).
- **Zero spreads:** the D2.4 diagnosis with the same five categories and the 80% rule, on the evaluation days. A currency-component that fails is reported and decided by Theo before Stage 7b (as D2.7). For pre-evaluation days the Stage 2 verdicts stay in force.
- **CIP gap screen (D0.12):**
  - fixed thresholds: an episode is 3 or more consecutive months with $|d_m| > 1.5$ pp at 3M; re-entry needs $G'$ below 1.0 pp for 3 months; the normal level $c$ is the currency's median monthly gap over the evaluation period;
  - USD rate: USD SOFR OIS 3M (`USOSFRC`), and 1M (`USOSFRA`) for the 1M information rows;
  - local rate: the notebook 01 Step D rate where it runs through the whole evaluation period; otherwise the currency's OIS of the same tenor, for the whole evaluation period with no switch inside it: CAD CORRA OIS (CDOR stops in 2024-06), CHF SARON OIS (CHF LIBOR stops in 2021-12), GBP SONIA OIS (GBP LIBOR stops in 2024-03), JPY TONA OIS (JPY LIBOR stops in 2022-12);
  - where no substitute exists the currency is screened while its rate exists and is reported as "not screenable" after: PHP (PHIREF stops in 2023-06) at both tenors, IDR at 1M (JIBOR 1M stops in 2025-12). Such a currency stays in the universe, because the screen changes nothing without an approved class-A episode;
  - every episode gets a proposed class (A, B or C, as D0.12) with a cause. **Theo approves each class before any evaluation-period return is computed.** An approved class-A episode is excluded with the D0.12 treatment, and Stage 7b reports the excluded version as the main result plus a diagnostic version without the exclusion.
- **Options (inputs of EVAL-H3):** 1M ATM coverage at evaluation month-ends on the FX source dates (D3.5 fallback); stale runs in daily 1M ATM.
- **Availability only:** whether DBHVG10U and DBHVBUSI are still frozen and FXCTEM8 is live (D1.14); whether the 2016-09-21 composite spot-quote pattern continues (D2.9; median half-spreads, evaluation against validation); universe membership and valid-carry counts per month-end (`currency_metadata.csv`).
- **Standard or not.** The screens and thresholds are the LOCKED Stage 0 to 3 rules. The OIS substitutions and the "not screenable" handling are Claude's choices.

#### D7.9 How evaluation data enter the code (LOCKED)

- Only notebooks 12 and 13 call `load_processed(..., include_evaluation=True)`. Notebook 12 computes no return.
- **Rebuild, not rerun.** Notebook 13 rebuilds every baseline and candidate from the processed panels with the `src/` functions and the frozen specifications: the Stage 1 baselines; D2.1 and D2.2 costs with D2.4; R1; the Stage 5 momentum score for REV12; the Stage 6 engine with D6.8 and D6.9 for SL-1.0 and VTW-EW. Earlier notebooks are not rerun.
- **Regression check.** For every return month up to 2021-06, the rebuilt gross, cost and net returns must equal the committed tables (`net_returns_monthly.csv`, `strategy_returns_monthly.csv`, `momentum_returns_monthly.csv`, `daily_rm_returns_monthly.csv`) within $10^{-12}$. Any difference stops the run and is reported (for example a D3.2 or D6.9 decision on 2021-06-30 that can now see the next day).
- **Real-time estimators continue across the split** with no new fitting choice: the D1.6 63-day covariance, R1's 63-day RV, the EWMA ($\lambda$ 0.94), the D2.4 backward windows, MOM12's 12-month window, the HAR expanding window (D7.5). $\sigma^*$ stays the D1.6 discovery value of each universe; the cap stays 2.
- **Outputs go into new tables** (`evaluation_...`), not into `strategy_tests.csv`, `strategy_verdicts.csv`, `variant_log.csv` or `test_log.csv`:
  - `stats.replace_own_rows` assigns rows by ID prefix, so evaluation rows keyed by `S4-`, `S5-` or `S6-` IDs would be deleted by a later rerun of notebook 08, 09 or 11;
  - the pre-evaluation tables then stay byte-identical, which makes "nothing changed after the freeze" checkable.
- **No new variants.** Running a frozen variant on new data is not a new trial; `variant_log.csv` stays at 299 rows. The `S7-` prefix reserved in D6.14 is not used (this supersedes the housekeeping note in `docs/handoff_notes.md`).
- **`src/` additions are append only,** for example an evaluation-aware version of `data.assign_period` (the existing function raises an error for dates after 2021-06-30 and stays unchanged).
- **Standard or not.** Claude's choices.

#### D7.10 Stress episodes in the evaluation period (LOCKED; fixed before looking)

By realization month (D1.12, P1.12); native and at matched volatility (evaluation $\lambda$); descriptive only.
- **2022-01 to 2022-12:** the 2022 Fed hiking cycle and the war in Ukraine. The calendar year is used so that no market outcome (such as the date of the dollar peak) enters the window.
- **2024-08:** the yen carry unwind (2024-08-05).
- **2025-04:** the US tariff announcement (2025-04-02). Not in the outline; added by event date before any evaluation-period data were looked at.

#### D7.11 Deviations after unblinding (LOCKED)

- No parameter, threshold, universe, specification, claim or family changes after evaluation-period returns are seen.
- If a bug is found after the evaluation results are seen, it is fixed and both versions (before and after the fix) are reported, with the reason for the fix stated independently of the results.
- The decisions of the Stage 7a review (episode classes, any D2.4 failure) are data-validity decisions taken before any evaluation-period return, and are recorded before Stage 7b.
- **Standard or not.** Reporting deviations from a pre-registered plan is standard practice; the wording is Claude's.

#### D7.12 Summary and write-up (LOCKED)

- `14_summary.ipynb` reads committed outputs only and contains:
  - one table per hypothesis, H1 to H7: what was tested, the discovery and validation verdicts, and the evaluation result where Stage 7 tests it;
  - the project's logic chain (steps 1 to 7, `docs/handoff_notes.md`) updated with the evaluation results;
  - the evaluation-period baseline table (four universes: gross and net Sharpe ratios, break-even multiplier, stress episodes);
  - a few key figures.
- **README:** a findings section. Secondary results are labelled exploratory; conclusions rest on the primary set.
- **After Stage 7, in chat:** the final project summary, the resume update and the memorization sheet (outline Stage 7); then the end-of-project review (D1.16).

#### D7.13 Housekeeping (LOCKED)

- Before Stage 7 writes anything: notebooks 08, 09, 10 and 11, each rerun alone, must leave every output byte-identical.
- README: the status line still says that Stage 6b "awaits review"; it is updated.

#### D7.14 Stage 7a results and Theo's decisions (LOCKED, 2026-12-23; the Stage 7a review, before any evaluation-period return)

- **What was done.** Notebook 12 (commits `2e3399c` to `aa37564`; `outputs/stage_7a_summary.md`):
  - recorded the freeze (commit `d89066a`, 2026-12-23 19:46 UTC, D7.1 to D7.13) in `freeze_candidates.csv` and `freeze_families.csv`;
  - computed the deflated Sharpe ratios on 2008-02 to 2021-06 ($N$ = 299, $V$ = 0.002777, $SR_0$ = 0.1525 monthly = 0.528 annualized): every DSR below 0.5, the highest R1 Combined at 0.136, as expected in advance (D7.7);
  - ran the D7.8 checks on 2021-07 to 2026-06 without computing any evaluation-period return.
  - Notebooks 08 to 11 reran alone with every table and figure byte-identical (D7.13); the notebooks changed only in printed row counts, timings and metadata. The Stage 0 screen code moved to `src/data.py` (append only) and reproduces the Stage 0 and Stage 2 outputs (checks 5 to 7).
- **Results of the checks.**
  - FX, options and membership coverage complete: no strategy currency misses an evaluation month-end; all 21 options currencies have 1M ATM at all 60 month-ends; every universe member has a valid carry at every month-end.
  - No stale-run flag; no scale break in a strategy currency (one joint break in HKD 2025-05, an excluded currency, a real liquidity move); no D3.2 bad print from 2021-06-30 on.
  - Every D2.4 currency-component passes the 80% rule in the evaluation period (48 zero-spread days in 11 components, all with bid = ask = last).
  - D2.9 flags (information): COP spot 3.3x and COP 1M forward 2.0x, KRW spot 2.8x their validation half-spreads; the composite G10 spot pattern continues. DB benchmarks still frozen; FXCTEM8 live.
  - CIP gap screen: 10 episodes at 3M (TRY 6, COP 2, BRL 1, INR 1). The substitute rates of D7.8 cover the whole period; PHP is not screenable from 2023-07 (PHIREF stops), IDR 1M from 2026-01.
  - Sanity check 4 failed literally, with an identified cause (below).
- **Claude's independent review** (in chat, from the committed CSVs): the 10 candidate DSRs and $V$ recomputed exactly; the 10 episodes re-identified from `eval_cip_gap_monthly.csv` with the same start, end and length; the housekeeping diffs contain only printed counts and timings.
- **TRY: a structural break, recorded for the write-up.** TRY's 3M gap was about −1 pp before 2021-07 and through 2021-11, then rose to 15 to 60 pp from 2021-12 (peak 59.5 pp in 2023-04) and stayed there: from 2022 the offshore TRY market is persistently segmented from onshore TRLIBOR. The evaluation-period normal level $c$ (20.67 pp) is set by that regime, so the first TRY "episode" (2021-07 to 2022-02) is the old normal state flagged against the new level, not a dislocation.
- **Theo's decisions:**
  - **CIP classes: all 10 episodes class B** (keep, flag; no currency-month excluded):

    | Episode | Proposed by Claude Code | Theo's decision |
    |---|---|---|
    | BRL 2021-07 to 2021-11 | B | B |
    | COP 2022-12 to 2023-03 | B | B |
    | COP 2026-01 to 2026-03 | B | B |
    | INR 2026-03 to 2026-05 | B | B |
    | TRY 2021-07 to 2022-02 | B | B |
    | TRY 2022-04 to 2022-08 | B | B |
    | TRY 2022-11 to 2023-05 | B | B |
    | TRY 2024-01 to 2024-12 | B | B |
    | TRY 2025-04 to 2025-06 | C | **B** |
    | TRY 2025-09 to 2026-03 | B | B |

    - No episode meets class A: TRY spot and deliverable forwards trade in the same offshore market; BRL, COP and INR are NDFs that settle on the onshore fixing. From the standpoint of actual trading these are the quotes an offshore investor faces, so the carry is tradable carry.
    - TRY 2025-04 to 2025-06 is B rather than C because class C requires a dislocation in an integrated market, and TRY is segmented throughout the evaluation period. The treatment of B and C is the same.
    - With no class-A episode there is no exclusion and no diagnostic version (D0.12 reporting rule).
  - **No class-B robustness check (Theo chose option (a)).** D0.12 lists "robustness check" for class B, but Stages 0 and 1 kept the class-B episodes flagged without running one (Revision 2: "kept as proposed: flagged, not excluded"). Stage 7 follows the same practice. The alternative offered by Claude (a descriptive version of the baselines and the primary candidates without the class-B currency-months, motivated by TRY's 42 episode months) was not chosen.
  - **Sanity check 4 accepted as an explained failure.** The processed panel stores outright forwards only on days with a spot PX_LAST, so rebuilt points miss the days on which Bloomberg delivered points without a spot price; pre-evaluation stale-run shares differ by at most 0.0098 (PEN 1M), always on point series with fewer days. The evaluation screen covers every day on which an outright, and hence a return, can exist.
  - **COP year-end 2025 forward dislocation: no treatment, information only.** The 2025-12-31 month-end (source date 2025-12-30) has an implied 1M differential of 20.5 pp against 11.1 pp at 3M, in both tenors from 2025-12-23 to 2026-01-08: a year-end funding premium in a 1M contract spanning the turn, not a bad print or a scale change. No LOCKED rule applies, and creating one after seeing the data would be ad hoc (D7.11).
  - **D2.9 spread flags, the HKD joint break and PHP's unscreenable months: information only.** Evaluation costs use the quotes as delivered (D2.1, D2.2).
- **Clarification of the freeze.** The Date note of this entry lists "no same-close diagnostics" among the details Theo accepted before the freeze, but no D7.x states it. Stated here: Stage 7 runs the tradable versions of SL-1.0 and VTW-EW only; the `-SC` same-close diagnostics are not run (the one-day execution lag was measured in D6.15). The bootstrap settings unchanged from D4.9 are stated in D7.6.
- **Process note.** A development run of notebook 12 wrote its output files before the housekeeping commit, contrary to the literal order of [P7.2]; notebook 11's check 13 therefore counts 212 files instead of 192. No consequence: every existing table and figure is byte-identical and notebook 12 computes no return.
- **Consequence for Stage 7b.** Notebook 13 uses the series and families of `freeze_candidates.csv` and `freeze_families.csv` with no exclusion for CIP episodes. The D2.4 treatment (zero spreads treated as missing) applies to the 11 evaluation-period components that pass; the Stage 2 verdicts stay in force for pre-evaluation days.

#### D7.15 Stage 7b results: the single evaluation run and the project summary (LOCKED, 2026-12-26; Claude Code's proposal edited after Claude's review)

- **What was done.** Notebook 13 ran the design of D7.1 to D7.14 once on 2021-07 to 2026-06 (60 months); notebook 14 summarizes the project from committed outputs (`outputs/stage_7b_summary.md`).
  - Blind development with every input cut at 2021-06-30; pre-unblinding commit `a997718`; the run `1a9d1a6`, whose code differs from `a997718` only in `RUN_EVALUATION`.
  - Every pre-evaluation series was rebuilt and matches the committed tables (113 regression rows, 0 failures); sanity checks 9 of 9; no deviation under D7.11.
- **Post-run fix 1 (D7.11), commit `28c2dff`.** The `d7_1_reading` column of `evaluation_verdicts.csv` read "mixed signs" for every candidate because `reading_of` took the set of the dictionary's keys instead of its values. One line fixed and the notebook rerun; only that column changed. Run version: every reading "mixed signs". Corrected version: reversed for R1 Combined, REV12 (three universes) and VTW-EW G10; same sign for SL-1.0 EM and Combined; mixed for SL-1.0 G10 and VTW-EW EM and Combined. Sanity check 1 was split into two parts (run against pre-unblinding commit; current code against the run, fix lines only).
- **Claude's independent review** (in chat): the three commits compared cell by cell (switch only; then the one fix line and the sanity cell); every `EVAL-PRIMARY` and `EVAL-SECONDARY` test recomputed from `evaluation_returns_monthly.csv` with the `src/` functions and the cached bootstrap paths, under both decision scenarios (estimates, $p$ and BH $q$ identical); the `EVAL-H3` BH and Holm values recomputed from the $p$-values; the 18 evaluation Sharpe ratios recomputed.
- **Question A: 0 of 10 candidates confirmed** (D7.1: the outcome recorded as most likely).

  | Candidate | Verdict | Evaluation (D2.1 0.5x; D2.2 1x) | Reading |
  |---|---|---|---|
  | R1 Combined (primary) | not confirmed | Sharpe difference −0.001 (−0.018), 90% interval −0.29 to +0.29, $q$ 0.99 | **approximately zero** against +0.11 in discovery: the discovery result was noise |
  | SL-1.0 EM (primary) | not confirmed | matched ES95 +1.07 pp vs unscaled, +2.02 pp vs vol-targeted ($p$ 0.050 / 0.043; $q$ 0.15; D2.2 $q$ 0.24); Sharpe not lower (+0.13, +0.46) | same sign as discovery and larger; a small effect 60 months cannot establish; no claim |
  | SL-1.0 Combined (primary) | not confirmed | +0.34 / +0.95 pp, $q$ 0.55 / 0.15; Sharpe 0.09 below the unscaled baseline | same sign, not significant; no claim |
  | SL-1.0 G10 (primary) | not confirmed | +0.11 / +0.01 pp, negative under D2.2; Sharpe below both baselines | mixed: read as no effect |
  | REV12 × 3 (secondary, exploratory) | not confirmed | mean net return −0.37% to −0.56% a month (raw $p$ 0.015 to 0.060) | reversed: the ex-post pattern of D5.15 was noise |
  | VTW-EW × 3 (secondary, exploratory) | not confirmed | G10 reversed; EM and Combined mixed | no effect |

- **Question B: `EVAL-H3` confirmed in 9 of 10 tests, all 10 with the sign of Stage 3.**
  - HAR beats the historical mean of log RV in all four portfolios (Clark-West $t$ 2.8 to 4.9; $R^2_{OOS}$ 0.19 to 0.54) and has a lower MSE and QLIKE than the D1.6 forecast (reported).
  - ATM and VRP predict next-month currency volatility beyond HAR in G10 and EM-options; VRP also in Pooled. Pooled ATM is not confirmed ($t$ 0.49); both class-level ATM tests are.
  - **Reading (wording corrected by Claude's review):** the **volatility half** of logic-chain step 3 is confirmed on held-out data. The **crash half** ("crashes are not predictable") was not retested in Stage 7 (D7.5 contains no tail test) and rests on the pre-evaluation evidence (tail indicator 0 of 27, D3.23).
  - **Pooled ATM diagnostic:** the look after the run (EM's HAR slopes larger in the evaluation months, so the common slopes of the Pooled specification fit worse) was suggested by the evaluation data and is untested. It stays in `outputs/stage_7b_summary.md` and is not used as an explanation in the write-up (Theo, on Claude's recommendation). The write-up states the fact: Pooled ATM not confirmed, both class-level ATM tests confirmed.
- **Baselines in the evaluation period.**
  - Net Sharpe ratios under D2.1 at 0.5x: EM 1.16, Combined 1.11, Options 0.96, G10 0.21 (G10 break-even multiplier 0.72, with the D2.9 caveat). A much better five years for carry than discovery (best 0.18).
  - Over the whole sample 2007-02 to 2026-06 (233 months; descriptive, computed in chat from `net_returns_monthly.csv` and `evaluation_returns_monthly.csv`): unscaled net Sharpe 0.36 (Combined), 0.33 (EM), 0.27 (Options), 0.02 (G10), standard error about 0.23.
  - The 2022, 2024-08 and 2025-04 episodes were mild; the worst evaluation month of the EM and Combined baselines is 2021-11 (−6.3% and −3.8%).
  - EM correlation with FXCTEM8 fell from 0.66 to 0.26; the code reproduces the validation value, so the change is in the data. Information only.
- **DSR (D7.7):** every candidate below 0.14; no candidate beats the expected best of 299 trials of noise.
- **Project conclusion (wording corrected by Claude's review).** No signal improves FX carry net of costs out of sample, and no rule reliably reduces carry's tail losses either: **no alpha and no reliable risk control.** The one robust result is that volatility is predictable, and volatility is not carry's crash risk. The earlier summary phrase "risk control rather than alpha" is not supported and is not used.
- **Interpretations recorded** (`outputs/stage_7b_summary.md`, Section 6.2):
  - **ES95 tail count, a known property of the frozen metric.** `metrics.expected_shortfall` takes $\lceil (1-0.95)\,T \rceil$ months; because $1 - 0.95$ is slightly above 0.05 in floating point, this is 4 months when $T$ is a multiple of 20, while the tests (`stats.es95_rows`, $\lceil 0.05\,T \rceil$) take 3. Only the `es95` column of `evaluation_metrics.csv` is affected ($T$ = 60); no earlier table has such a $T$ with an ES column, and no test or verdict in any stage is affected. The frozen function is not changed; `evaluation_metrics.csv` reports `es95` (4 months) and `es95_worst3` (3 months, the D7.6 definition).
  - Mixed directions are read as no effect (D7.1 gives readings for same sign and reversed only).
  - The `EVAL-H3` BH family combines one-sided Clark-West and two-sided Fama-MacBeth $p$-values, as specified in D7.5 and D7.6.
  - The FXCTEM8 comparison is descriptive.
- **Wording corrections to the committed outputs** (Theo chose a text-only commit by Claude Code; no number, test, verdict or evaluation code changes): notebook 14 (logic-chain step 3 split into its volatility and crash halves; R1 described as approximately zero), the matching text in `summary_logic_chain.csv` and `summary_hypotheses.csv`, notebook 13's markdown, and README. `outputs/stage_7b_summary.md` stays as the record of the run, with an addendum pointing here.
- **Standard or not.** The tests are the frozen ones. Blind development with a single run and a git check is Claude Code's implementation of D7.11 (methods note "Blind development before a single run").

### Open issues / revisit later

- **Stage 7a review:** done (D7.14).
- **After Stage 7 (in chat):** `docs/handoff_notes.md` and `docs/discussion_log.md` updated; the final project summary, resume update and memorization sheet (outline Stage 7); the two gate items deferred since Stage 0 (D1.16, the end-of-project review).

**Variants added to log:** 0 (D7.9); running total 299.
