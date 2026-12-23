# Stage 7a summary: freeze record, deflated Sharpe ratios and evaluation-period data checks

Stage 7a is the first part of Stage 7 (D7.2). It records the frozen design, computes the deflated Sharpe ratios on pre-evaluation data, and runs the LOCKED data checks of D7.8 on the evaluation period (2021-07-01 to 2026-06-30). **No evaluation-period return of any currency, portfolio or strategy was computed.** There is no excess return, no carry accrual on evaluation days, no portfolio or strategy return and no performance statistic. Notebook 12's check 2 scans every saved table for this.

Stage 7b (notebooks 13 and 14) has not started. It waits for Theo's decisions in Section 3.

## 1. What was done

| Commit | Content |
|---|---|
| `2e3399c` | Housekeeping ([P7.2], D7.13). Notebooks 08, 09, 10 and 11 rerun alone, in this order. Every table and figure is byte-identical. Run times: 62 s, 10 s, 1,456 s and 149 s. The notebooks change only in printed row counts, timings and execution metadata. README status paragraph; notebook-table rows for 12, 13 and 14. |
| `fe89a59` | `src/data.py`, append only ([P7.3]). The notebook 01 screen logic moved unchanged: `raw_points_from_outright`, `implied_differential_pp`, `level_breaks`, `joint_breaks`, `find_cip_episodes`, `cip_reentry_month`. New `assign_period_with_evaluation`; `assign_period` is unchanged and still raises for evaluation dates. Notebook 01 is not modified or rerun. |
| `96ae29e` | Notebook `12_evaluation_checks.ipynb` (runs in 37 s) with 17 tables and 3 figures. |
| `69a7d83` | Docs: data dictionary Section 15; methods note "Pre-registered hold-out evaluation"; artifact registry; README run note. |
| this commit | This summary. |

**Freeze ([P7.1]).** `git log -1 --format="%H %cI" -- docs/decision_log.md` gives `d89066a68db33dc02aac7693f65e67a8d3972e80`, dated 2026-12-23T13:46:28-06:00 (19:46 UTC). This commit contains D7.1 to D7.13. The working-tree decision log is identical to it, and notebook 12 ran after it (check 1).

**Evaluation data loaded.** Only `fx_daily`, `fx_month_end`, `options_daily`, `rates_daily` and the three benchmark columns of `macro_daily` were loaded, each through `load_processed(..., include_evaluation=True)`. No file in `data/raw/` or `data/interim/` was read (check 3). The shared tables `variant_log.csv` (299 rows), `strategy_tests.csv`, `strategy_verdicts.csv` and `test_log.csv` are unchanged (check 9).

## 2. Results of every check

### 2.1 Freeze record (Step 1, [P7.5])

- **Candidates.** `freeze_candidates.csv` lists 18 series:
  - primary: R1 Combined (S4-003) and SL-1.0 in G10, EM and Combined (S6-010 to S6-012);
  - secondary: REV12 (S5-013 to S5-015) and VTW-EW (S6-004 to S6-006);
  - baselines: unscaled S1-001 to S1-004 and vol-targeted S1-029 to S1-032.

  Every ID exists in `variant_log.csv` with the description of D7.3 or D7.4. REV12 is the only `grid` / `ex-post` series.
- **Families.** `freeze_families.csv`: EVAL-PRIMARY has 7 tests per decision scenario, EVAL-SECONDARY 9 and EVAL-H3 10 (D7.6).

### 2.2 Deflated Sharpe ratios (Step 2, [P7.6]; pre-evaluation data only)

- **Data.** 161 common months, from 2008-02-29 to 2021-06-30. Baselines that appear in more than one return table are identical (largest difference 1.0e-16 over 18 comparisons).
- **Trials.** $N$ = 299. $V$ = 0.002777, from the monthly discovery Sharpe ratios of 237 tradable variants (192 from Stage 4, 15 from Stage 5, 30 from Stage 6; the 12 `-SC` diagnostics left out). This gives $SR_0$ = 0.1525 monthly, or **0.528 annualized**.

| Series | Role | Annualized Sharpe | Skewness | DSR |
|---|---|---|---|---|
| R1 Combined (S4-003) | primary | 0.219 | −0.89 | **0.136** |
| SL-1.0 G10 / EM / Combined | primary | −0.050 / 0.032 / 0.138 | −0.41 / −0.34 / −0.17 | 0.017 / 0.035 / 0.078 |
| REV12 G10 / EM / Combined | secondary | 0.115 / 0.063 / −0.045 | −0.54 / 0.45 / 0.34 | 0.067 / 0.044 / 0.018 |
| VTW-EW G10 / EM / Combined | secondary | −0.092 / −0.117 / 0.095 | −0.57 / −0.48 / −0.34 | 0.011 / 0.009 / 0.058 |
| Unscaled baseline G10 / EM / Combined | reference | −0.025 / −0.005 / 0.114 | | 0.021 / 0.026 / 0.067 |
| Vol-targeted baseline G10 / EM / Combined | reference | −0.160 / −0.169 / 0.086 | | 0.005 / 0.004 / 0.055 |

Every DSR is below 0.5, as expected in advance. On pre-evaluation data no candidate comes near the Sharpe ratio the best of 299 skill-less trials would be expected to reach. This is information, not a gate (D7.7).

Check 8 confirms the inputs:
- the hand computation for S6-011 matches the function;
- the 192 Stage 4 values alone reproduce notebook 08's $V$ = 0.002304 and $SR_0$ = 0.1357 (with $N$ = 242).

### 2.3 FX availability and quotes (Step 3, [P7.7])

- **Coverage.** All 90 series (31 panel codes × SPOT, FWD_1M, FWD_3M) run to 2026-06-30, and none is flagged. The lowest coverage among strategy currencies is 91.95% of evaluation weekdays (IDR 1M and 3M forwards, INR 1M), caused by local holidays.
- **Month-ends.** No strategy currency misses any of the 60 evaluation month-ends for SPOT or FWD_1M. 60 currency-month-ends use a D0.6 fallback date:
  - COP and PHP: 8 each;
  - KRW: 7;
  - BRL and IDR: 6 each;
  - CLP, MYR and THB: 5 each;
  - INR: 4;
  - PEN: 3.
- **Reference codes.** CNY spot misses 1 month-end and PHP_PPN 3M misses 2; neither is used in any strategy.
- **Crossed quotes.** One day: 2021-09-03, BRL (spot and every forward tenor). The evaluation share is 0.0008, against 0.0011 (spot) and 0.0008 (forwards) before 2021-07.
- **PX_LAST against the spread.** PX_LAST is inside the bid-ask range on 99.99% to 100% of evaluation rows (pre-evaluation: 99.66% to 99.95%).

### 2.4 Stale runs (Step 4, [P7.8])

- **No flag.** No series meets the share rule (above 2× the pre-evaluation share and above 5%). No run reaches 20 observations.
- **Strategy currencies.** The median evaluation share of observations in runs of 5 or more is 0 for spot, 1M points and 3M points.
- **Series with any evaluation run:**
  - PEN 1M points: 8.66% of observations, against 17.17% before 2021-07; longest run 12 observations, 2021-09-30 to 2021-10-18;
  - PEN 3M points: 1.29%, against 16.37%;
  - ILS 3M: one run of 5;
  - PHP_PPN 3M (reference): two runs of 5.
- **Worked example.** EUR 1M on 2021-06-30 rebuilds to 7.52 points; KRW 1M on 2021-06-24 rebuilds to 0.20.

### 2.5 Forward-point scale consistency (Step 5, [P7.9])

- **Strategy currencies.** No level break or joint break in any of the 27 strategy currencies. The 1M–3M correlations are at least 0.895 (PHP). Median absolute 1M–3M gaps are at most 0.42 pp (COP).
- **One joint break: HKD 2025-05,** an excluded currency (D0.5).
  - The implied differential moves from −0.53 pp to −3.51 pp, stays there until 2025-07, and then reverses.
  - The factor is about 6, not 10 or more, and the move reverses. This is the mid-2025 HKD liquidity glut, not a quoting change.
- **Limit.** A break in 2026-05 or 2026-06 cannot be detected, because the rule needs two later months.

### 2.6 Bad prints (Step 6, [P7.10])

- **No hit.** No D3.2 hit on or after 2021-06-30, so none is on a source date or on 2021-06-30. There is no adjacent-hit case.
- **Cross-check.** The screen panel finds no hit from 2021-03 to 2021-06, matching `bad_prints.csv`.
- **Panel.** 38,691 currency-days. It was neither saved nor summarized; the hit table has only its header.

### 2.7 Spreads (Step 7, [P7.11])

- **Holidays.** The pinned `holidays` 0.111 covers every calendar in every year from 2021 to 2026.
- **D2.4 diagnosis.** 48 zero-spread days in 11 currency-components: ILS spot 23, CLP spot 7, KRW spot 6, and at most 2 for any other. Every one has bid = ask = last, so **every currency-component passes the 80% rule** (share 1.0). None needs Theo's decision.
- **Trade days.** Of the 1,620 currency-month-end source dates, 4 have a zero spot spread (CLP, IDR, ILS, KRW, one each). None has a missing or crossed quote, or zero or negative forward points.
- **D2.9 spread levels.** The median ratio of evaluation to validation half-spreads is 1.10 over 54 currency-components (range 0.60 to 3.30). Flagged:
  - COP spot: ratio 3.30 (1.69 → 5.58 bp);
  - COP 1M forward: ratio 2.02 (3.75 → 7.57 bp);
  - KRW spot: ratio 2.76 (0.89 → 2.45 bp).
- **Composite pattern.** G10 spot spreads stay at their post-2016-09-21 level, so the D2.9 composite pattern continues.

### 2.8 CIP gap screen (Step 8, [P7.12])

- **Rates.** Every D7.8 substitute covers the whole period (SOFR OIS for USD; CORRA, SARON, SONIA and TONA OIS for CAD, CHF, GBP and JPY). The only rates that stop are the expected ones:
  - PHIREF (PHP, both tenors) after 2023-06-30, so PHP is **not screenable** for 36 months (2023-07 to 2026-06);
  - JIBOR 1M (IDR) after 2025-12-31, so IDR's 1M information rows stop for 6 months.
- **Coverage.** 26 currencies are screened at 3M; IDR and MXN at 1M for information. SGD has no local rate and CNY has no forwards.
- **Episodes.** 10 at 3M; the proposed classes are in Section 3.2. No G10 currency has a month with $|d_m|$ above 0.8 pp.
- **Short excursions without an episode** (fewer than 3 consecutive months):
  - PLN, peak 3.2 pp in 2022-10;
  - THB, peak 2.0 pp;
  - HUF, ILS, CLP and CNH.
- **Worked example.** GBP 2022-10: $d_m$ = −0.22 pp.

### 2.9 Options inputs (Step 9, [P7.13])

- **Coverage.** All 21 options currencies have a 1M ATM vol on the FX source date at all 60 month-ends, with no fallback needed. The G10 (9), EM-options (12) and Pooled (21) cross-sections are complete in every month.
- **Stale runs.** None in the daily 1M ATM vols in the evaluation period.

### 2.10 Benchmarks and membership (Step 10, [P7.14])

- **Benchmarks.** DBHVG10U and DBHVBUSI are still frozen: one value on all 1,304 evaluation weekdays, with the last change on 2020-03-24. FXCTEM8 is live (1,304 distinct values).
- **Membership.** At every evaluation month-end, G10 has 9 members, EM 18, Combined 27 and Options 21. Every member has a valid carry, so no month is below $2k$.

### 2.11 Sanity checks ([P7.15])

| # | Check | Result |
|---|---|---|
| 1 | Freeze commit exists and is earlier than the run | PASS |
| 2 | No evaluation-period return, cost or performance column in any saved table; DSR inputs end 2021-06-30 | PASS |
| 3 | Loaded panels end ≤ 2026-06-30; `include_evaluation=True` only for the five panels | PASS |
| 4 | Rebuilt points reproduce the pre-evaluation forward rows of `stale_runs_fx.csv` | **FAIL (explained)**, see Section 4 |
| 5 | Scale screen reproduces notebook 01's joint breaks (KRW 2008-09, PEN 2012-05) and every level break | PASS |
| 6 | CIP procedure with the Stage 0 rates reproduces `cip_gap_monthly.csv` (4,817 currency-months, 0 difference at 3 decimals) and all 33 episodes | PASS |
| 7 | D2.4 diagnosis on pre-evaluation days reproduces `zero_spread_diagnosis.csv` (42 currency-components, difference 1.1e-16, same verdicts) | PASS |
| 8 | DSR worked example; the 192 Stage 4 values reproduce notebook 08's $V$ | PASS |
| 9 | Candidate IDs exist; the four shared tables are unchanged | PASS |

## 3. Items for Theo's decision (before notebook 13, D7.2)

### 3.1 Blocking items: none

- **Bad prints:** no D3.2 bad print on a month-end source date (no hit at all from 2021-06-30).
- **D2.4:** no currency-component fails the 80% rule.
- **Scales:** no joint scale break in a strategy currency.
- **Rates:** no missing or unusable rate apart from the stops that D7.8 anticipated (PHP from 2023-07 at both tenors; IDR 1M from 2026-01).

### 3.2 CIP episodes (`eval_cip_gap_episodes.csv`; `theo_decision` empty)

The re-entry month applies only if Theo approves class A (D0.12: $G'$ below 1.0 pp for 3 months). The causes are my reading of the data; where I could not identify a trigger, the cause says so.

| # | Currency | Episode | Months | Peak $\lvert d\rvert$ (pp) | Proposed class | Likely cause | Re-entry if class A |
|---|---|---|---|---|---|---|---|
| 1 | BRL | 2021-07 to 2021-11 | 5 | 2.72 (+) | B | Selic hiking cycle; the policy-rate proxy lags market rates. Continues the Stage 0 episode 2021-04 to 2021-06 (class B) | 2022-10-31 |
| 2 | COP | 2022-12 to 2023-03 | 4 | 2.31 (−) | B | end of the BanRep hiking cycle; NDF against the 90-day DTF deposit-rate proxy | 2024-01-31 |
| 3 | COP | 2026-01 to 2026-03 | 3 | 2.20 (+) | B | trigger not identified; starts with the year-end 2025 forward dislocation (Section 3.3); same NDF/DTF mechanism | not met by 2026-06 |
| 4 | INR | 2026-03 to 2026-05 | 3 | 2.91 (+) | B | trigger not identified; NDF-implied yield above onshore OIS, the sign of the Stage 0 INR episodes | not met by 2026-06 |
| 5 | TRY | 2021-07 to 2022-02 | 8 | 22.18 (−) | B | CBRT rate cuts and the lira crisis of 2021-11/12 | not met |
| 6 | TRY | 2022-04 to 2022-08 | 5 | 11.88 (+) | B | policy rate far below inflation; 2022 macroprudential lira measures | not met |
| 7 | TRY | 2022-11 to 2023-05 | 7 | 38.87 (+) | B | rate cuts to single digits before the 2023-05 elections | not met |
| 8 | TRY | 2024-01 to 2024-12 | 12 | 12.83 (+) | B | after the 2023-06 policy turn; offshore implied yields stay above TRLIBOR | not met |
| 9 | TRY | 2025-04 to 2025-06 | 3 | 9.33 (+) | C | political shock of 2025-03 and the emergency tightening that followed; a short dislocation on top of the TRY wedge | not met |
| 10 | TRY | 2025-09 to 2026-03 | 7 | 6.21 (−) | B | easing cycle from mid-2025 (likely) | not met |

**Why no class A is proposed.**
- **TRY:** spot and forwards are one offshore deliverable market, so carry and returns are internally consistent. The wedge is against onshore TRLIBOR, under the limits on Turkish banks' FX swaps with non-residents. Stage 0 classed the 2020 TRY episode B for the same reason.
- **BRL, COP and INR:** NDFs that settle on the onshore fixing.
- **THB:** no evaluation-period episode.

**What a class-A decision on TRY would mean.** The TRY gap is extreme throughout:
- normal level $c$ = 20.67 pp;
- $|d_m|$ > 1.5 pp in 47 of 60 months;
- $G'$ below 1.0 pp in only 4 months.

So the re-entry condition is never met after any TRY episode. A class-A decision on any TRY episode would exclude TRY from that episode to 2026-06.

### 3.3 Other flags (information; no LOCKED rule requires a decision)

1. **D2.9 spread levels.**
   - COP spot ratio 3.30 and COP 1M forward 2.02;
   - KRW spot 2.76.

   These moved from unusually tight validation spreads to levels closer to their EM peers. Evaluation costs for COP and KRW will therefore be higher than their validation costs suggest. No change is proposed; the D2.1 and D2.2 costs use the quotes as they are.
2. **COP year-end 2025 forward dislocation.**
   - The 2025-12-31 month-end (source date 2025-12-30, a fallback) has an implied 1M differential of 20.5 pp, against 11.1 pp at 3M.
   - Daily data show the dislocation in both tenors from 2025-12-23 to 2026-01-08 (1M up to 21.2 pp); by 2026-01-30 the 1M value is back at 6.6 pp.
   - It is not a single print (D3.2 screens spot only) and not a scale change. It enters COP's 2025-12 carry signal.
3. **HKD joint break 2025-05.** An excluded currency and a real liquidity move (Section 2.5); nothing depends on it.
4. **Check 4 limit.** The evaluation stale-run screen cannot see forward points on days without a spot PX_LAST (Section 4).
5. **PHP not screenable from 2023-07 (36 months).** As D7.8 anticipated. PHP stays in the universe, because the screen changes nothing without an approved class-A episode.

## 4. Issues and interpretations (each the most conservative option I could find)

1. **Check 4 is a literal failure with an identified cause.**
   - The pre-evaluation stale-run shares of the rebuilt points do not equal `stale_runs_fx.csv` everywhere (largest difference 0.0098, PSN1M).
   - Stage 0 screened the raw point tickers on every day they had a PX_LAST. The processed panel stores outright forwards, which exist only on days with a spot PX_LAST too, so the rebuilt points miss the days on which Bloomberg delivered points but no spot price.
   - On the 55 series whose rebuilt and raw days match (30 spot, 25 points), the shares are identical. The 35 series that differ are all point series with fewer days, never more.
   - I could not verify the reconstruction against the raw points directly, because Stage 7a may not read `data/raw/` or `data/interim/`.
   - The check prints "FAIL (explained)" and does not stop the notebook. The prompt gives no stop rule for it, and the evaluation screen covers exactly the days on which an outright, and hence a return, can exist. **Flagged for Theo.**
2. **Source of $V$.** The DSR's $V$ uses the stored annualized `sharpe` of the metric tables divided by $\sqrt{12}$, because the monthly return tables do not contain the Stage 4 grid cells. Each table contributes only its own variants (ID prefix), because `daily_rm_metrics.csv` also holds S4 reference rows. Check 8 shows that this reproduces notebook 08's printed $V$ exactly.
3. **"Not screenable" rule.** A currency-month is not screenable after the calendar month in which the local or USD rate has its last value. Four rates end on 2026-06-29, one weekday short (EUR001M, NIBOR, STIB, KRBO); they are treated as covering 2026-06. The normal level $c$ uses the screenable months only (24 for PHP).
4. **Bad-print panel.** It covers 2021-01-01 to 2026-06-30, as specified. The first test needs 42 non-filled changes, so there is no test before 2021-03; evaluation dates are unaffected. "On a source date" uses the SPOT and FWD_1M source dates; "member that day" uses `include_from` and `include_to`.
5. **Spread levels.** The medians include zero spreads as delivered (D2.9 describes quotes, not the cost inputs).
6. **Valid carry (Step 10).** Both month-end prices (mid, else PX_LAST) exist on the source date. The carry itself is not computed.
7. **Stale-run thresholds.** The flag of a run of 20 or more counts observations, as `data.stale_runs` does, not calendar weekdays.
8. **Episode classes.** These are my judgment, written after inspecting the episodes, in the style of Stage 0. Two causes (COP 2026, INR 2026) are not identified, and the cause of the last TRY episode is marked "likely".
9. **Housekeeping count in notebook 11.** Its check 13 now prints "212 tables and figures" instead of 192. My development run of notebook 12 had written its 20 output files before the housekeeping rerun, and check 13 counts every file in `outputs/`. They were untracked then; they are the committed notebook 12 outputs now, so 212 is the current count. No existing table or figure changed.
10. **The implied differentials** (Step 5 figure) are carry-signal levels at evaluation month-ends. [P7.9] asks for them, and they are not returns.

## 5. Proposed decision-log text (PROPOSED, for Theo to edit)

#### D7.14 Stage 7a results: freeze record, DSR and evaluation-period data checks (PROPOSED)

- **What was done.** Notebook 12 (commits `2e3399c` to `69a7d83`, `outputs/stage_7a_summary.md`):
  - recorded the freeze (commit `d89066a`, 2026-12-23 19:46 UTC, D7.1 to D7.13) in `freeze_candidates.csv` and `freeze_families.csv`;
  - computed the deflated Sharpe ratios on 2008-02 to 2021-06 ($N$ = 299, $V$ = 0.002777, $SR_0$ = 0.528 annualized; every DSR below 0.5, highest R1 Combined 0.136);
  - ran the D7.8 checks on 2021-07 to 2026-06 without computing any evaluation-period return.

  Notebooks 08 to 11 reran alone byte-identical (D7.13). The Stage 0 screen code moved to `src/data.py` (append only) and reproduces the Stage 0 and Stage 2 outputs (checks 5 to 7). Check 4 is a literal failure with an identified cause (rebuilt points need a spot price).
- **Results.**
  - Complete FX, options and membership coverage.
  - No stale-run flag; no scale break in a strategy currency; no bad print.
  - Every D2.4 component passes.
  - D2.9 flags COP (spot, 1M forward) and KRW spot.
  - CIP: 10 episodes at 3M (TRY 6, COP 2, BRL 1, INR 1), proposed 9 × B and 1 × C, no class A. PHP not screenable from 2023-07.
- **Theo's decisions on the CIP episodes** (to be filled in):

  | Episode | Proposed | Theo's decision |
  |---|---|---|
  | BRL 2021-07 to 2021-11 | B | |
  | COP 2022-12 to 2023-03 | B | |
  | COP 2026-01 to 2026-03 | B | |
  | INR 2026-03 to 2026-05 | B | |
  | TRY 2021-07 to 2022-02 | B | |
  | TRY 2022-04 to 2022-08 | B | |
  | TRY 2022-11 to 2023-05 | B | |
  | TRY 2024-01 to 2024-12 | B | |
  | TRY 2025-04 to 2025-06 | C | |
  | TRY 2025-09 to 2026-03 | B | |

- **Other items** (to be filled in): the check 4 limit, the COP year-end 2025 dislocation and the D2.9 flags (accept as information, or a stated treatment).
- **Consequence for Stage 7b.** Notebook 13 uses the frozen series and families of `freeze_candidates.csv` and `freeze_families.csv`, and applies the D0.12 treatment to any episode approved as class A (main result with the exclusion, diagnostic version without it). It applies the D2.4 treatment unchanged to the evaluation zero spreads.

## 6. Status of the prompt items

| Item | Status |
|---|---|
| [P7.1] | Done. Freeze committed (`d89066a`); notebook 12 prints and checks it |
| [P7.2] | Done. All four reruns byte-identical; README updated; committed first |
| [P7.3] | Done. Seven functions appended; checks 4 to 6 (check 4 with the explained difference) |
| [P7.4] | Done. Only the five panels with evaluation data, through one wrapper |
| [P7.5] to [P7.14] | Done, as in Section 2 |
| [P7.15] | Done. 8 PASS, check 4 FAIL (explained) |
| [P7.16] | Done. Closing summary, docs and this summary |

**Stop.** Notebook 13 has not been started. No evaluation-period return has been loaded or computed, and no candidate or baseline has been run on evaluation months.
