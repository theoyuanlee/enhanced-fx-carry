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
- *Theo can state from memory the number of currencies, G10 and EM lists, option coverage, macro series, frequencies, sample start and end:* **deferred by Theo** (2026-12-18). To be completed as a short quiz in chat before the Stage 1 review. The facts are in `outputs/stage_0_summary.md`, Section 2. Workflow step 3 (Theo explains the notebooks in his own words) is also deferred to the same point.

**Variants added to log:** 0 (running total 0).

---

## Stage 1: Baselines

**Date:** design choices agreed by Theo on 2026-12-18 (D1.1 to D1.11) and 2026-12-19 (D1.12), before the Stage 1 prompt was written. Not yet run.

**What was done:** nothing yet. The entries below fix the baseline specification in advance, as `docs/outline.md` Section 8.2 requires ("baseline specification choices fixed before Stage 1 runs"). The Stage 1 prompt is written in a new chat and must implement these choices as written.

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

### Open issues / revisit later

- The housekeeping items and review points for the Stage 1 prompt are listed in `docs/handoff_notes.md`.

**Variants added to log:** none yet. The main baselines (4 universes × unscaled and vol-targeted) and the D1.8 checks are pre-registered here. The D1.3 k grid and the D1.6 EWMA alternative are grid exploration.
