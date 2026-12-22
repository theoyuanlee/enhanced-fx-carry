# Stage 5 summary: extensions (momentum, LASSO)

Stage 5 answers the two questions that Stages 1 to 4 left open (D5.1), under the LOCKED decisions D5.1 to D5.11. Nothing after 2021-06-30 was loaded, computed or plotted.

**Short answer.**
- **Question A (H6, notebook 09): can carry's crash risk be diversified by combining carry with currency momentum? Not supported.** All 12 H6 claims (6 Sharpe, 6 tail at matched volatility) are "not supported" under both decision cost models, and `h6_full` is False for every blend. The diversification exists: one-month momentum earns money in carry's crash months. But it is offset by losses in rebound months, weak standalone momentum returns and high turnover costs. This is the "not supported" reading recorded in advance in D5.1.
- **Question B (notebook 10): is the Stage 3 forecasting null an artefact of testing features one at a time? No.** LASSO and Elastic Net, using all 37 Stage 3 features at once, do not beat the control models out of sample:
  - risk: H3TS-LASSO, 8 tests, smallest BH $q$ 0.29;
  - returns: H2-LASSO, 8 tests, every $q$ 1.00;
  - no forecast passes the D5.10 rule, so no LASSO strategy was run or logged.

  This is the "null is robust" reading recorded in D5.1.

## 1. What was done

| Commit | Content |
|---|---|
| `3cb1028` | **Housekeeping ([P5.1]).** The notebook 08 comparison helpers (`es95_rows`, `mdd_rows`, `matched_lambda_rows`, `es_difference`, `mdd_difference`, `compare_strategies`, `bootstrap_paths_cache`) and the D4.10 verdict logic (`claim_verdict`) were moved to `src/stats.py` (append only). Notebook 08 imports them and was rerun; every output is byte-identical. |
| `7b3940a` | **`src/`, append only.**<br>• `signals.momentum_score`.<br>• A LASSO / Elastic Net section in `stats.py`: standardization with training statistics, Frisch-Waugh residualization, the $\lambda$ grid, the penalized path, forward-chaining folds, window forecasts (penalized, OLS, best single feature), the expanding-window driver, and the hand-written coordinate-descent solver.<br>• scikit-learn 1.9.0 and joblib 1.5.3 pinned. |
| `dadf45f` | **Notebook `09_momentum.ipynb`** (Question A) and its outputs: 7 tables, 2 figures, 2 local panels; 108 rows appended to `strategy_tests.csv`, 12 to `strategy_verdicts.csv` (new column `h6_full`), 12 to `variant_log.csv` (S5-001 to S5-012). The Stage 4 versions of the two strategy files are kept as `__v1_20261222`. |
| `d069993` | **Notebook `10_lasso_vol_forecast.ipynb`** (Question B) and its outputs: 5 tables, 2 figures, 44 rows in `test_log.csv`. |
| `0183982` | **Docs.**<br>• `methods_notes.md`: 11 new entries.<br>• `data_dictionary.md`: Section 13.<br>• `artifact_registry.md` and `README.md` updated. |
| this commit | This summary. |

**Run times.** Notebook 09 runs in under a minute. Notebook 10 takes about 20 minutes: about 17,000 regularization paths in 8 parallel worker processes, with `OMP_NUM_THREADS=1`.

## 2. Regression checks

| Check | Result |
|---|---|
| **Part H** ([P5.1]): notebook 08 rerun with the helpers imported from `src/` | PASS. `git diff --stat outputs/` was empty: every table and figure is byte-identical. |
| **Baselines** (notebook 09 check 7): the six carry baselines rebuilt with `strategy_net_returns` equal `net_returns_monthly.csv` | PASS. Maximum difference about 1e-16. |
| **Stage 4 rows** (notebook 09 check 10): every Stage 4 row of `strategy_tests.csv` and `strategy_verdicts.csv`, and the 242 earlier rows of `variant_log.csv`, unchanged | PASS. The `__v1_20261222` copies are byte-equal to the committed Stage 4 files. |
| **Test log** (notebook 10 check 10): the 2,196 rows of notebooks 06 and 07 (values and `test_id`) unchanged | PASS |
| **Notebook 09 checks** ([P5.24] 1 to 10 and 16) | 11 of 11 PASS: evaluation guard, pairing, momentum look-ahead (perturbing later returns leaves scores unchanged), MOM1 = last return, THB membership rule, B1 = 0.5 carry + 0.5 momentum (gross exposure ≤ 2), baselines, matched-vol factor and cost linearity, test properties and BH, earlier rows, family sizes. |
| **Notebook 10 checks** ([P5.24] 1, 2, 9 to 16) | 10 of 10 PASS. Forecasts are unchanged when every later target and feature is altered (check 11). Inner folds always validate on later rows (12). The hand-written solver equals scikit-learn to about $10^{-17}$, and the direct fit with zero penalty on the controls equals the Frisch-Waugh fit to about $10^{-13}$ (13). A very large $\lambda$ gives the control forecast (14). The first forecast date is explained (15). Family sizes are correct (16). |

## 3. Key numbers

### 3.1 Question A: momentum alone (net Sharpe, own months; D2.1 0.5x, with D2.2 1x in brackets)

| Variant | Discovery | Validation | se (disc.) | Turnover / yr (disc.) | Skew (disc.) |
|---|---|---|---|---|---|
| MOM1 G10 | 0.23 (0.18) | −1.00 (−1.07) | 0.30 | 30.2 | 0.17 |
| MOM1 EM | −0.15 (−0.26) | −1.01 (−1.11) | 0.30 | 33.2 | 0.36 |
| MOM1 Combined | −0.34 (−0.44) | −1.07 (−1.19) | 0.30 | 33.1 | 0.18 |
| MOM12 G10 | −0.42 (−0.35) | −0.87 (−0.70) | 0.31 | 9.4 | 0.48 |
| MOM12 EM | −0.75 (−0.67) | −0.40 (−0.33) | 0.31 | 10.5 | −0.31 |
| MOM12 Combined | −0.62 (−0.52) | −0.48 (−0.37) | 0.31 | 10.1 | −0.33 |
| Carry G10 (unscaled) | −0.01 (0.13) | −0.06 (0.18) | 0.30 | 2.4 | −0.92 |
| Carry EM (unscaled) | 0.11 (0.25) | −0.01 (0.22) | 0.30 | 6.7 | −0.15 |
| Carry Combined (unscaled) | 0.18 (0.31) | 0.09 (0.33) | 0.30 | 4.7 | −0.39 |

- **Gross discovery Sharpe of MOM1:** 0.37 (G10), 0.19 (EM), −0.04 (Combined). Costs remove most of it.
- **Is momentum carry in disguise? No.**
  - The score-carry Spearman correlation is 0.05 to 0.14.
  - Long-slot overlap is 36% to 40% in discovery, against about 30% at random; 22% to 37% of momentum slots are held in the opposite direction by carry.
  - MOM1 returns are negatively correlated with carry (−0.22 to −0.34 in discovery); MOM12 is near zero (−0.03 to −0.08).

### 3.2 Question A: the blends B1 against the unscaled carry baseline (discovery, identical months)

| Blend | ΔSharpe D2.1 0.5x ($p$, $q$) | ΔSharpe D2.2 1x ($p$, $q$) | ΔES95 matched D2.1 0.5x ($q$) | ΔES95 matched D2.2 1x ($q$) | Validation ΔSharpe (0.5x / 1x) |
|---|---|---|---|---|---|
| B1-MOM1 G10 | +0.26 (0.31, 0.61) | +0.13 (0.63, 0.63) | +0.005 (0.75) | +0.004 (0.86) | −0.51 / −0.77 |
| B1-MOM1 EM | −0.01 (0.98, 0.98) | −0.19 (0.48, 0.57) | +0.002 (0.83) | +0.001 (0.88) | −0.79 / −1.04 |
| B1-MOM1 Combined | −0.19 (0.51, 0.61) | −0.37 (0.22, 0.44) | +0.004 (0.75) | +0.003 (0.86) | −0.82 / −1.11 |
| B1-MOM12 G10 | −0.22 (0.47, 0.61) | −0.28 (0.38, 0.57) | −0.005 (0.75) | −0.005 (0.86) | −0.47 / −0.56 |
| B1-MOM12 EM | −0.44 (0.07, 0.39) | −0.51 (0.04, 0.25) | **−0.012 (0.044)** | **−0.012 (0.047)** | −0.15 / −0.27 |
| B1-MOM12 Combined | −0.36 (0.13, 0.39) | −0.41 (0.10, 0.30) | −0.005 (0.75) | −0.005 (0.86) | −0.23 / −0.30 |

- **H6-SR:** no $q \le 0.10$ (smallest 0.39 under D2.1 0.5x and 0.25 under D2.2 1x). The only positive difference (B1-MOM1 G10) is not significant and turns negative in validation.
- **H6-ES:** the only BH survivor is B1-MOM12 EM, and it is a **worse** tail at matched volatility (−1.2% a month, Holm $p$ 0.044 and 0.047). The three B1-MOM1 tails improve slightly (+0.15% to +0.46% a month), but not significantly.
- **Netting:** B1 gross exposure averages 1.40 (G10), 1.51 to 1.52 (EM) and 1.45 to 1.47 (Combined).

### 3.3 Question A: crash and rebound months (descriptive, D5.5; discovery, 14 crash months per universe, net D2.1 0.5x)

- **Crash months:** carry loses 4.8% (G10), 3.4% (EM) and 3.2% (Combined) a month on average. MOM1 earns +1.9%, +0.7% and +1.3%; MOM12 loses. B1-MOM1 halves the loss (−1.4%, −1.3%, −0.9%). Inside the crash months, MOM1 is strongly negatively correlated with carry (−0.67 to −0.86, 14 observations).
- **Rebound months** (carry above its discovery 90th percentile): carry earns +3.8%, +3.3% and +3.4%. MOM1 loses 1.0%, 0.6% and 1.3%; MOM12 loses about 0.8%.
- **D1.10 episodes:** MOM1 gains in the GFC and COVID episodes. These month sets are defined ex post on carry's own returns and are not trading rules.

### 3.4 Question B: out-of-sample forecasts (realizations 2014-01 to 2021-06; EM and Combined from 2014-02)

| Portfolio | Risk: $R^2_{OOS}$ LASSO / EN vs HAR (full) | Risk: CW $p$ (LASSO / EN) | Return: $R^2_{OOS}$ LASSO / EN vs carry spread | Return: vs historical mean (LASSO) |
|---|---|---|---|---|
| G10 | +0.23% / +0.21% | 0.056 / 0.073 | −0.33% / −0.34% | −1.68% |
| EM | −0.01% / −0.00% | 0.75 / 0.85 | 0.00% / 0.00% (identical every month) | −3.09% |
| Combined | −1.21% / −4.73% | 0.63 / 0.94 | −0.40% / −0.40% | −1.97% |
| Options | −0.09% / +0.14% | 0.26 / 0.29 | −0.80% / −0.81% | −3.36% |

- **Families.** H3TS-LASSO: no $p < 0.05$, smallest BH $q$ 0.29, no Holm survivor. H2-LASSO: every $q$ = 1.00. Against the historical mean, the smallest BH $q$ is 0.51.
- **Against the real-time best single feature** (reference, not nested):
  - risk: LASSO and Elastic Net are slightly better over the full window ($R^2_{OOS}$ −0.3% to +3.1%), better in the discovery part (+5.6% to +13.4%) and worse in validation (−1.0% to −10.2%);
  - returns: they are better in G10, Combined and Options (+4.8% to +19.0%), because the best single feature overfits.
- **Against S1's HAR:** the control model fitted from 2008-12 is not worse than S1 fitted from 2007 ($R^2_{OOS}$ +0.1% to +4.4%), so the later training start does not handicap LASSO.
- **Accuracy (risk).** The five models are within a few percent in MSE (G10 0.111 to 0.117). In G10 the best single feature has the lowest QLIKE (0.281 against 0.316) but the highest MSE.
- **Selection.** Cross-validation chooses a penalty at or near $\lambda_{\max}$ in most windows. No penalized feature is selected in 78% to 100% of out-of-sample windows, except Combined risk (55% LASSO, 37% Elastic Net). The most frequent selections are MSCI EM and commodity returns for Combined risk (MSCI EM 32% LASSO, 48% Elastic Net), the VRP level for Combined and Options returns (12% to 16%), and VIX for G10 returns (Elastic Net 13%).
  - The Stage 3 in-sample leads are picked often by the real-time best single-feature model: VRP level for G10 risk 48%, VIX for G10 returns 49%, EM ATM spread for EM returns 73%.
  - LASSO picks them rarely or never.
- **D5.10 condition:** 0 of 16 rows pass. The two G10 risk rows have $R^2_{OOS} > 0$ in both parts but $q$ = 0.29. No LASSO strategy was run, no variant logged, and the [P5.22] stop was not triggered.

## 4. Verdicts

**H6, per variant (D5.6; both decision cost models).**

| Variant | Sharpe claim | Tail claim | `h6_full` |
|---|---|---|---|
| S5-007 B1-MOM1 G10 | not supported | not supported | False |
| S5-008 B1-MOM1 EM | not supported | not supported | False |
| S5-009 B1-MOM1 Combined | not supported | not supported | False |
| S5-010 B1-MOM12 G10 | not supported | not supported | False |
| S5-011 B1-MOM12 EM | not supported | not supported | False |
| S5-012 B1-MOM12 Combined | not supported | not supported | False |

None is "cost-dependent": the two decision scenarios agree on every discovery condition.

**Question B in one paragraph.** Combining all 37 Stage 3 features with LASSO or Elastic Net does not improve on the control models. Under time-series cross-validation the models choose a penalty large enough to keep no feature in most months. When they do keep features, the out-of-sample forecasts do not improve and for Combined risk they get worse. No family has a BH survivor, and no forecast passes the D5.10 rule. The Stage 3 null for portfolio risk and returns is therefore not an artefact of one-at-a-time testing. The features that looked best in-sample in Stage 3 are picked often by a real-time one-feature search, but they do not survive cross-validation.

## 5. The logic chain

- **Stages 1 to 4.**
  - The carry premium is weak in this sample: net discovery Sharpe −0.01 to 0.18 under D2.1 0.5x.
  - Returns are not predictable from the signals (H1, H2).
  - Volatility is predictable from its own past (HAR), but crashes are not (H3 for tails, D4.15).
  - No ranking, scaling, weighting or trigger rule beats the baselines net of costs (H4, H5).
- **Stage 5.**
  - **Diversifying** carry crashes instead of timing them does not help: one-month momentum hedges crash months but gives the gain back in rebounds and in costs (Question A).
  - Combining the features with regularization does not uncover predictability that one-at-a-time tests missed (Question B).
- **Where this leaves the project.** Every route tested so far to improve carry, through selection, timing or combination, fails to beat the plain baselines net of costs. Stage 6 (H7) tests a different channel, not a variant of these: intra-month, daily de-risking triggers against monthly-only rebalancing (outline Section 5.3 and Stage 6) (corrected in Stage 5b, D5.15).

## 6. Status of [P5.1] to [P5.26]

| Item | Status |
|---|---|
| [P5.1] helpers to `src/` | Applied. Notebook 08 had no text saying the functions were defined locally, so its markdown was unchanged. `bootstrap_paths_cache` was added; the paths are identical. |
| [P5.2] momentum score | Applied. Dropped-score counts: membership rule first, then the $\lceil 2f/3 \rceil$ rule (no overlap), flagged. |
| [P5.3] momentum weights | Applied. |
| [P5.4] blend B1 | Applied. |
| [P5.5] returns, costs, metrics | Applied. `momentum_metrics.csv` also has `common` rows (from 2008-02), as `strategy_metrics.csv`. |
| [P5.6] momentum vs carry | Applied. |
| [P5.7] crash and rebound months | Applied. Rebound threshold: `tail_threshold` with quantile 0.90 on the same discovery months (pandas linear interpolation), "above" = strictly greater. Extra table `momentum_crash_summary.csv`. |
| [P5.8] D1.10 episodes | Applied. MOM12 covers the GFC (checked). |
| [P5.9] H6 tests and verdicts | Applied. `strategy_verdicts.csv` gained the column `h6_full`. |
| [P5.10] notebook 09 outputs | Applied. `__v1_20261222` copies kept. |
| [P5.11] variant log | Applied: S5-001 to S5-012. |
| [P5.12] LASSO data | Applied. 38 penalized features for risk and 40 for returns (see Section 7). EM and Combined lose the 2010-09-30 row (missing $\log RV^q$). |
| [P5.13] standardization and controls | Applied; the Frisch-Waugh equivalence is checked numerically (check 13). |
| [P5.14] cross-validation and models | Applied. `precompute=True` in `enet_path` (same coefficients, faster). 90 convergence warnings remain, all in inner-fold paths at small $\lambda$, none in a final refit; reported, not removed. |
| [P5.15] expanding window | Applied. First forecast 2013-12-31 for G10 and Options, 2014-01-31 for EM and Combined. |
| [P5.16] software and solver check | Applied (check 13). |
| [P5.17] benchmarks | Applied. |
| [P5.18] out-of-sample evaluation | Applied, with two interpretations (Section 7: numerical zeros, identical forecasts). |
| [P5.19] selection frequency | Applied (heatmap `10_selection_frequency.png`). |
| [P5.20] D5.10 condition | Applied: 0 of 16 pass. |
| [P5.21] conditional risk strategy | Not triggered (no risk forecast passes). Nothing run or logged. |
| [P5.22] return forecast stop | Not triggered. |
| [P5.23] notebook 10 outputs | Applied. |
| [P5.24] sanity checks | Applied: notebook 09 checks 1 to 10 and 16; notebook 10 checks 1, 2 and 9 to 16. All pass. |
| [P5.25] docs | Applied. |
| [P5.26] this summary | Applied. |

## 7. Issues, interpretations and conflicts

No conflict with `CLAUDE.md` or a LOCKED decision. Interpretations (each the most conservative option I could see):
1. **Penalized feature count.** D5.7 says every feature except the target's controls is penalized, "including the other target's control". That gives 38 penalized features for risk (the carry spread plus the 37) and 40 for returns (the three HAR terms plus the 37). The prompt's "37 penalized features" for selection frequency is read as the 37 Stage 3 features. The best single-feature candidates are exactly those 37. Selection frequency is reported for every penalized feature.
2. **EM and Combined start one month late.** Their 2010-09-30 row has no $\log RV^q$ (CNH's first month, too few daily returns; already documented in Stage 3). Their first forecast is 2014-01-31, and they are evaluated on 89 months from 2014-02, flagged `starts_late` (as D3.14). Check 15 was written to expect this.
3. **Numerical zeros.** 68 of the 525 stored penalized coefficients are residues of order $10^{-17}$ at $\lambda = \lambda_{\max}$, where every coefficient is zero by definition. The next-smallest is $6.7 \times 10^{-5}$. Coefficients with $|g| \le 10^{-12}$ are treated as zero; `n_selected`, `df` and `resid_var` are recounted in the notebook. The `src/` function is unchanged.
4. **Identical forecasts in the evaluation.** When no penalized feature is selected, the LASSO forecast is the control forecast by construction, but the two fits differ by floating-point noise (up to $1.9 \times 10^{-14}$). Without a fix, Clark-West on such near-identical series gives arbitrary $t$ statistics (an early run gave $t$ = 1.36 and, after a CSV round trip, 1.87 for the same EM return rows).
   - In the evaluation these forecasts are set equal to the control forecast; `lasso_forecasts.csv` keeps the raw values.
   - Where the model equals its benchmark in every month (EM returns, both models), Clark-West is undefined and $p = 1$ is recorded (`identical_to_benchmark`). These rows stay in the H2-LASSO family, so it keeps 8 tests.
5. **Convergence warnings** (see [P5.14] above). Raising `max_iter` further would change a committed `src/` constant and would not change any chosen model, so the warnings are reported instead.
6. **Rerun order.** Notebook 08 rewrites `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv` in full, and its check 13 expects 242 variant rows. After Stage 5, run notebooks 08, 09 and 10 in that order. Notebooks 09 and 10 each replace only their own rows.
7. **Test-log numbering.** `stats.write_test_log_rows` numbers the whole log `S3-nnnn`. It is kept unchanged (append-only rule); Stage 5 rows are identified by `notebook` and `family`.
8. **Clark-West for non-nested reference rows** (LASSO against the best single feature, control against S1) is reported for information only.
9. **The 2021-06-30 forecast row** is computed but never paired with an outcome (D0.2).

## 8. Variant and test counts

- **Variants.** 12 new (S5-001 to S5-012; all `pre-registered`, `ex-ante`; 6 momentum, 6 blends). No conditional LASSO variant (D5.10 not met). Running total **254** (Stage 1: 50, Stage 4: 192, Stage 5: 12).
- **Strategy tests** (`strategy_tests.csv`): 108 new rows, 2,988 in total.
  - Per decision scenario: H6-SR 6, H6-ES 6.
  - Also, per scenario: 6 matched-vol MDD rows (family `none`) and 18 validation point estimates.
  - The `d21_1x` rows are information only.
- **Regression tests** (`test_log.csv`): 44 new rows, 2,240 in total.
  - H3TS-LASSO 8 and H2-LASSO 8.
  - 28 reference rows (family `none`): 16 against the best single feature, 8 against the historical mean, 4 control against S1.
- **H5L families:** 0 tests.

## 9. Proposed decision-log text (PROPOSED, for Theo to edit)

> **Stage 5 results (PROPOSED).**
> - **D5.12 Question A (H6) result.** All 12 H6 claims are "not supported" under D2.1 at 0.5x and D2.2 at 1x; `h6_full` is False for every blend. H6-SR has no $q \le 0.10$ (minimum 0.39 / 0.25). The only H6-ES survivor is B1-MOM12 EM, and it is a worse tail at matched volatility (−0.012 a month, $q$ 0.044 / 0.047).
>   - Momentum alone is weak net of costs: MOM1 discovery net Sharpe 0.23, −0.15, −0.34 (G10, EM, Combined), about −1.0 in validation; MOM12 is negative everywhere. Turnover is 30 to 33 times a year (MOM1) and 9 to 10 (MOM12).
>   - Momentum is not carry in disguise (score-carry Spearman 0.05 to 0.14).
>   - MOM1 hedges carry's crash months (+0.7% to +1.9% a month while carry loses 3.2% to 4.8%) but loses in rebound months (−0.6% to −1.3%). This matches the "not supported" reading of D5.1: rebound losses and costs offset the diversification.
> - **D5.13 Question B result.** LASSO and Elastic Net do not beat the control models out of sample. H3TS-LASSO: smallest BH $q$ 0.29, $R^2_{OOS}$ −4.7% to +0.23%. H2-LASSO: every $q$ 1.00, $R^2_{OOS} \le 0$.
>   - Cross-validation keeps no feature in 78% to 100% of windows outside Combined risk.
>   - No forecast passes D5.10; no LASSO variant was run or logged. The Stage 3 null is robust to combining the features (D5.1, "B not supported").
> - **D5.14 Interpretations accepted** (from the Stage 5 summary, Section 7): 38 / 40 penalized features; EM and Combined evaluated from 2014-02 (`starts_late`); numerical zeros $|g| \le 10^{-12}$; identical forecasts set equal in the evaluation, with $p = 1$ where identical in every month; rerun order 08 → 09 → 10.
> - **D5.11 "Variants added to log":** 12 (S5-001 to S5-012); running total 254.

## 10. Items for Theo's judgment

1. **Interpretations 1 to 4 in Section 7** (penalized feature count, late start of EM and Combined, numerical zeros, identical forecasts). Recommendation: accept all four. Each makes the evaluation more conservative or only removes floating-point noise, and none changes a conclusion: no family has a survivor with or without them.
2. **Convergence warnings.** Recommendation: accept the report. None of the 90 warnings comes from a final refit, and none affects a chosen model.
3. **Stage 7 candidates.** Stage 5 adds none. B1-MOM1 G10 is the only blend with a positive discovery ΔSharpe, but it is not significant and turns negative in validation. Recommendation: do not add it to the Stage 7 primary set (D4.14 freeze unchanged).
4. **The single significant H6-ES result is negative** (B1-MOM12 EM). Recommendation: report it as found. It is not a reason to change the blend.
5. **Rerun order 08 → 09 → 10.** Recommendation: record it in the decision log or README (the README now states it). Alternatively, notebook 08 could later be changed to replace only its own rows, as 09 and 10 do. That would be a change to a Stage 4 notebook, so it is not done here.
