# Stage 3 summary: Regressions (return and risk predictability)

**Status: complete, waiting for Theo's review.** All sanity checks pass: notebook 05 10/10, notebook 06 8/8, notebook 07 10/10. None of the stop conditions was triggered:
- the bad-print checks passed;
- no date after 2021-06-30 appears anywhere;
- no input is missing;
- every LOCKED decision could be applied as written.

Run by Claude Code on 2026-12-20. Every panel was loaded through `load_processed()` with its default guard. Nothing after 2021-06-30 was loaded, computed or plotted, and the signals formed at 2021-06-30 are never paired with an outcome. Stage 3 forms no portfolio, computes no cost and adds no row to `variant_log.csv` (still 50). Stage 4 has not been started.

---

## 1. What was done

- **Part H (housekeeping).**
  - Notebook 04: the D2.10 reading is added (header, Steps 7, 8, 10 and the closing summary), with a new Step 7 table of Sharpe ratios under gross, D2.1 0.5x, D2.2 1x and D2.1 1x. The notebook was rerun; no Stage 2 table or figure changed (`git diff --stat` clean before, only notebook 04 after).
  - Methods note "Quoted versus effective spreads and the 0.5x convention", and D2.10 notes in two existing entries.
  - The D1.14 sentence in notebook 02 (markdown only, not rerun).
  - Registry rows.
- **Part A (`src/`, append only; no existing function changed).**
  - `data.neutralize_bad_prints`;
  - `metrics`: `realized_vol`, `two_day_realized_vol` (with `two_day_block_sums`, `two_day_sum_of_squares`), `downside_semivol`;
  - `signals`: `rolling_zscore`, `cross_sectional_zscore`, `cross_sectional_rank`, `options_at_source_date`, `trailing_realized_vol`, `variance_risk_premium`, `average_forward_discount`, `portfolio_option_aggregates`, `observed_portfolio_returns`, `har_regressors`, `portfolio_har_regressors`;
  - `stats`: `ols`, `newey_west_lag`, `newey_west_cov`, `newey_west_se`, `mean_with_newey_west`, `fama_macbeth`, `cluster_cov`, `two_way_cluster_se`, `wild_cluster_bootstrap_p`, `expanding_window_forecasts`, `oos_r2`, `clark_west`, `qlike`, `benjamini_hochberg_q`, `holm_adjusted_p`, `pair_predictors_with_targets`;
  - `statsmodels` (with `scipy` and `patsy`) pinned. It is used only in sanity checks.
- **Notebook `05_targets_and_features.ipynb`:**
  - the bad-print rule;
  - currency and portfolio RV targets (two-day estimator for portfolios) and HAR regressors;
  - currency option signals on the FX source date, and portfolio option aggregates;
  - 29 macro features with rolling z-scores;
  - 10 sanity checks.
- **Notebook `06_timeseries_regressions.ipynb`:**
  - H2 and H3 for the 4 unscaled baselines, 37 features each;
  - in-sample with Newey-West, out-of-sample with an expanding window and Clark-West;
  - BH and Holm in 4 families of 148;
  - 8 sanity checks.
- **Notebook `07_cross_sectional_regressions.ipynb`:**
  - H1 and H3-CS on the options universe (G10, EM-options, Pooled), Fama-MacBeth;
  - robustness: ranks, 3M, panel OLS with month FE and with month plus currency FE, two-way clustered s.e. and the wild cluster bootstrap;
  - secondary and reference regressions;
  - BH and Holm in 2 families; the D3.11 summary table;
  - 10 sanity checks.
- **Part E (docs):**
  - 14 methods-notes entries;
  - data dictionary Section 11;
  - artifact registry;
  - README (status line, notebook table, run order).

**Commits** (all on `main`):

| Commit | Content |
|---|---|
| `2ccce53` | Part H: notebook 04 D2.10 reading, 0.5x methods note, D1.14 correction, registry |
| `191ae64` | Part A: `src/` functions, `requirements.txt` |
| `221845c` | notebook 05 and its outputs; outline notebook list (P3.1); a `dropna` fix in three new signal functions (pandas 3 `stack` keeps NaN) |
| `808895a` | notebook 06 and its outputs |
| `8fa4ca3` | notebook 07 and its outputs |
| `347f4e7` | docs: methods notes, data dictionary Section 11, artifact registry, README |
| (this commit) | this summary |

## 2. Key numbers

**Samples.**
- In-sample means discovery realization months, 2007-02 to 2018-06. The time-series z-score features start around 2009-01 (113 to 114 months); the cross-sectional tests use 135 to 137 months.
- The out-of-sample window is 2014-01 to 2021-06 (90 months: 54 discovery-OOS, 36 validation).
- Validation enters only the out-of-sample window and the descriptive Fama-MacBeth means.

### 2.1 The summary table (D3.11; `stage3_hypothesis_summary.csv`)

| Hypothesis | Tests | $p<0.05$ (chance) | BH $q\le0.05$ | BH $q\le0.10$ | Holm | Median $\lvert t\rvert$ | Best test ($t$, $q$) | Out of sample |
|---|---|---|---|---|---|---|---|---|
| **H1** returns, cross-section | 24 | 3 (1.2) | **0** | 0 | 0 | 0.72 | Pooled carry × RR25 (2.73, 0.10) | — |
| **H2** returns, time series | 148 | 15 (7.4) | **0** | 2 | 0 | 0.87 | G10 VIX (3.54, 0.058) | CW survivors 1 of 148 (EM option ATM spread, $q$ = 0.017); median $R^2_{OOS}$ −0.018 (disc −0.028, val −0.008); best 0.072 |
| **H3-CS** risk, cross-section | 27 | 17 (1.35) | **17** | 17 | 10 | 2.50 | Pooled VRP (17.3, < 0.0001) | — |
| **H3-TS** risk, time series | 148 | 44 (7.4) | **23** | 26 | 2 | 1.34 | Combined ATM level (4.76, 0.0003) | CW survivors 0 of 148 (9 at $q$ = 0.093); median $R^2_{OOS}$ −0.013 (disc −0.017, val −0.009); best 0.063 |

By group or portfolio:
- **H1:** no survivor in G10, EM-options or Pooled.
- **H2:** no in-sample survivor in any portfolio. The two $q \le 0.10$ tests are both G10 (VIX and the Nasdaq drawdown).
- **H3-CS:** G10 3, EM-options 7, Pooled 7.
- **H3-TS:** G10 0, EM 7, Combined 9, Options 7.

**In plain words.** Under identical standards, returns are not predictable by these signals and risk is.
- **The risk result is strongest at the currency level.** Implied volatility predicts next-month realized volatility beyond HAR in every group. It survives every robustness check, including currency fixed effects, and keeps its sign in validation.
- **At the portfolio level** the in-sample evidence is real, but the out-of-sample gain over HAR is small (at most about 6%) and does not survive the correction.

### 2.2 Bad prints (D3.2; `bad_prints.csv`)

The rule found 6 hits.
- **The four known cases are caught:** PEN 2011-01-14 (29.1σ), 2011-01-24 (10.9σ), 2012-02-01 (188.9σ) and PHP 2010-10-04 (30.5σ).
- **Two others:**
  - PEN 2010-10-19 (13.6σ; −1.10%, then +1.18%);
  - THB 2007-04-13 (11.1σ; outside the universe until 2009-07-31).
- **No hit is on a source date,** and each reversal falls in the same holding month, so no monthly return changes.

### 2.3 Risk targets (notebook 05)

- **Currency targets:** 4,628 currency-months; 15 have fewer than 15 observed days (CLP 9, PEN 5, IDR 1). Mean RV (% a year), discovery / validation:
  - G10 10.5 / 7.8;
  - EM options currencies 10.1 / 9.0;
  - other EM 7.4 / 7.1.
- **Portfolio two-day RV** (mean, discovery / validation): G10 9.0 / 6.4, EM 7.0 / 6.4, Combined 6.6 / 6.0, Options 8.0 / 7.0. The identity error is $1.7\times10^{-18}$.
- **Two-day against plain RV** (variance ratio):
  - discovery: G10 0.978, EM 0.959, Combined 0.990, Options 0.975;
  - validation: 0.936, 1.036, 1.000, 0.966.

  The expected pattern (near 1 for G10, below 1 for EM-heavy portfolios) is weak. Month by month the ratio ranges from 0.56 to 1.25, while the log correlation is 0.955 to 0.978.
- **HAR control** in-sample $R^2$: 0.27 (Combined) to 0.45 (G10). Out of sample it beats the historical mean in all four portfolios (G10 $R^2_{OOS}$ = 0.48; EM, Combined and Options 0.04 to 0.07), and it has lower MSE and QLIKE than the raw D1.6 forecast.

### 2.4 Option coverage (notebook 05)

- **Alignment (1M, 3,569 member-months):** ATM 3 fallbacks, 0 missing; RR25 8 fallbacks, 0 missing; BF25 9 fallbacks, 3 missing (HUF 2011-01-31, CNH 2011-03-31 and 2011-04-29). VRP is missing at 2007-01-31 (19 member-months).
- **Portfolio aggregates:**
  - G10 and Options: 100% coverage for ATM and RR25 (Options BF25 has 5 of 6 positions in a leg in three months).
  - EM: long 78.5% (minimum 60%), short 77.0% (minimum 40%), with 14 months below 50% (set missing).
  - Combined: long 69.3% (minimum 50%), short 90.3%.

### 2.5 Time series (notebook 06)

- **H2.**
  - The carry-spread control does not beat the historical mean out of sample.
  - The two G10 leads (VIX, $t$ = 3.54; Nasdaq drawdown, −3.36) fall to $t$ = 1.70 and −1.79 with min-12 z-scores, which bring the late-2008 months into the sample.
  - The single CW survivor, the EM option ATM spread, has $R^2_{OOS}$ = 0.072 on 76 months (0.173 discovery-OOS, 0.013 validation), and its in-sample $q$ is 0.22.
- **H3-TS.**
  - The 23 in-sample survivors reduce to about four ideas, because near-duplicates survive together (the three JPM FX vol indices in each of EM, Combined and Options): implied FX volatility (including the ATM level), financial conditions (BFCI), recent market falls (EM equity, Brent and commodity returns, drawdowns), and EM credit stress (EMBI).
  - Robustness: 22 of the 23 keep $p<0.05$ with min-12 z-scores and 20 of 23 with the plain-RV target (none at $q\le0.05$ within that set), but only 3 of 23 with downside semi-vol.

### 2.6 Cross section (notebook 07)

- **H1.** The direct effects of ATM, RR25, BF25 and VRP beyond carry all have $|t| \le 1.5$.
  - The three interactions with $p<0.05$ (G10 carry × ATM 2.63; Pooled carry × RR25 2.73; Pooled carry × ATM 2.44) are significant in the panel regressions, including with currency FE (bootstrap $p$ 0.026 to 0.036).
  - But they have $q$ = 0.10 to 0.12, and all turn negative in validation.
  - Only 6 of 24 validation means share the discovery sign.
- **H3-CS.**
  - **(a) Direct effects:** Pooled ATM $\gamma$ = 0.145 ($t$ = 10.8), Pooled VRP 0.123 (17.3), G10 ATM 0.120 (5.7), G10 VRP 0.091 (6.2), EM-options ATM 0.145 (4.6), EM-options VRP 0.082 (7.5).
    - All direct-effect survivors hold under ranks, 3M, month FE (bootstrap $p \le 0.031$) and month plus currency FE (bootstrap $p \le 0.029$).
    - 15 of the 17 survivors keep their sign in validation.
  - **(b) Negative carry × signal interactions:** three of them (EM-options carry × BF25 and carry × VRP, Pooled carry × ATM) fail with currency FE, so they reflect persistent cross-currency differences.
  - **Overlap of VRP and ATM.** VRP is nearly uncorrelated with ATM within a month (−0.05 to −0.08) and negatively correlated with $\log RV^m$ (−0.29 to −0.59). In the all-in model, ATM loses its significance ($t$ = −1.4) once VRP and HAR are included. So ATM and VRP carry one piece of information.
- **Reference carry slope** (raw carry, discovery):
  - G10 1.03 (s.e. 0.81);
  - EM 0.005 (s.e. 0.34; $t$ = −2.97 against 1);
  - Combined 0.23 (s.e. 0.31).
- **Downside semi-vol** (H3 primary specs): 15 of 27 tests have $p<0.05$, and 26 of 27 have the same sign as with log RV.

## 3. Review points (`docs/handoff_notes.md`, "Points to check when reviewing Stage 3")

| Point | Result |
|---|---|
| **Timing** | Every regressor dated $t$ uses data up to the close of $t$. Option signals are taken on the currency's FX `source_date` (fallback only to earlier days). Macro z-scores use a 60-month window ending at and including $t$, with no extra lag. The handoff note says "macro z-scores lagged", but D3.4 (LOCKED) says no extra lag is needed because every input is known at the close of $t$; D3.4 was followed and notebook 05 says so explicitly. CPI and M2 carry their D0.9 publication lag. Predictors and targets meet only in `stats.pair_predictors_with_targets`, which checks that every realization date is the next calendar month-end; notebooks 05, 06 and 07 each check the pairing (PASS). |
| **Risk targets** | Portfolio targets use the two-day estimator (D3.1); the identity $\tfrac12[\cdot]=\sum r_d^2+\sum r_d r_{d-1}$ holds to $1.7\times10^{-18}$. The bad-print rule (D3.2) caught the 4 known cases plus 2 others; no hit is on a source date. Currency and portfolio targets are dated by realization month $t+1$. |
| **Controls** | Returns: carry (H1: the currency's carry z-score; H2: the portfolio's own carry spread). Risk: HAR (log RV over 5, 21, 63 weekdays; for portfolios the current-weight pseudo-portfolio). The same features, standard errors and out-of-sample design for return and risk. |
| **Standard errors** | Every regression states its method and lag: Newey-West (Bartlett), $L=\lfloor4(T/100)^{2/9}\rfloor$ for time series and for Fama-MacBeth coefficient series; two-way clustered (currency × month) and the wild cluster bootstrap for the panel robustness. `se_method` in `test_log.csv` records it for every row. Hand-written estimators match statsmodels (Newey-West to $1.1\times10^{-14}$; two-way clustered to better than $10^{-16}$). |
| **Out-of-sample** | Expanding windows only; each forecast for month $t+1$ uses only pairs realized by $t$ (8 forecasts recomputed by hand, PASS). No full-sample statistic enters a forecast. Clark-West for the nested comparisons. |
| **Multiple testing** | Families fixed in advance (D3.9): H2-IS, H3TS-IS, H2-OOS, H3TS-OOS (148 each), H1 (24), H3CS-IS (27). BH and Holm within each family. Every test, including robustness, secondary and reference rows, is in `test_log.csv`. |
| **One summary table** | `outputs/tables/stage3_hypothesis_summary.csv` (notebook 07, Step 5), reproduced in Section 2.1 below. |
| **Evaluation period** | Nothing after 2021-06-30 is loaded, computed or plotted (sanity check 1 in each of notebooks 05, 06 and 07, PASS). The 2021-06-30 signals exist but are never paired. |

## 4. Prompt-level specifications [P3.n]

| Item | Status | Note |
|---|---|---|
| [P3.1] Notebook name `05_targets_and_features` | applied | Outline Stage 3 notebook list updated (one line); the old outline name of 06 (`06_timeseries_risk_regressions`) was also aligned to `06_timeseries_regressions` in the same line |
| [P3.2] Days used for RV targets | applied | Currencies: observed days only, minimum 15 (15 currency-months missing: CLP 9, PEN 5, IDR 1). Portfolios: days with at least one held currency observed; a filled currency contributes 0 that day, so its carry accrual that day is dropped (interpretation, see Section 5) |
| [P3.3] Portfolio HAR with current weights | applied | Two-day estimator for the primary terms, plain for robustness; one-third missing rule. Implemented as `signals.portfolio_har_regressors` (a separate function next to `har_regressors`, rather than one function for both) |
| [P3.4] Bad-print yardstick | applied | 63 weekdays ending at $d-1$, at least 42 non-filled observations. $\hat\sigma$ is computed from the uncorrected returns, so the 2011-01-14 PEN print inflates the yardstick of 2011-01-24 (10.9σ, still caught) |
| [P3.5] Macro transformations | applied | 1M log returns, 252-day drawdowns (minimum 200 observations), yield changes in pp |
| [P3.6] Option alignment on the FX source date | applied | Fallback up to 3 earlier weekdays; BF25 missing in 3 member-months (HUF 2011-01-31, CNH 2011-03-31 and 2011-04-29) |
| [P3.7] Portfolio aggregates; cross-sectional standardization | applied | The label [P3.7] is used for two different items in the prompt (Part A/Step 6 aggregates; Part D Step 1 standardization). Both applied. The prompt's "G10 and Options have 100% coverage by construction" holds for ATM and RR25 but not for BF25 in Options (3 months, the missing quotes above); the check was rewritten to verify exactly these gaps |
| [P3.8] Expanding window, common OOS window | applied | 212 of 296 models cannot start by 2013-12 (mostly one or two months late; drawdowns 2014-10/11; EM option aggregates 2015-02/03) and use their own window ending 2021-06, flagged `starts_late` |
| [P3.9] Test log | applied | 1,192 rows from notebook 06 and the notebook 07 rows appended (Section 6) |
| [P3.10] Normal p-values | applied | Two-sided standard normal everywhere (one-sided for Clark-West) |
| [P3.11] Storage | applied | 5 local panels, committed portfolio-level tables only |
| [P3.12] Rerun notebook 04 | applied | `git diff --stat` clean before; after the rerun only notebook 04 changed; no Stage 2 table or figure changed |
| [P3.13] Validation means descriptive | applied | Mean of the 36 validation monthly coefficients next to each Fama-MacBeth test; no standard error, no test |

## 5. Issues, interpretations and conflicts

**No conflict with `CLAUDE.md` or a LOCKED decision required a stop.** The points below are interpretations or deviations, each documented in the notebook where it arises.

1. **Two extra bad-print hits** (PEN 2010-10-19, THB 2007-04-13). Both are one-day prints reversed the next day, like the known cases. The rule was applied as written. THB is outside the universe on that date.
2. **The bad-print yardstick uses uncorrected returns.** As a result, PEN 2011-01-24 is 10.9σ, not the "20σ or more" in D3.2's reasoning. It is still caught.
3. **Portfolio RV on days when a held currency is filled.** That currency contributes 0 that day, so its carry accrual is dropped for that day. This is the literal reading of [P3.2]; the effect on volatility is negligible.
4. **Option coverage.** The prompt expected 100% coverage for G10 and Options "by construction". This holds for ATM and RR25. For BF25 in Options it fails in three months (missing quotes: HUF 2011-01-31, CNH 2011-03-31 and 2011-04-29), and VRP is missing at 2007-01-31. The notebook 05 check verifies that these are exactly the gaps.
5. **Two items share the label [P3.7]** in the prompt: the option aggregates and the cross-sectional standardization. Both were applied.
6. **Function name.** The portfolio HAR terms come from `signals.portfolio_har_regressors`, a separate function from the currency-level `har_regressors` (the prompt names one function for both). This keeps each function short.
7. **Late out-of-sample starts.** 212 of 296 time-series models cannot start by 2013-12. Most start one or two months late, because the return and change z-scores begin at 2009-01-30 and EM and Combined lose the CNH month 2010-09. Drawdowns start in 2014-10/11 and the EM option aggregates in 2015-02/03. As the prompt specifies, each uses its own window to 2021-06 and is flagged `starts_late`.
8. **Within-class standardization in Pooled is not a pure rescaling.** The class standard deviations differ, and the EM dummy absorbs only the means. So the exact invariance of the tested coefficient to the scaling of the controls holds in G10 and EM-options only. This is shown on one month in notebook 07, and it is a property of D3.6 rather than an error.
9. **Singular cross-sections in the rank robustness.** 98 cross-sections, almost all in the HAR specifications, have identical rank orderings of two regressors (e.g. the weekly and monthly HAR terms in G10). They cannot be fitted, so they are skipped and counted (`singular_months_dropped`). No month is dropped in the primary or 3M versions.
10. **Standardization set.** Each regressor is z-scored over the class members that have that regressor, not over the complete cases of each specification. Within a month and class it is still an affine map.
11. **The wild bootstrap statistic** is the currency-clustered $t$ (restricted null, Cameron, Gelbach and Miller 2008). The two-way clustered $t$ is reported next to it. In the G10 panel, the bootstrap has only 9 clusters.
12. **The reference carry slope uses raw carry,** not z-scores, so that its classic reading holds (0 = uncovered interest parity, 1 = returns equal carry).
13. **"Macro z-scores lagged"** (handoff review point). D3.4 says no extra lag, because every input is known at the close of $t$ and CPI and M2 already carry the D0.9 lag. D3.4 was followed.
14. **Test-log order.** Notebook 06 rewrites `test_log.csv` with its own 1,192 rows, and notebook 07 appends its 397 rows. So 07 must be rerun after 06 (stated in the README and the data dictionary).
15. **Runtime.** Notebook 07 takes about 10 to 20 minutes, almost all of it in the 102 wild cluster bootstraps (999 draws each, with month and currency dummies).
16. **H4 sub-item.** `outline.md` and `CLAUDE.md` are not listed in the artifact registry, so there was no row in which to note their D2.10 changes.

## 6. Test count per family (`test_log.csv`, 1,589 rows)

| Family | Tests | Notebook |
|---|---|---|
| H2-IS | 148 | 06 |
| H3TS-IS | 148 | 06 |
| H2-OOS | 148 | 06 |
| H3TS-OOS | 148 | 06 |
| H1 | 24 | 07 |
| H3CS-IS | 27 | 07 |
| `none` (robustness, secondary, reference) | 600 (06) + 346 (07) | 06, 07 |
| **Total** | **1,589** | |

- **Notebook 06 `none` rows:** min-12 z-scores 296; plain RV 148; downside semi-vol 148; control against the historical mean 8.
- **Notebook 07 `none` rows:** ranks 51; 3M 51; all-in 10; semi-vol 27; panel regressions 204 (102 with two-way clustered $p$ and 102 with bootstrap $p$); reference carry slope 3.
- **Variants:** 0 new; the running total stays at 50.

## 7. Proposed Stage 3 decision-log text (for Theo to edit; PROPOSED)

> **What was done (2026-12-20):**
> - Notebook 05 built the targets and features: the bad-print rule; currency and portfolio RV targets (two-day estimator for portfolios); HAR regressors; currency option signals; portfolio option aggregates; 29 macro features.
> - Notebook 06 ran the time-series tests (H2, H3; 37 features × 4 portfolios; in-sample with Newey-West, out-of-sample with Clark-West).
> - Notebook 07 ran the cross-sectional tests (H1, H3-CS; Fama-MacBeth on G10, EM-options and Pooled, with panel fixed-effect robustness) and the summary table.
> - 1,589 tests are logged. Full report: `outputs/stage_3_summary.md`.
>
> **Key results** (discovery in-sample, gross; OOS 2014-01 to 2021-06):
> - **H1 (returns, cross-section):** 0 of 24 survive BH. The direct option-signal effects beyond carry all have $|t| \le 1.5$.
> - **H2 (returns, time series):** 0 of 148 survive in-sample (best: G10 VIX, $q$ = 0.058, not robust to min-12 z-scores). Out of sample, 1 of 148 survives (EM option ATM spread, $R^2_{OOS}$ 0.072, validation 0.013).
> - **H3-CS (risk, cross-section):** 17 of 27 survive BH and 10 survive Holm. Currency ATM vol and VRP predict next-month RV beyond HAR in every group (Pooled ATM $\gamma$ = 0.145 per sd, $t$ = 10.8; VRP $t$ = 17.3). This is robust to ranks, 3M, month and currency fixed effects and the wild bootstrap, and keeps its sign in validation.
> - **H3-TS (risk, time series):** 23 of 148 survive in-sample (EM, Combined, Options; none in G10), reducing to implied FX vol, financial conditions, market falls and EM credit stress. 0 of 148 survive out of sample; the best $R^2_{OOS}$ over HAR is 0.063.
> - **Reference:** the HAR control beats the historical mean out of sample in all portfolios. The carry-spread control does not.
>
> **D3.13 Bad-print hits (PROPOSED: record).** Six hits: the four known cases, plus PEN 2010-10-19 and THB 2007-04-13, both one-day reversals. None is on a source date.
>
> **D3.14 Late out-of-sample starts (PROPOSED: record).** Models that cannot start by 2013-12 use their own window to 2021-06 and are flagged (212 of 296, mostly one or two months).
>
> **D3.15 Singular rank cross-sections (PROPOSED: record).** In the rank robustness, cross-sections with identical rank orderings of two regressors are skipped and counted (98, almost all HAR specifications).
>
> **D3.16 Pooled standardization (PROPOSED: record).** Within-class z-scores in Pooled are not a pure rescaling of the controls. The invariance of the tested coefficient holds exactly in G10 and EM-options only.
>
> **Open issues / revisit later:** which risk signals enter the Stage 4 H5 strategies; whether return-signal strategies remain worth testing given the null H1 and H2.
>
> **Variants added to log:** 0 (running total 50). **Tests logged:** 1,589.

## 8. Items that need Theo's judgment

1. **What Stage 4 tests for exposure scaling (H5)** (most important).
   - The strongest Stage 3 finding is at the currency level: implied vol predicts each currency's next-month risk beyond HAR, robustly.
   - At the portfolio level, the gains over HAR out of sample are small and none survives.
   - *Recommendation:* pre-register in Stage 4 a scaling signal built from currency implied vols, e.g. the D1.6 portfolio volatility with each currency's variance replaced by an ATM-based forecast. Use one representative per portfolio-level idea, not near-duplicates (one FX vol index, BFCI, one market-fall measure, EMBI). Compare everything against both baselines (unscaled and vol-targeted), under D2.10.
2. **Return-signal strategies.**
   - H1 and H2 are null under the full correction, and the few leads reverse in validation.
   - *Recommendation:* keep the outline's pre-registered option-signal return strategies in Stage 4, so the null is tested in strategy form as planned, but add no new return variants motivated by Stage 3 leads (the G10 VIX lead, the carry × option interactions, the EM option ATM spread). If any of these is tested, label it `grid` / `ex-post` in `variant_log.csv`.
3. **The EM carry slope of about 0.**
   - In the full EM universe the cross-sectional regression on raw carry finds no link between carry level and next-month return (0.005, s.e. 0.34), while the rank-sorted EM baseline earns a positive gross return. This is information for the interpretation of EM carry, not a change.
   - *Recommendation:* no action. Theo may want it discussed in the final write-up.
4. **The two-day target.** The variance ratios do not show the expected pattern clearly (G10 is not closer to 1 than Combined; EM is above 1 in validation).
   - The risk evidence partly depends on the target: with plain RV, 20 of the 23 H3-TS survivors keep $p<0.05$, but none reaches $q\le0.05$ within that set.
   - *Recommendation:* keep the two-day estimator as LOCKED (D3.1), and report the plain-RV version alongside any Stage 4 risk-based strategy.
5. **The two extra bad prints** (PEN 2010-10-19, THB 2007-04-13). *Recommendation:* accept them as data errors (proposed D3.13).
