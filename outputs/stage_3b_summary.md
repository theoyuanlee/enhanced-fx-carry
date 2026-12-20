# Stage 3b summary: revision of Stage 3 (regressions)

Stage 3b revises Stage 3 under the decisions D3.13 to D3.22, which Theo recorded in the decision log in commit `949b95e`. It does not start Stage 4. `stage_3_summary.md` is kept unchanged as the record of Stage 3. Nothing after 2021-06-30 was loaded, computed or plotted. No strategy or cost was computed, and `variant_log.csv` still has 50 rows.

## 1. What was done

| Commit | Content |
|---|---|
| `917a8cd` | `src/`: `signals.tail_threshold` and `signals.tail_indicator` [P3.14]; `stats.read_test_log` and `stats.write_test_log_rows` [P3.15]. No existing function changed. The test-log columns no longer include `tier` or `bh_q_core_only` (D3.18). |
| `50795df` | Notebook 05: D3.17 text (plain RV is the primary portfolio target and HAR estimator; the two-day estimator is robustness), the figure relabelled, and a persistence table. Tiers removed (D3.18). New Step 4b with the absolute-return and tail targets (D3.19) and a regression check. |
| `bd808c0` | Notebook 06: hypotheses block [P3.18]; full model description [P3.19]; the H3-TS families on plain RV, with the two-day set as robustness (D3.17); full results table [P3.20]; Step 2b with the H3TS-ABS family and the tail terciles (D3.19) [P3.21]; Step 2c with the contemporaneous exposures (D3.20) [P3.22]; no core-only BH; test log written with `write_test_log_rows`. |
| `d6739fb` | Notebook 07: hypotheses block; Step 3b with the H3CS-ABS and H3CS-TAIL families (the tail as a linear probability model inside Fama-MacBeth), expanding-threshold and panel robustness (D3.19); rank and z-score carry slopes (D3.21); summary table rebuilt; test log via `write_test_log_rows`. |
| `c6c2f17` | Docs: methods notes (two-day entry revised; 4 new entries), data dictionary Section 11, artifact registry, README. |
| this commit | This summary. |

The Stage 3 versions of every overwritten result table are kept as `__v1_20261220` copies (status `reference`):
- `ts_insample_results`, `ts_oos_results`, `test_log`;
- `fm_results`, `panel_results`, `fm_reference_carry_slope`, `stage3_hypothesis_summary`.

## 2. Regression checks (all passed)

| Notebook | Check | Result |
|---|---|---|
| 05 | All 5 local panels identical to the files on disk (`DataFrame.equals`) | PASS |
| 05 | All 7 Stage 3 tables written by notebook 05 identical to the committed versions, apart from the dropped `tier` column | PASS |
| 06 | H2 in-sample and out-of-sample rows identical to Stage 3 | PASS |
| 06 | Two-day in-sample rows (including their $q$ within the set) and out-of-sample rows identical to the Stage 3 primary | PASS |
| 06 | New plain-RV primary rows identical to the Stage 3 "plain RV robustness" rows | PASS |
| 06 | The 397 notebook 07 test-log rows unchanged by rerunning notebook 06 alone | PASS |
| 07 | Every Stage 3 Fama-MacBeth row (including BH and Holm), panel row and raw carry-slope row unchanged | PASS |
| 07 | The 1,588 notebook 06 test-log rows unchanged by rerunning notebook 07 alone | PASS |
| 07 | `fm_coefficients_monthly.csv` and the two `07_*.png` figures unchanged byte for byte (git shows no change) | PASS |
| all | No Stage 1 or Stage 2 output changed (git); `variant_log.csv` has 50 rows | PASS |

Sanity checks: 13 of 13 in notebook 05, 11 of 11 in notebook 06, 13 of 13 in notebook 07.

## 3. The new summary table (D3.11) and the comparison with Stage 3

| Row | Hypothesis | Tests | $p<0.05$ | BH $q\le0.05$ | $q\le0.10$ | Holm | Median $\lvert t\rvert$ | Best test | Out of sample |
|---|---|---|---|---|---|---|---|---|---|
| primary | H1 returns, cross-section | 24 | 3 | 0 | 0 | 0 | 0.72 | Pooled carry × RR25, $t$ 2.73, $q$ 0.10 | — |
| primary | H2 returns, time series | 148 | 15 | 0 | 2 | 0 | 0.87 | G10 VIX, $t$ 3.54, $q$ 0.058 | 1 CW survivor (EM ATM spread, $q$ 0.017); median $R^2_{OOS}$ −0.018 |
| primary | H3-CS risk, log RV | 27 | 17 | 17 | 17 | 10 | 2.50 | Pooled VRP, $t$ 17.3 | — |
| primary | H3-TS risk, log **plain** RV | 148 | 26 | **0** | 0 | 0 | 1.06 | Combined ATM level, $t$ 3.33, $q$ 0.105 | 0 CW survivors; median $R^2_{OOS}$ −0.016; best 0.084 |
| secondary target | H3-CS, absolute return | 27 | 9 | **5** | 6 | 4 | 0.95 | Pooled ATM, $t$ 4.25, $q$ 0.0006 | — |
| secondary target | H3-CS, tail indicator (LPM) | 27 | 1 | 0 | 0 | 0 | 0.94 | Pooled carry × RR25, $t$ −2.19, $q$ 0.58 | — |
| secondary target | H3-TS, absolute return | 148 | 14 | 0 | 0 | 0 | 0.88 | EM AFD, $t$ 3.27, $q$ 0.105 | — |
| robustness | H3-TS, two-day RV (Stage 3 primary) | 148 | 44 | 23 | 26 | 2 | 1.34 | Combined ATM level, $t$ 4.76, $q$ 0.0003 | 0 CW survivors (9 at $q\le0.10$); median $R^2_{OOS}$ −0.013 |

Full table: `outputs/tables/stage3_hypothesis_summary.csv` (32 rows, with per-group and per-portfolio rows and column `row_type`).

**H3-TS: plain RV against two-day RV (the effect of D3.17).**
- In sample: from 23 survivors (two-day) to 0 (plain). On plain RV, all 23 Stage 3 survivors keep their sign and 20 still have $p<0.05$, but their $t$-statistics shrink (Combined ATM level from 4.76 to 3.33). Their $q$-values are now 0.105 to 0.39.
- Out of sample: there were no survivors in either version. The two-day set had 9 tests at $q\le0.10$; plain RV has none (smallest $q$ 0.226).
- The HAR control fits plain RV better: in-sample $R^2$ 0.39 to 0.46 against 0.31 to 0.45 for two-day.
  - Out of sample the HAR control beats the historical mean ($R^2_{OOS}$ 0.453 G10, 0.124 EM, 0.066 Combined, 0.062 Options; all Clark-West $p \le 0.0023$).
  - It also has lower MSE and QLIKE than the D1.6 forecast in all four portfolios.
- **Conclusion.** The portfolio-level time-series risk evidence of Stage 3 depended on the two-day target. The direction holds on plain RV, but no feature adds significantly to HAR after the BH correction. D3.17 was made after the Stage 3 results were seen, and it weakens the evidence.

**The new targets.**
- **H3CS-ABS: 5 survivors, all in Pooled** (ATM, RR25, BF25, VRP, and carry in spec (c)).
  - Size: one cross-sectional sd higher ATM goes with a 0.40 pp larger absolute monthly return, about 17% of the average 2.36%.
  - Signs agree with log RV in 22 of 27 specifications.
  - With currency fixed effects, ATM, BF25 and VRP stay significant (wild bootstrap $p$ 0.002 to 0.025); RR25 does not (0.155).
  - The currency-level risk finding thus extends, more weakly, from RV to the size of the move between two month-end prices.
- **H3CS-TAIL: 0 survivors;** 1 of 27 tests at $p<0.05$, about what chance gives. The expanding threshold gives the same picture (1 of 27).
  - Tail months cluster: 65 of 135 Pooled months have no event, and 19 of 21 currencies had a tail month in May 2012. The cross-section has little to work with.
  - The signals that predict currency volatility do not predict which currencies crash.
- **H3TS-ABS: 0 survivors;** 14 of 148 at $p<0.05$ (7.4 expected). The signs agree with plain RV in 113 of 148 tests.
- **Portfolio tail (descriptive).** The z24 regression samples start in 2009, so they contain only 9 to 11 of the 14 discovery tail months per portfolio. No feature separates tail months: the top-minus-bottom tercile difference in the tail rate is positive in only 38 of 148 cases (42 with the expanding threshold), and never as large as 20 pp. For volatility features it is mostly negative (EM, VIX: −13 pp).

**H1 and H2** are unchanged from Stage 3 (the regression check reproduces them exactly).

## 4. Tail-target event counts

Lower-10% events (discovery threshold, primary; expanding threshold in brackets, from 2009):

| Series | Discovery months | Events | Rate | Validation events |
|---|---|---|---|---|
| G10 currencies (member months) | 1,233 | 126 (85 of 1,017) | 10.2% | 11 of 324 (3.4%) |
| EM options currencies | 1,566 | 161 (117 of 1,278) | 10.3% | 36 of 432 (8.3%) |
| EM other currencies | 817 | 84 (59 of 673) | 10.3% | 20 of 215 (9.3%) |
| Each portfolio | 137 | 14 | 10.2% | G10 3, EM 3, Combined 5, Options 5 (of 36) |
| Portfolios, expanding threshold | 113 | G10 6, EM 10, Combined 7, Options 11 | 5% to 10% | as above |

- The expanding threshold gives fewer portfolio events in discovery: it starts in 2009 and rises after the 2008 crash months enter the history.
- The largest portfolio tail months: 2008-10 (G10 −12.4%, Combined −7.1%), 2020-03 (Options −7.7%), 2018-08 (EM −8.6%), 2011-09, 2015-01 (G10).
- Correlation of $|r_{t+1}|$ with $RV_{t+1}$: 0.60 for currencies (pooled), 0.43 (EM) to 0.65 (G10) for the portfolios.

## 5. Contemporaneous exposures (D3.20, descriptive)

Return in % per one-sd move over the same month, univariate, discovery (Newey-West $t$):

| Move | G10 | EM | Combined | Options |
|---|---|---|---|---|
| ΔVIX | −1.50 (−8.1) | −0.80 (−4.6) | −0.91 (−5.8) | −1.02 (−6.3) |
| ΔJPM global FX vol | −1.63 (−12.9) | −0.99 (−7.3) | −1.11 (−8.9) | −1.16 (−8.2) |
| ΔEMBI spread | −1.81 (−10.4) | −1.15 (−8.1) | −1.22 (−11.5) | −1.28 (−8.2) |
| MSCI World return | +1.72 (+7.7) | +0.86 (+4.7) | +0.96 (+5.5) | +1.09 (+6.3) |
| MSCI EM return | +1.82 (+10.6) | +1.17 (+8.3) | +1.21 (+9.7) | +1.31 (+8.6) |
| DXY return | −1.02 (−3.8) | −0.55 (−2.8) | −0.34 (−1.6) | −0.46 (−2.1) |
| $R^2$, best single / all six | 0.35 / 0.60 | 0.15 / 0.43 | 0.23 / 0.60 | 0.23 / 0.50 |

- All carry portfolios lose in months when risk rises and gain when equities rise. G10 carry has the largest exposure, even though its average return is the lowest.
- The signs hold in validation, except DXY, which turns positive for EM, Combined and Options.
- With all six variables, MSCI EM dominates and DXY turns positive (the variables are highly correlated).
- These are same-month exposures, not forecasts. Together with H2 and H3-TS they say that carry is exposed to risk shocks that these features do not predict.

## 6. Carry-slope diagnostic (D3.21)

| Universe | Raw | Rank | z-score (clip ±3) | EM raw without top-carry currency |
|---|---|---|---|---|
| G10 | 1.03 (s.e. 0.81) | 0.0007 ($t$ 0.41) | 0.0007 ($t$ 0.58) | — |
| EM | 0.005 (s.e. 0.33) | 0.0010 ($t$ 0.73) | 0.0007 ($t$ 0.78) | −0.03 (s.e. 0.37) |
| Combined | 0.22 (s.e. 0.30) | 0.0014 ($t$ 1.02) | 0.0008 ($t$ 0.98) | — |

- **Result.** The rank and z-score slopes are positive but not clearly positive in any universe, and removing each month's top-carry EM currency (BRL 56 months, TRY 53, INR 19) does not raise the EM slope.
- **Reading.** The near-zero raw-carry EM slope is **not** explained by the magnitudes of a few extreme-carry currencies alone. Within EM, neither the ordering nor the size of carry has a measurable cross-sectional link to next-month returns over 2007-2018.
- **Size.** The EM rank slope implies about 1.4% a year for a top-five-minus-bottom-five portfolio, against a gross 3.2% a year for the EM baseline, with a standard error larger than the estimate. So it is consistent in sign with the baseline but imprecise.
- D3.21 describes these rows as explaining why the EM slope is about 0. They do so only negatively: they rule out the magnitude explanation rather than confirm it (see Section 11).

## 7. Status of [P3.14] to [P3.22]

| Item | Content | Status |
|---|---|---|
| P3.14 | `tail_indicator`, `tail_threshold` (discovery, expanding with at least 24 months, threshold for $t+1$ from returns realized by $t$) | Applied. The expanding threshold is checked by hand (notebook 05, check 12); 2009-01-30 is correctly missing (23 months). |
| P3.15 | `write_test_log_rows`: replace one notebook's rows, renumber in a stable order | Applied. Both directions checked: notebook 06 check 9, notebook 07 check 9. |
| P3.16 | Absolute return targets (currency and portfolio) | Applied (notebook 05, Step 4b). |
| P3.17 | Tail indicator; currency thresholds use member months only; direction stated | Applied. Member months are those in the Combined universe at $t$ (see Section 8). |
| P3.18 | Hypotheses block in notebooks 06 and 07 | Applied. |
| P3.19 | Model description in notebook 06, Step 1 | Applied. |
| P3.20 | Full in-sample results table in notebook 06 | Applied, per family and portfolio; control models with estimates and $t$ side by side. |
| P3.21 | Notebook 06, Step 2b: H3TS-ABS, tail terciles, no out-of-sample step | Applied. |
| P3.22 | Notebook 06, Step 2c: exposure regressions | Applied. |

## 8. Issues and interpretations

1. **Membership for currency tail thresholds.** "In the universe at $t$" is read as membership of the Combined universe (G10 ∪ EM, D1.1) at the formation date. This is the widest strategy universe, and it is the same for every currency. The thresholds are reported per currency in `tail_thresholds.csv`.
2. **Tail LPM months without events.** These months give exactly zero slopes and are kept, as the prompt requires (65 of 135 months in Pooled). Dropping them would select months by outcome.
3. **Panel robustness of the new targets** covers specification (a) only, as the prompt specifies: 4 signals × 3 groups × 2 fixed-effect choices × 2 targets = 48 regressions.
4. **Rank and z-score carry use one class per universe.** In Combined, G10 and EM currencies are ranked together, as in the Combined carry sort. The prompt did not say whether to rank within class; one class matches what the baseline sorts on.
5. **Position of Step 3b in notebook 07.** It sits after Step 4 because it reuses the panel function defined there; this is stated in the notebook.
6. **Two-day rows in the families table.** The two-day robustness set is outside the families. For comparison with Stage 3, BH and Holm are computed within that set of 148 (`bh_q_within_set`), which reproduces the Stage 3 $q$-values exactly.
7. **Portfolio tail descriptives** start in 2009 (z24 features), so they miss the 2008 crash months. This is a property of the z24 sample, stated in notebook 06.
8. **Runtime issues (no effect on results).** The first run of notebook 07 failed on a pandas merge with multi-level columns; this was fixed. Two pandas-3 behaviours were then fixed before the final run: `stack()` keeps NaN, and `idxmax` on an all-NaN row raises.

## 9. Test count per family

| Family | Tests | Stage |
|---|---|---|
| H2-IS, H3TS-IS, H2-OOS, H3TS-OOS | 148 each | Stage 3 (H3-TS now on plain RV) |
| H3TS-ABS | 148 | Stage 3b |
| H1 | 24 | Stage 3 |
| H3CS-IS | 27 | Stage 3 |
| H3CS-ABS, H3CS-TAIL | 27 each | Stage 3b |
| **Tests in families** | **845** (Stage 3: 643) | |
| Outside the families (`none`: robustness, secondary, reference, two-day) | 848 (notebook 06) + 476 (notebook 07) = 1,324 | |
| **Rows in `test_log.csv`** | **2,169** (Stage 3: 1,589) | |

`variant_log.csv`: unchanged at 50.

## 10. Proposed decision-log text (PROPOSED, for Theo to edit)

> **D3.23 Stage 3b results (PROPOSED).**
> - H3-TS on plain RV (D3.17): 0 of 148 in-sample survivors (smallest $q$ 0.105) and 0 out of sample. The 23 Stage 3 two-day survivors keep their signs (20 at $p<0.05$) but none reaches $q\le0.10$. The portfolio-level time-series risk evidence is weak.
> - H3CS-ABS: 5 of 27 survive, all in Pooled (ATM, RR25, BF25, VRP, carry); ATM, BF25 and VRP survive currency fixed effects. H3CS-TAIL: 0 of 27. H3TS-ABS: 0 of 148.
> - Carry-slope diagnostic (D3.21): rank and z-score slopes are small and insignificant in G10, EM and Combined, and removing the top-carry EM currency does not raise the EM slope. The near-zero EM raw slope is not a magnitude artefact; carry did not measurably separate EM currencies by return in 2007-2018.
> - Contemporaneous exposures (D3.20): every carry portfolio has large negative same-month exposure to ΔVIX, ΔFX vol and ΔEMBI, and positive exposure to equity returns, largest in G10.
>
> **D3.24 Tail-threshold membership (PROPOSED).** Currency tail thresholds use the currency's discovery months in which it is a member of the Combined universe at the formation date.
>
> **D3.25 Carry-slope classes (PROPOSED).** Rank and z-score carry slopes use one class per universe (G10 and EM ranked together in Combined).

## 11. Items for Theo's judgment

1. **Stage 4 risk use.** The decision log already asks to pre-register cross-sectional risk allocation and time-series exposure scaling separately. Stage 3b strengthens the first and weakens the second:
   - currency-level implied vol predicts RV and the absolute return;
   - no portfolio-level feature survives on plain RV.

   Recommendation: pre-register one cross-sectional risk signal built from currency ATM vol (for example, a portfolio forecast from ATM-based currency vols and the covariance matrix). Treat portfolio-level timing features as exploratory (`grid`, `ex-post`) if they are tested at all.
2. **Crash protection claims.** No signal predicts the currency tail indicator, and the portfolio tail descriptives show nothing. Recommendation: any Stage 4 claim about crash protection should rest on realized drawdowns and expected shortfall of the strategies, not on Stage 3 predictability.
3. **D3.21 wording.** D3.21 says the diagnostic explains why the raw EM slope is about 0. The result rules out the magnitude explanation instead of confirming it. Recommendation: record the result as in D3.23 above, and note that the EM carry premium in this sample is weak in the cross-section, not only in the raw slope.
4. **The single H2-OOS survivor** (EM option ATM spread, $q$ 0.017) rests mostly on 2015 to 2018 ($R^2_{OOS}$ 0.173, against 0.013 in validation) and is not supported in sample. Recommendation: do not pre-register it as a Stage 4 strategy on this evidence alone.
5. **Two-day target.** Recommendation: keep reporting the two-day results only as the robustness row in the summary table, as now. No further use.
