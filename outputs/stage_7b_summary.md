# Stage 7b summary: the single evaluation run (notebook 13) and the project summary (notebook 14)

Date: 2026-12-26. Prompt: "Stage 7b: the final evaluation (notebook 13) and the project summary (notebook 14)". Design: D7.1 to D7.13 (frozen in commit `d89066a`, 2026-12-23), with Theo's Stage 7a decisions in D7.14 (LOCKED; last change to `docs/decision_log.md`: `61cf10d11adae931b26fc0a00c812a380472b0c6`, 2026-12-26T14:08:54-06:00).

## 1. What was done, with commits

| Commit | Content | Prompt item |
|---|---|---|
| `157a79d` | Theo's D7.14 decisions recorded in notebook 12 (all ten CIP episodes class B; `theo_decision` filled); every other output byte-identical | [P7.17] |
| `7f028f6` | `src/` additions, append only: `backtest.from_first_position`, `effective_half_spreads_by_period`, `run_intra_month_variant`, `weekly_vol_targets`, `series_turnover_exposure`; `signals.stop_loss_target`; `stats.drop_singular_months`, `es_rows_at`, `es90_difference`, `evaluation_verdict`; `metrics.strategy_metric_row` | [P7.19] |
| `a997718` | **Pre-unblinding commit.** Notebook 13 with `RUN_EVALUATION = False` and its blind-mode outputs (`evaluation_regression_check.csv`) | [P7.18] |
| `1a9d1a6` | **The single run.** The only code change from `a997718` is the switch; all outputs | [P7.18] |
| `4fec795` | Notebook 13 result text and closing summary (markdown only; G10 D2.9 caveat added) | [P7.30] |
| `8ad888f` | Notebook 14 and its tables and figures | [P7.31] |
| `28c2dff` | **Post-run fix 1** (separate commit, Section 6.1) | [P7.18] |
| `ee9ee71` | Docs: data dictionary Sections 16 and 17, artifact registry, methods note "Blind development before a single run", README findings and status | [P7.32] |
| (this commit) | `outputs/stage_7b_summary.md` | [P7.32] |

Run times: the blind run took 35 s and the evaluation run 53 s; notebook 14 takes a few seconds.

**Blind development ([P7.18]).**
- The notebook was developed with every input cut at 2021-06-30.
- The evaluation steps were exercised on the validation window as a stand-in evaluation period, and that output was not saved. The stress-episode code was run with stand-in validation episodes, because the real episodes all fall after 2021-06.
- None of the evaluation-step code changed between that dry run and the run, apart from one cosmetic y-limit in `13_test_intervals.png`, which was set before the pre-unblinding commit.

## 2. Regression checks and sanity checks

**Regression checks** (`evaluation_regression_check.csv`, 113 rows, 0 failures; tolerance $10^{-12}$, metrics $10^{-10}$):

| Check | Largest difference |
|---|---|
| Currency panels: `carry_month_end`, `currency_returns_monthly` (with exits), `currency_returns_daily` | 0 |
| Baseline weights (8) | 1.4e-16 |
| Effective half-spreads against `half_spreads_daily` (42 Stage 2 components before 2021-07; the 11 D7.14 components from 2021-07) | 0 |
| Baseline gross, cost, net under 5 scenarios against `net_returns_monthly.csv` | 1.0e-16 |
| Candidate returns (including `cost_intra`) against `strategy_returns_monthly`, `momentum_returns_monthly`, `daily_rm_returns_monthly` | 1.0e-16 |
| R1 scale; SL-1.0 and VTW-EW decisions; VTW-EW month-start scales | 0; 2.2e-16; 4.4e-16 |
| Rebuilt discovery and validation metrics (336 rows) against `strategy_metrics`, `momentum_metrics`, `daily_rm_metrics` | 1.8e-15 |
| Discovery estimates for the direction labels (111 also in `strategy_tests.csv`) | 2.7e-16 |
| Stage 3: portfolio RV targets and HAR regressors; currency RV targets; 1M ATM and VRP; six Fama-MacBeth series; four Clark-West reference rows | 2.7e-15; 0; 0; 1.1e-16; 9.1e-13 |

**Sanity checks: 9 PASS, 0 FAIL** in the run, and again after post-run fix 1.
1. The run commit differs from the pre-unblinding commit only in the switch. After the fix, the check has two parts: (a) the run against the pre-unblinding commit, switch only; (b) the current code against the run, only the listed fix lines.
2. All regression checks pass.
3. Every test uses 60 identical months.
4. Family sizes are 7 / 9 / 10, and BH and Holm reproduce by hand.
5. The verdict reproduces by hand (SL-1.0 EM); there is one verdict per candidate.
6. `variant_log.csv` has 299 rows, the four shared tables are unchanged, and there is no `S7-`.
7. Returns run from 2021-07-30 to 2026-06-30, with no month counted twice.
8. There is no CIP membership exclusion: 240 universe × month counts equal `eval_check_membership.csv`.
9. The rebuilt discovery and validation metrics equal the committed ones.

Notebook 14 has 4 sanity checks, all PASS.

**Review points** (`docs/handoff_notes.md`, "Points to check when reviewing Stage 7"):
- The freeze was committed before the first evaluation computation: `d89066a`, then notebook 12, then D7.14 `61cf10d`, then `a997718`, then `1a9d1a6`.
- No parameter, threshold, universe or specification changed (D7.11).
- The data checks were run and approved first (D7.14). There is no class-A exclusion, so there is no diagnostic version to report.
- All 10 candidates and 8 baselines are reported, and the secondary set is labelled exploratory.
- Results are dated by realization, and the July 2021 return is the first evaluation return.
- The G10 quote-break caveat (D2.9) is next to every G10 cost statement.

## 3. Question A: verdicts, estimates, intervals, directions, readings

**All ten candidates: "not confirmed".** None is "cost-dependent".

Primary family `EVAL-PRIMARY`. Estimates are under D2.1 at 0.5x, with D2.2 at 1x in brackets. ES95 differences are in pp of monthly return at matched volatility; positive means a smaller tail loss.

| Candidate | vs | Estimate | 90% interval (D2.1 0.5x) | $q$ | Direction | D7.1 reading |
|---|---|---|---|---|---|---|
| R1 Combined, Sharpe diff. | unscaled | −0.001 (−0.018) | −0.29 to +0.29 | 0.99 (0.96) | reversed | discovery result was noise |
| SL-1.0 G10, ES95 | unscaled | +0.11 (−0.01) | −0.37 to +0.59 | 0.99 (0.96) | same (reversed) | mixed; read as no effect |
| SL-1.0 G10, ES95 | vol-targeted | +0.01 (−0.15) | −0.61 to +1.08 | 0.99 (0.96) | same (reversed) | |
| SL-1.0 EM, ES95 | unscaled | +1.07 (+0.93) | +0.003 to +1.57 | 0.15 (0.24) | same | small effect 60 months cannot detect; no claim |
| SL-1.0 EM, ES95 | vol-targeted | +2.02 (+1.84) | +0.07 to +3.08 | 0.15 (0.24) | same | |
| SL-1.0 Combined, ES95 | unscaled | +0.34 (+0.18) | −0.12 to +0.86 | 0.55 (0.96) | same | same reading; the Sharpe ratio is also lower than the unscaled baseline's (−0.09) |
| SL-1.0 Combined, ES95 | vol-targeted | +0.95 (+0.76) | −0.03 to +1.58 | 0.15 (0.31) | same | |

- **SL-1.0 EM** is the candidate D7.1 said had real power.
  - Its raw $p$-values are 0.050 and 0.043 (D2.2: 0.069 and 0.053).
  - Its estimates are about twice the discovery values (+0.50 and +0.68 pp).
  - Its Sharpe ratio is not lower than either baseline's: +0.13 and +0.46 (D2.1 0.5x); +0.07 and +0.44 (D2.2).
  - Its matched maximum drawdown is smaller: +0.65 and +3.45 pp, whereas in discovery it was larger.
  - After BH over seven tests, $q$ = 0.15.
- **R1** has a net Sharpe ratio of 1.11, the same as its baseline's 1.11. Its skewness is −0.27 against −0.31, and its matched ES95 is +0.32 pp ($p$ 0.28).

**Secondary family `EVAL-SECONDARY` (exploratory).**
- **REV12:** mean net monthly return −0.37% (G10), −0.56% (EM) and −0.51% (Combined). Raw $p$ is 0.060, 0.015 and 0.030 against zero; $q$ is 0.13 to 0.14. All are reversed, so the discovery pattern, found ex post (D5.15), was noise.
- **VTW-EW:**
  - G10 is reversed against both baselines (−0.30 and −0.65 pp).
  - EM is +0.22 pp and +1.10 pp ($q$ 0.62 and 0.13); the unscaled test reverses under D2.2, so the reading is mixed.
  - Combined is mixed (−0.04 and +0.48 pp).

This is the outcome D7.1 recorded as most likely.

## 4. Question B: EVAL-H3 (D7.5)

**Nine of ten tests confirmed** ($q \le 0.05$ in the stated direction). All ten have the same sign as Stage 3.

| Test | Evaluation | Stage 3 |
|---|---|---|
| HAR vs historical mean, G10 (Clark-West $t$; $R^2_{OOS}$) | 4.92; 0.54 | 4.48; 0.45 |
| HAR vs historical mean, EM | 2.81; 0.19 | 3.47; 0.12 |
| HAR vs historical mean, Combined | 2.87; 0.26 | 3.27; 0.07 |
| HAR vs historical mean, Options | 3.48; 0.35 | 2.83; 0.06 |
| FM ATM, G10 / EM-options / Pooled (coefficient, $t$) | 0.167 (5.37) / 0.073 (2.14, $q$ 0.036) / 0.013 (0.49, **not confirmed**) | $t$ 5.66 / 4.58 / 10.78 |
| FM VRP, G10 / EM-options / Pooled | 0.112 (4.56) / 0.105 (3.57) / 0.072 (3.46) | $t$ 6.20 / 7.53 / 17.30 |

HAR also has a lower MSE and QLIKE than the D1.6 63-day forecast in all four portfolios (reported, not tested).

Reading (D7.1): **B confirmed.** Step 3 of the logic chain ("volatility is predictable, crashes are not") is strengthened.

**Pooled ATM: a descriptive look after the run.** It was computed in a scratch script with the notebook's own code, not saved, and not part of the frozen design.
- The Pooled specification imposes common HAR slopes on G10 and EM plus an EM dummy (D3.6).
- In the evaluation months, EM's HAR slopes are larger than in discovery (`log_rv_m` 0.159 against 0.057).
- The Pooled ATM coefficient fades from 2022 on: yearly means 0.026, 0.019, −0.006, −0.034 and −0.045 for 2022 to 2026. It is negative in 28 of 60 months.
- The class-level tests, which estimate their own HAR slopes, both replicate.

## 5. The baselines in the evaluation period

| Baseline | Gross Sharpe | Net D2.1 0.5x | Net D2.2 1x | Net D2.1 1x | Break-even multiplier |
|---|---|---|---|---|---|
| G10 unscaled / vol-targeted | 0.67 / 0.69 | 0.21 / 0.23 | 0.57 / 0.56 | −0.25 / −0.24 | 0.72 / 0.74 |
| EM unscaled / vol-targeted | 1.52 / 1.17 | 1.16 / 0.83 | 1.31 / 0.95 | 0.80 / 0.50 | 2.12 / 1.76 |
| Combined unscaled / vol-targeted | 1.55 / 1.35 | 1.11 / 0.91 | 1.38 / 1.13 | 0.66 / 0.47 | 1.74 / 1.55 |
| Options unscaled / vol-targeted | 1.41 / 1.32 | 0.96 / 0.88 | 1.26 / 1.13 | 0.50 / 0.43 | 1.55 / 1.49 |

- **A much better period for carry than discovery.** The best discovery net Sharpe was 0.18. The standard error is about 0.45 per 60 months.
- **The vol-target scale.** It averages 1.61 in G10 and is capped at 2 in 13 of 60 months; in EM it averages 1.03.
- **G10 costs.** G10 does not survive the full quoted spread. Caveat (D2.9): G10 spot spreads stay at their post-2016-09-21 composite level (Stage 7a), so the G10 cost (4.7% a year at D2.1 1x) is likely overstated.
- **Stress episodes** (D7.10; native, net D2.1 0.5x, unscaled):

  | Episode | G10 | EM | Combined |
  |---|---|---|---|
  | 2022 | −3.1% | +12.7% | +10.3% |
  | 2024-08 | +0.0% | −4.6% | −3.1% |
  | 2025-04 | −2.8% | −0.2% | −2.2% |

- **FXCTEM8.** The EM unscaled baseline's correlation with FXCTEM8 is 0.26, against 0.66 in discovery and validation. On the validation window the same code reproduces Stage 1's 0.659, so the drop is in the data. FXCTEM8's own Sharpe ratio is 0.48. Information only.

## 6. Deviations under D7.11 and interpretations made

**Deviations under D7.11: none.** No parameter, threshold, universe, specification, claim or family was changed.

### 6.1 Post-run fix 1 (P7.18; commit `28c2dff`)

- **What was wrong.** In the run (`1a9d1a6`), the `d7_1_reading` column of `evaluation_verdicts.csv` said "A not confirmed, mixed signs" for every candidate. `reading_of` took `set(directions)` of a dictionary, which is its keys (the test names), instead of `set(directions.values())`, the direction labels.
- **The fix.** One line. The notebook was rerun: only that column changed. Every verdict, test, metric, figure and other table is byte-identical.
- **Both versions.**
  - Run version: every reading "mixed signs".
  - Corrected version:
    - reversed: R1 Combined, REV12 (all three), VTW-EW G10;
    - same sign: SL-1.0 EM, SL-1.0 Combined;
    - mixed: SL-1.0 G10, VTW-EW EM, VTW-EW Combined.
- **Sanity check 1.** It was restructured in the same commit, because a check that compares every code cell would see its own edit. It now has two parts: (a) the run commit against the pre-unblinding commit (switch only); (b) the current code against the run commit, excluding the sanity cell (only the listed fix lines). The sanity cell's own change is visible in `28c2dff`.

### 6.2 Interpretations (each the most conservative option)

1. **ES95 with 60 months.**
   - The frozen `metrics.expected_shortfall` takes $\lceil (1 - 0.95)\,T \rceil$ tail months. Because $1 - 0.95$ is slightly above 0.05 in floating point, this is 4 at $T$ = 60. The same happens for every $T$ that is a multiple of 20.
   - D7.6 says the worst 3 months, and the tests use `stats.es95_rows`, which takes 3.
   - The frozen function was not changed. `evaluation_metrics.csv` reports both `es95` (4 months) and `es95_worst3` (3 months). ES90 is 6 months under both definitions.
   - Earlier stages are not affected: no row of `strategy_metrics.csv`, `momentum_metrics.csv` or `daily_rm_metrics.csv` has a length that is a multiple of 20.
2. **Mixed directions.** D7.1 gives readings for "same sign" and "reversed" only. A candidate whose tests disagree in sign (SL-1.0 G10, VTW-EW EM and Combined) is read as no effect.
3. **EVAL-H3 family.** BH and Holm combine the one-sided Clark-West $p$-values with the two-sided Fama-MacBeth $p$-values, as the tests are specified in D7.5 and D7.6. "Confirmed" requires the stated (positive) direction.
4. **Direction labels.**
   - Strategy tests: the discovery estimates are recomputed from the rebuilt series. 111 of 165 are also in `strategy_tests.csv` (largest gap 2.7e-16). The other 54 are not stored there: ES90 39, ES95 3 (R1), MDD 3 (R1), REV12 mean 9.
   - EVAL-H3: compared with the Stage 3 reference rows. For the portfolio level that is the out-of-sample Clark-West mean for 2014-01 to 2021-06; for the currency level, the discovery Fama-MacBeth estimate.
5. **R1 family `none` rows.** R1 also gets matched ES95, MDD and ES90 tests (D4.17: report matched-vol ES and skewness next to its Sharpe ratio).
6. **Cost scenarios.** `d25_1x` (Stage 2) is not rebuilt, because it is not in the Stage 7 design. `d21_2x` is computed for the baselines only, for the break-even context.
7. **Pooled ATM diagnostic and FXCTEM8 comparison.** Both are descriptive and not part of the frozen design.
8. **Cosmetic.** The REV12 panel of `13_test_intervals.png` has overlapping tick labels. Cell 20 prints a harmless pandas `UserWarning` (rounding a date column). Neither was changed after the run, to keep the run's code intact.
9. **"Risk control rather than alpha."** Notebook 14 does not use this framing, because no candidate reliably reduced tail losses at matched volatility. The supported statement is "volatility is predictable, but volatility is not carry's crash risk".

## 7. Proposed decision-log text D7.15 (PROPOSED, for Theo to edit)

#### D7.15 Stage 7b results: the single evaluation run and the project summary (PROPOSED)

- **What was done.** Notebook 13 ran the D7.1 to D7.14 design once on 2021-07 to 2026-06 (60 months):
  - blind development with inputs cut at 2021-06-30; pre-unblinding commit `a997718`;
  - the run `1a9d1a6`, which differs from it only in the switch;
  - one documented post-run fix, `28c2dff`, to the D7.1 reading text; no verdict or number changed.

  Every pre-evaluation series was rebuilt and matches the committed tables (113 regression rows, 0 failures). There were 9 of 9 sanity checks, and no deviation under D7.11. Notebook 14 summarizes the project from committed outputs.
- **Question A: 0 of 10 candidates confirmed.**
  - R1 Combined: reversed (Sharpe difference −0.001, 90% interval −0.29 to +0.29); the discovery result was noise.
  - SL-1.0 EM: same sign and larger (ES95 +1.07 / +2.02 pp, $q$ 0.15 under D2.1 0.5x, 0.24 under D2.2 1x); no claim.
  - SL-1.0 Combined: same sign, not significant.
  - SL-1.0 G10: mixed, read as no effect.
  - REV12 (exploratory): reversed and negative.
  - VTW-EW (exploratory): not confirmed.
- **Question B: EVAL-H3 confirmed, 9 of 10.**
  - HAR beats the historical mean in all four portfolios ($t$ 2.8 to 4.9; $R^2_{OOS}$ 0.19 to 0.54).
  - ATM and VRP replicate in G10 and EM-options; Pooled ATM does not ($t$ 0.49).
  - Step 3 of the logic chain is strengthened.
- **Baselines.**
  - Net Sharpe ratios under D2.1 0.5x: 1.16 (EM), 1.11 (Combined), 0.96 (Options), 0.21 (G10).
  - G10 break-even multiplier 0.72, with the D2.9 caveat.
  - The 2022, 2024-08 and 2025-04 episodes were mild.
- **DSR (D7.7).** Every candidate DSR is below 0.14; no candidate beats the expected best of 299 noise trials.
- **Project conclusion.** No signal improves FX carry net of costs out of sample. Volatility is predictable, but volatility is not carry's crash risk.
- **Interpretations recorded** (Section 6.2 of `outputs/stage_7b_summary.md`):
  - ES95 reported with both 4-month (frozen metric) and 3-month (D7.6) tails;
  - mixed directions read as no effect;
  - the EVAL-H3 BH family mixes one- and two-sided $p$-values as specified;
  - the Pooled ATM and FXCTEM8 looks are descriptive.
- **Standard or not.** The tests are the frozen ones. Blind development with a single run and a git check is Claude's implementation of D7.11 (methods note "Blind development before a single run").

## 8. Items for Theo

1. **Review and lock D7.15** (Section 7), including the post-run fix 1 record.
2. **The ES95 tail count** (Section 6.2, item 1). Should the floating-point effect on `metrics.expected_shortfall` be recorded in the decision log as a known property of the reported ES95 metric? It affects only the Stage 7 metric column (60 months), and no test or verdict in any stage.
3. **The Pooled ATM result** (Section 4). It is reported as not confirmed. Do you want the descriptive diagnostic added to the write-up as a footnote, or left in this summary only?
4. **After Stage 7** (handoff notes): the final project summary, resume update and memorization sheet in chat, and the end-of-project review (D1.16).

## Addendum: wording corrections (D7.15)

After Claude's review, D7.15 (LOCKED) corrected three statements. They were applied in a text-only commit, "Stage 7b wording corrections after review (D7.15): step 3 split, R1 approximately zero, no-alpha-no-risk-control conclusion" ([P7.33] to [P7.37]). The sections above are left as the record of the run and are not edited.

**The three corrections.**
1. **Logic-chain step 3, split into two halves.** The volatility half is confirmed on held-out data (`EVAL-H3`, 9 of 10). The crash half was not retested in Stage 7, because D7.5 has no tail test. It rests on the pre-evaluation evidence (tail indicator 0 of 27, D3.23). "Step 3 is strengthened" (Sections 4 and 7 above) is superseded by this split.
2. **R1 Combined is described in prose as approximately zero** (−0.001; −0.018 under D2.2; discovery +0.11): the discovery result was noise. The mechanical label `reversed` stays in `evaluation_tests.csv`, `evaluation_verdicts.csv` and the markdown tables, with a note that the estimate is −0.001.
3. **The project conclusion is "no alpha and no reliable risk control."** No signal improves FX carry net of costs out of sample, and no rule reliably reduces carry's tail losses either. The one robust result is that volatility is predictable, and volatility is not carry's crash risk.

The Pooled ATM diagnostic (Section 4 above) is not used as an explanation in the write-up. Where it is mentioned, the write-up states the fact only (Pooled ATM not confirmed, both class-level ATM tests confirmed) and labels the diagnostic as post hoc, untested and not part of the design.

**Where the text changed.**
- **Notebook 13, markdown only.**
  - Cell 26: note on R1's `reversed` label.
  - Cell 31: R1 reading.
  - Cell 39: step 3 split; Pooled ATM reduced to the fact plus a pointer here.
  - Cell 49: R1, Pooled ATM, step 3, and the post-run-fix and interpretation bullets.
  - No code cell or output changed, and the notebook was not rerun.
- **Notebook 14.**
  - Cell 6: the step 2, 3, 4 and 7 strings of the logic-chain table.
  - Cell 4: the H3 bullet.
  - Cell 7: the step 3 reading.
  - Cell 22: the closing summary.
  - The notebook was rerun. Only text cells of `summary_logic_chain.csv` changed; `summary_hypotheses.csv`, `summary_totals.csv` and the four `14_*` figures are byte-identical.
- **README, Findings:** the opening sentence, the R1 bullet, the volatility-forecasting bullets and "Overall".
