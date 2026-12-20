# Stage 4 summary: signal to strategy (H4, H5)

Stage 4 turns the Stage 3 signals into strategies and tests them against the Stage 1 baselines, net of costs, under the LOCKED decisions D4.1 to D4.14. It also runs the D3.26 dollar-neutral tail robustness check as housekeeping (D4.13). Nothing after 2021-06-30 was loaded, computed or plotted. The 62 weight tables formed at 2021-06-30 exist but are never paired with a return. Stage 5 has not been started.

**Short answer.**
- **H4 is not supported.** No ranking variant beats the unscaled carry baseline.
- **H5 is not supported.** No scaling, weighting or trigger variant beats either baseline in Sharpe, or in ES95 at matched volatility.

These hold under both decision cost models (D2.1 at 0.5x and D2.2 at 1x). All 80 claims are "not supported": no test survives BH at $q \le 0.10$ in any family, and no Holm survivor exists. This is the outcome D4.10 recorded in advance as likely, given Sharpe standard errors of about 0.3.

## 1. What was done

| Commit | Content |
|---|---|
| `c708863` | **H1.** Notebook 07, Step 3c: the dollar-neutral tail robustness check (D3.26, D4.13, [P4.1] to [P4.3]). Adds 27 rows to `fm_results.csv`, 27 notebook 07 rows to `test_log.csv`, and 1 row to `stage3_hypothesis_summary.csv`. The previous versions are kept as `__v2_20261220`. Writes the local panel `currency_dollar_neutral_tail_monthly.parquet`. |
| `0eb39e2` | **`src/`, append only.** No existing function changed.<br>• `backtest`: `score_rank_weights`, `inverse_vol_leg_weights`, `scale_weights`, `spread_inputs_from_panel`, `early_exits_table`, the cost helper `strategy_net_returns` (H2), `har_vol_forecasts`, `atm_portfolio_vol`, `STAGE4_SCENARIOS`.<br>• `signals`: `fixed_har_vol`, `trigger_scale`.<br>• `metrics`: `matched_vol_factor`, `worst_month`.<br>• `stats`: `circular_block_indices`, `long_run_covariance`, `ledoit_wolf_sharpe_test`, `bootstrap_difference`, `deflated_sharpe_ratio`. |
| `4b053f1` | **Notebook `08_signal_to_strategy.ipynb`** (Steps 1 to 15) and its outputs: 10 tables, 4 figures, 2 local panels, and 192 new rows in `variant_log.csv`. |
| `0cd6dcf` | **Notebook 08 fix.** The variant-log step now replaces its own `S4-` rows instead of appending again, so the notebook can be rerun alone. On rerun, all 16 checks pass and every table and figure is byte-identical. |
| `893704b` | **Docs.**<br>• `methods_notes.md`: 11 new entries.<br>• `data_dictionary.md`: new Section 12, plus a D3.26 addition to Section 11.<br>• `artifact_registry.md` and `README.md` updated. |
| this commit | This summary. |

Run times: notebook 07 takes about 12 minutes; notebook 08 about 2 minutes, mostly the 2,160 bootstrapped tests with $B$ = 4,999.

## 2. Regression checks (all passed)

| Check | Result |
|---|---|
| **H1** ([P4.3]): every pre-existing row of `fm_results.csv`, `panel_results.csv`, `fm_reference_carry_slope.csv` and `stage3_hypothesis_summary.csv` unchanged | PASS. Only new rows were added; `git diff` on the three unchanged tables is empty. |
| **H1**: notebook 06 rows of `test_log.csv`, `fm_coefficients_monthly.csv` and the `07_*.png` figures unchanged | PASS |
| **Cost helper** (H2, notebook 08 check 2): `strategy_net_returns` on the 8 baselines reproduces `net_returns_monthly.csv` | PASS. Maximum difference about 1e-16, in every scenario. |
| **Baselines** (check 2): the rebuilt unscaled and vol-targeted weights and returns equal the committed Stage 1 files | PASS |
| `score_rank_weights(carry)` equals `carry_rank_weights` (check 3) | PASS, in all four universes |
| $\sigma^*$ reproduces the D1.6 scales in every month (check 6) | PASS: 8.77%, 7.04%, 6.54%, 7.34% |
| The Options $k$ = 5 and 7 baselines reproduce `k_grid_discovery.csv` (check 14) | PASS: gross Sharpe 0.282315 and 0.316158 |
| The D3.2 bad-print hits equal `bad_prints.csv` (check 15) | PASS, 6 hits |

**The other notebook 08 checks also pass:**
- evaluation guard (1);
- pairing (4), maximum difference 3.5e-18;
- no look-ahead (5): S1 refits use only pairs realized by $t$; S3 does not change when daily data after $t$ are perturbed; triggers use the z-score dated $t$ (using $t+1$ would change 224 scales);
- W1/W2 legs sum to 1 (7);
- scale ranges (8);
- cost linearity (9);
- matched vol (10);
- test properties (11): identical series give $p$ = 1; the $b$ = 1 covariance check holds; size 4.5% in a 200-pair null simulation;
- BH recomputation (12);
- the variant log has 242 rows and the old rows are unchanged (13);
- no grid cell has a validation return (16).

## 3. Key numbers

### 3.1 Baselines (net Sharpe, own months)

| Baseline | Disc. gross | Disc. D2.1 0.5x | Disc. D2.2 1x | Disc. D2.1 1x | Val. gross | Val. D2.1 0.5x | Val. D2.2 1x |
|---|---|---|---|---|---|---|---|
| G10 unscaled | 0.15 | −0.01 | 0.13 | −0.16 | 0.23 | −0.06 | 0.18 |
| EM unscaled | 0.45 | 0.11 | 0.25 | −0.24 | 0.33 | −0.01 | 0.22 |
| Combined unscaled | 0.47 | 0.18 | 0.31 | −0.11 | 0.42 | 0.09 | 0.33 |
| Options unscaled | 0.42 | 0.16 | 0.32 | −0.11 | 0.24 | −0.07 | 0.18 |
| G10 vol-targeted | 0.06 | −0.11 | 0.02 | −0.27 | −0.04 | −0.33 | −0.13 |
| EM vol-targeted | 0.27 | −0.06 | 0.05 | −0.39 | 0.18 | −0.15 | 0.03 |
| Combined vol-targeted | 0.48 | 0.18 | 0.30 | −0.12 | 0.23 | −0.09 | 0.10 |
| Options vol-targeted | 0.38 | 0.12 | 0.27 | −0.14 | 0.06 | −0.24 | −0.04 |

**Caveat (D2.9).** G10 validation net levels are inflated by the 2016-09-21 spot quote break. The baseline and the variants are affected alike, so differences are less affected than levels.

### 3.2 H4 (ranking) and H5 (risk) against the baselines

$\Delta$Sharpe is annualized and net. Each variant is compared with the baseline on their common own months (discovery 2007-02 to 2018-06; validation 2018-07 to 2021-06). Discovery $q$ is BH within the family and scenario. Validation is a point estimate only. "vs U" = against the unscaled baseline; "vs V" = against the vol-targeted baseline (H5 only). $\Delta$ES95 is at matched volatility against the unscaled baseline, discovery, in percentage points of monthly return; positive means a smaller tail loss.

| ID | Variant | Disc. ΔSR vs U (D2.1 0.5x / D2.2 1x) | q (D2.1 / D2.2) | Val. ΔSR vs U (D2.1 / D2.2) | Disc. ΔSR vs V (D2.1 / D2.2) | Val. ΔSR vs V (D2.1 / D2.2) | Disc. ΔES95 vs U (D2.1 / D2.2), q |
|---|---|---|---|---|---|---|---|
| S4-001 | R1 G10 | −0.045 / −0.060 | 0.86 / 0.82 | +0.086 / +0.088 | | | |
| S4-002 | R1 EM | −0.035 / −0.079 | 0.99 / 0.93 | −0.160 / −0.212 | | | |
| S4-003 | R1 Combined | **+0.109 / +0.078** | 0.86 / 0.93 | **+0.187 / +0.204** | | | |
| S4-004 | R1 Options | +0.034 / +0.019 | 0.97 / 0.93 | −0.041 / −0.052 | | | |
| S4-005 | R2 G10 | −0.041 / −0.051 | 0.86 / 0.82 | +0.090 / +0.083 | | | |
| S4-006 | R2 Options | −0.067 / −0.078 | 0.86 / 0.82 | +0.028 / +0.032 | | | |
| S4-007 | R3 G10 | −0.004 / −0.047 | 0.99 / 0.93 | −0.131 / −0.195 | | | |
| S4-008 | R3 Options | −0.260 / −0.353 | 0.86 / 0.82 | −0.493 / −0.567 | | | |
| S4-009 | S1 G10 | −0.018 / −0.040 | 0.95 / 0.96 | −0.265 / −0.302 | +0.006 / +0.004 | +0.015 / +0.009 | −0.04 / −0.06, 0.96 |
| S4-010 | S1 EM | −0.060 / −0.108 | 0.95 / 0.73 | +0.053 / +0.013 | +0.029 / +0.024 | +0.193 / +0.201 | −0.31 / −0.31, 0.28 |
| S4-011 | S1 Combined | +0.009 / −0.010 | 0.95 / 0.96 | −0.107 / −0.150 | −0.024 / −0.032 | +0.073 / +0.084 | +0.08 / +0.07, 0.79 |
| S4-012 | S1 Options | −0.005 / −0.027 | 0.95 / 0.96 | −0.100 / −0.143 | −0.014 / −0.020 | +0.073 / +0.081 | +0.02 / +0.02, 0.96 |
| S4-013 | S2 G10 | +0.035 / +0.017 | 0.95 / 0.96 | −0.299 / −0.333 | +0.103 / +0.094 | −0.019 / −0.022 | −0.08 / −0.09, 0.96 |
| S4-014 | S2 EM | −0.137 / −0.187 | 0.95 / 0.73 | +0.119 / +0.057 | +0.009 / −0.006 | +0.260 / +0.245 | −0.31 / −0.30, 0.45 |
| S4-015 | S2 Combined | +0.049 / +0.006 | 0.95 / 0.96 | −0.105 / −0.182 | +0.022 / −0.005 | +0.075 / +0.052 | +0.60 / +0.55, 0.30 |
| S4-016 | S2 Options | +0.041 / −0.007 | 0.95 / 0.96 | −0.093 / −0.164 | +0.037 / +0.004 | +0.079 / +0.059 | +0.37 / +0.38, 0.70 |
| S4-017 | S3 G10 | −0.020 / −0.027 | 0.95 / 0.96 | −0.220 / −0.243 | +0.048 / +0.049 | +0.059 / +0.068 | +0.02 / +0.01, 1.00 |
| S4-018 | S3 Options | −0.011 / −0.027 | 0.95 / 0.96 | −0.113 / −0.162 | −0.014 / −0.016 | +0.060 / +0.062 | +0.24 / +0.25, 0.89 |
| S4-019 | W1 G10 | −0.025 / −0.036 | 0.95 / 0.73 | +0.030 / +0.006 | +0.048 / +0.045 | +0.309 / +0.317 | −0.05 / −0.06, 0.90 |
| S4-020 | W1 EM | +0.109 / +0.062 | 0.95 / 0.90 | −0.029 / −0.109 | +0.247 / +0.234 | +0.112 / +0.079 | −0.37 / −0.37, 0.30 |
| S4-021 | W1 Combined | **+0.029** / −0.021 | 0.95 / 0.96 | **+0.223** / +0.183 | −0.005 / −0.038 | +0.403 / +0.417 | −0.05 / −0.07, 0.90 |
| S4-022 | W1 Options | +0.027 / −0.020 | 0.95 / 0.96 | −0.083 / −0.102 | +0.018 / −0.015 | +0.090 / +0.122 | −0.42 / −0.43, 0.28 |
| S4-023 | W2 G10 | −0.046 / −0.055 | 0.95 / 0.73 | +0.026 / +0.008 | +0.027 / +0.026 | +0.305 / +0.320 | −0.10 / −0.11, 0.49 |
| S4-024 | W2 Options | −0.039 / −0.078 | 0.95 / 0.73 | −0.096 / −0.126 | −0.055 / −0.079 | +0.077 / +0.098 | −0.45 / −0.45, 0.28 |
| S4-025 to S4-044 | 20 triggers (threshold 1, scale 0.5) | from −0.113 (VIX G10) to +0.019 (EMBI Options); median −0.030 / −0.047 | ≥ 0.95 / ≥ 0.73 | from −0.327 to +0.109 | from −0.111 to +0.147 | mostly positive (from −0.047 to +0.258) | all ≤ 0 (EMBI G10 −0.00 is the highest); 2 with $p$ < 0.05, both negative |

Full per-variant rows for every cost scenario, sample and basis are in `strategy_tests.csv` and `strategy_metrics.csv`. The notebook figure `08_differences_forest.png` shows them with their intervals.

**How to read the table.**
- **Discovery.**
  - Most $\Delta$Sharpe are within ±0.1, against standard errors of about 0.08 (median Ledoit-Wolf se 0.079, range 0.023 to 0.41).
  - The largest $|t|$ is 2.02: T:VIX G10, $\Delta$ −0.113, bootstrap $p$ 0.13.
- **Positive in both periods.** Under D2.1 0.5x against the unscaled baseline: R1 Combined (+0.109, +0.187), W1 Combined (+0.029, +0.223), and the MSCI drawdown triggers on EM and Options. Under D2.2 1x, only R1 Combined (+0.078, +0.204). None is close to significant in discovery ($q$ 0.86 / 0.93).
- **Against the vol-targeted baseline.** Validation differences are mostly positive. That baseline did badly in validation (net D2.1 0.5x Sharpe −0.09 to −0.33), so beating it there says more about the baseline than about the variants.
- **Robustness ($k$ = 5 and 7, Options, outside the families).** Discovery $\Delta$SR under D2.1 0.5x ranges from −0.215 (R3, $k$ = 7) to +0.130 (R2, $k$ = 5, $p$ 0.23). No $p$ is below 0.18 in any scenario.

### 3.3 Test families (discovery)

| Family | Tests per scenario | $p$ < 0.05 (D2.1 0.5x / D2.2 1x) | Sign of those | Minimum BH $q$ (D2.1 / D2.2) | $q \le 0.10$ | Holm survivors |
|---|---|---|---|---|---|---|
| H4-SR | 8 | 0 / 0 | | 0.858 / 0.819 | 0 | 0 |
| H5-SR-U | 36 | 0 / 0 | | 0.949 / 0.730 | 0 | 0 |
| H5-SR-V | 36 | 0 / 0 | | 0.999 / 0.981 | 0 | 0 |
| H5-ES-U | 36 | 3 / 3 | all negative (W2 Options, T:VIX G10, T:EMBI EM) | 0.281 / 0.255 | 0 | 0 |
| H5-ES-V | 36 | 0 / 0 | | 0.783 / 0.795 | 0 | 0 |
| H5-GRID-SR | 160 | 0 / 1 | negative | 0.780 / 0.533 | 0 | 0 |
| H5-GRID-ES | 160 | 23 / 25 | all negative | 0.258 / 0.254 | 0 | 0 |

**Worked example** (S1 Combined against the unscaled baseline, D2.1 0.5x): $\Delta$ = +0.009, se 0.062, $p$ 0.908, $q$ 0.949.

**Identical bootstrap paths.** In 1,476 of the 2,160 bootstrapped tests (all of them trigger tests), some paths draw only months in which the trigger is off. The variant then equals the baseline in that path. Those paths count as exceedances, which can only raise $p$ (conservative). The share is at most 4.9% of paths for the pre-registered triggers (median 1.4%), and up to 36% for rarely firing grid cells.

### 3.4 Grid distribution (D4.5, outline 5.5; discovery, against the unscaled baseline)

- **160 cells**, 140 of them new variants. 24 cells never trigger (VIX at θ = 2.0; BFCI at θ = 1.5 and 2.0).
- **$\Delta$Sharpe, D2.1 0.5x:** median −0.041, interquartile range −0.086 to 0.000, range −0.447 to +0.043.
  - 10% of cells have $\Delta$SR > 0; 4.4% have $\Delta$ES95 > 0; 0.6% have both.
  - Under D2.2 1x: 5% and 4.4%.
- **By reduced scale:** median $\Delta$SR −0.070 at scale 0 and −0.035 at scale 0.5.
- **By threshold:** median from −0.112 (θ 0.5) to −0.032 (θ 2.0). The less often a trigger fires, the less it costs.
- **By feature:** median from −0.063 (EMBI) to −0.006 (BFCI).
- **No stable good region.** The best cells are isolated, rarely firing G10 cells.
- **False triggers.** The share of triggered discovery months followed by a positive baseline return: VIX 67–78%, JPM FX vol 67–83%, EMBI 44–61%, BFCI 75–100%, MSCI drawdown 50–67%. Triggers based on a z-score level at $t$ mostly fire after a shock, when carry tends to recover.

### 3.5 Forecast diagnostics ([P4.13], descriptive)

Correlation of the log forecast with the log plain RV of the holding month, at portfolio level (discovery, common months):

| Universe | D1.6 | S1 | S2 | S3 |
|---|---|---|---|---|
| G10 | 0.507 | 0.483 | 0.503 | 0.581 |
| Options | 0.491 | 0.526 | 0.525 | 0.621 |
| EM | 0.521 | 0.553 | 0.589 | — |
| Combined | 0.589 | 0.566 | 0.538 | — |

- **Validation:** S3 0.643 (G10) and 0.312 (Options), against D1.6 0.483 and 0.188.
- **Currency level** (mean monthly Spearman with next-month RV, discovery): $\sigma^{ATM}$ 0.685 vs $\sigma^{RV}$ 0.632 in G10, and 0.826 vs 0.811 in Options.
- **Reading.** ATM-based forecasts track realized risk better than history-based ones, consistent with Stage 3 (H3-CS, D3.23). Better risk forecasts did not become better net Sharpe or ES: the forecast gains are small, and scaling reacts after crashes have started.

### 3.6 Stress episodes (D1.10; net D2.1 0.5x, native)

- **GFC (2008-09 to 2009-02).** Unscaled baselines lost −23.4% (G10), −6.0% (EM), −11.9% (Combined) and −12.9% (Options), as cumulative log returns.
  - 5 of the 6 scaling variants that cover the GFC (S2 ×4, S3 ×2) lost less; median improvement +3.6 pp.
  - R3 lost less in G10 (+3.5 pp) and in Options (+6.1 pp).
  - The triggers start in 2009 and S1 in 2012, so neither covers the GFC.
- **COVID (2020-03).** Median trigger improvement +3.2 pp; for example, G10 VIX −3.9% against −7.1% for the baseline.
- These episode gains are real but few. Over whole periods they are offset by lost carry in normal and recovery months.

### 3.7 D3.26 dollar-neutral tail (H1, notebook 07, Step 3c)

**Diagnostics ([P4.2]).**
- **Sample:** 4,617 currency-months. Thresholds range from −0.042 (JPY) to −0.014, mean −0.025.
- **Pooled months without any event:** 65 of 135 before (raw indicator), 15 of 135 after (dollar-neutral).
- **Maximum number of currencies in their tail in one month:** 20 (2011-09) before, 10 (2008-10) after.
- **2012-05 cross-section:** 19 currencies in their raw tail, against 5 in their dollar-neutral tail (PLN, HUF, MXN, ZAR, SEK).
- **Correlation of the class mean with DXY** (discovery): −0.945 (G10) and −0.802 (EM). The class mean captures the dollar factor.

**Regressions.**
- 1 of 27 tests has $p$ < 0.05: EM-options (a) ATM, estimate 0.0522, $t$ 2.09, $p$ 0.037, validation mean 0.134. The raw indicator also had 1 such test.
- Median $|t|$ 0.44, against 0.94 for the raw indicator. 16 of 27 estimates keep the raw sign.

**Conclusion.** Removing the class mean does not change the H3CS-TAIL null. The null is not an artefact of common dollar moves.

## 4. Verdicts (D4.10) and the gate statement

All 80 claims (8 H4 Sharpe claims; 36 H5 Sharpe and 36 H5 tail-at-equal-vol claims) have the verdict **not supported**. None is "discovery only" or "cost-dependent", because no discovery condition holds under either cost model. See `strategy_verdicts.csv`.

**Does H4 hold?** No.
- Risk-adjusted ranking on realized vol (R1) or ATM vol (R2), and skew-penalized ranking (R3), do not raise the net Sharpe ratio over pure carry ranking in any universe ($q \ge 0.82$).
- R1 Combined is the only variant positive in both periods under both cost models. Its discovery $p$ is far from significance.
- R3 Options is clearly worse (−0.26 discovery, −0.49 validation). Its smaller native tail (ES95 −3.3%) comes from lower volatility: at matched volatility its ES95 is −4.3%, close to the baseline's −4.7% (notebook 08, Step 7).

**Does H5 hold?** No, for both claims and against both baselines.
- Better volatility forecasts (S1 to S3), inverse-vol weights (W1, W2) and macro triggers do not raise the net Sharpe ratio.
- They do not improve ES95 at matched volatility with BH support. Every ES test with $p$ < 0.05 points the wrong way.

**How much each channel adds beyond the baselines.** Discovery $\Delta$SR, median [range]. "vs U" = against the unscaled baseline; "vs V" = against the vol-targeted baseline.

| Channel | vs U, D2.1 0.5x | vs U, D2.2 1x | vs V, D2.1 0.5x | Matched-vol ΔES95 vs U |
|---|---|---|---|---|
| Ranking (H4) | −0.038 [−0.26, +0.11] | −0.056 | n/a | n/a |
| Scaling | −0.008 [−0.14, +0.05] | −0.027 | +0.016 | median +0.0002 |
| Weighting | +0.001 [−0.05, +0.11] | −0.028 | +0.023 | median −0.0024 (all negative) |
| Triggers | −0.030 [−0.11, +0.02] | −0.047 | +0.011 | median −0.0010 (all ≤ 0) |

In words: each channel adds roughly zero in Sharpe. The point estimates sit within about ±0.05 of zero and are slightly negative once turnover is charged (D2.2). The scaling and weighting variants are slightly better than the D1.6 vol-targeted baseline (+0.02), which is the comparison that isolates the forecast. That difference is also far from significant.

## 5. Status of [P4.1] to [P4.23]

| Item | Status |
|---|---|
| P4.1 dollar-neutral definition | applied as written |
| P4.2 diagnostics | applied |
| P4.3 outputs, versioning, regression check | applied; check passed |
| P4.4 corrected daily returns | applied; 6 hits equal `bad_prints.csv` |
| P4.5 currency forecasts | applied |
| P4.6 within-leg weights and fallback | applied; fallbacks counted in Step 5 |
| P4.7 S1 fitted HAR | applied. First forecast at formation 2012-04-30 (G10, Options) and 2012-05-31 (EM, Combined; one CNH month is missing, D3.14). No formation month is dropped because its target is missing. Agrees with `expanding_window_forecasts` to 4.4e-16. |
| P4.8 S2 | applied (from formation 2007-04-30) |
| P4.9 S3 | applied; no month needed the $s_t$ = 1 fallback |
| P4.10 $\sigma^*$ | applied; reproduces D1.6 |
| P4.11 triggers and grid | applied. Directions confirmed against `macro_feature_summary.csv`. VIX z24 starts 2008-12-31 and MSCI drawdown z24 starts 2009-09-30. No missing z24 after the start. |
| P4.12 cost inputs | applied (built once, reused for every variant) |
| P4.13 forecast diagnostics | applied |
| P4.14 ranking variants | applied; sit-outs counted |
| P4.15 periods and samples | applied; common sample from 2012-06-29 (73 discovery months), set by S1 EM and Combined, one month later than the expected 2012-05 |
| P4.16 matched volatility | applied |
| P4.17 Ledoit-Wolf test | applied with the documented Bartlett-kernel deviation |
| P4.18 tail test | applied; $\lambda$ recomputed in every path |
| P4.19 families and BH | applied; family sizes 8/36/36/36/36/160/160 |
| P4.20 verdicts | applied mechanically; $q$ not rounded |
| P4.21 DSR | applied; information only |
| P4.22 variant log | applied: 192 rows; since `0cd6dcf` a rerun replaces the notebook's own rows |
| P4.23 outputs and storage | applied; currency-level weights and grid returns stay local |

No item was hard to apply. The interpretations made are listed in Section 6.

## 6. Issues, interpretations and conflicts

1. **Identical bootstrap paths (trigger tests).** In some paths a trigger variant equals its baseline, so se* = 0 and the studentized statistic is undefined. Such paths are counted as exceedances, which is conservative. The count is stored per test (`n_identical_paths`). `src` was not changed: the divide warnings are silenced only around the test loop.
2. **DSR depends on the start date.** The highest DSRs (0.34, 0.32, 0.30) belong to G10 grid cells that start in 2009 and rarely or never fire (S4-086, S4-087: JPM FX vol at θ = 2.0; S4-058: VIX at θ = 2.0, which never triggers). Their Sharpe ratios are high because their samples begin after the GFC, not because of the rule.
   - $SR_0$ is 0.136 monthly (0.47 annualized). The maximum monthly Sharpe is 0.097, so every DSR is below 0.5.
   - For Stage 7, the DSR comparison should use a common start date, or the reference baseline over the same months.
3. **Matched volatility is ex post.** $\lambda$ is computed with hindsight on each comparison window. It is labelled as a reporting device everywhere. The stress-episode table uses the discovery $\lambda$ for the validation episode (COVID).
4. **Sample coverage differs by variant.**
   - Triggers start in 2009 and S1 in 2012, so neither covers the GFC. That is where scaling helped most.
   - Their comparisons with the baselines use matching months only (D4.7), so they are fair. They are, however, not informative about the GFC.
5. **G10 validation levels** are inflated by the 2016-09-21 quote break (D2.9). The caveat is stated next to every G10 comparison.
6. **Grid stability table.** It picks the best cell among the cells that trigger, and reports never-triggered cells separately. A never-triggered cell equals the baseline exactly.
7. **No conflict** with `CLAUDE.md` or a LOCKED decision was found.

## 7. Variant and test counts

**Variants.** 192 new, running total 242.

| Origin | Count | Mechanism |
|---|---|---|
| pre-registered (44 main + 8 $k$ = 5/7 robustness) | 52 | ex-ante |
| grid | 140 | ex-ante (D4.5 mechanism; "threshold and scale from the D4.5 grid") |

**Tests** (`strategy_tests.csv`, 2,880 rows, discovery unless noted):
- in families, per decision scenario: H4-SR 8, H5-SR-U 36, H5-SR-V 36, H5-ES-U 36, H5-ES-V 36, H5-GRID-SR 160, H5-GRID-ES 160;
- the same tests under D2.1 1x (no BH, upper bound);
- `none`: 744 rows (MDD information, $k$ = 5/7 robustness);
- `validation (descriptive)`: 720 rows (point estimates only).

**Regression tests** (`test_log.csv`): +27 (D3.26, family `none`), total 2,196.

## 8. Proposed decision-log text (PROPOSED, for Theo to edit)

> **Stage 4 results (PROPOSED).**
> - Variants added to log: 192 (52 pre-registered, including 8 $k$ = 5/7 robustness; 140 grid); running total 242.
> - **H4 not supported.** 0 of 8 ranking variants beat the unscaled baseline at BH $q \le 0.10$ under D2.1 0.5x or D2.2 1x (minimum $q$ 0.858 / 0.819).
> - **H5 not supported.** No Sharpe test (H5-SR-U, H5-SR-V) and no matched-vol ES95 test (H5-ES-U, H5-ES-V) survives BH; the 3 ES tests with $p$ < 0.05 are all negative.
> - All 80 verdicts: not supported.
> - **Trigger grid:** no stable good region. 10% of cells have a positive $\Delta$SR and 0.6% improve both Sharpe and ES. 24 cells never fire.
> - **Channel medians** of discovery $\Delta$SR against the unscaled baseline (D2.1 0.5x): ranking −0.04, scaling −0.01, weighting 0.00, triggers −0.03.
> - **Forecasts.** ATM-based forecasts track realized risk best (portfolio log-correlation S3 0.58/0.62 vs D1.6 0.51/0.49 in G10/Options; currency Spearman $\sigma^{ATM}$ 0.69/0.83 vs $\sigma^{RV}$ 0.63/0.81), but the gain does not become net performance.
> - **D3.26:** the H3CS-TAIL null is unchanged on dollar-neutral returns (1 of 27 with $p$ < 0.05; median $|t|$ 0.44).
>
> **Interpretations made in Stage 4 (PROPOSED).**
> - Bootstrap paths in which a trigger variant equals its baseline count as exceedances (conservative).
> - The DSR is reported on each variant's own months; its Stage 7 use should fix a common start.
> - The common sample starts 2012-06-29 (one month later than expected; S1 EM and Combined).
> - A rerun of notebook 08 replaces its own `S4-` rows in `variant_log.csv`.
>
> **Possible Stage 7 primary-set candidates (not a freeze, D4.14).**
> - **Baselines:** the unscaled and vol-targeted baselines, required as comparators.
> - **R1 Combined (S4-003):** the only variant positive against the unscaled baseline in both periods under both cost models (+0.109/+0.078 discovery, +0.187/+0.204 validation). Clear mechanism (carry per unit of own risk). Weak discovery evidence ($q$ 0.86/0.93).
> - **W1 Combined (S4-021):** positive in both periods under D2.1 0.5x (+0.029, +0.223) but not under D2.2 1x in discovery (−0.021), so it is cost-dependent. A secondary candidate at most.
> - **S3 G10/Options (S4-017, S4-018):** the best risk forecast, with GFC protection, but no Sharpe or ES gain. A candidate only if Stage 7 is meant to test the risk channel directly.
> - **Not recommended:** triggers (no stable grid region; false-trigger rates of 44–100%) and R3 (clearly negative on Options).

## 9. Items for Theo's judgment

1. **The Stage 7 primary set (D4.14).**
   - *Recommendation:* the two baselines plus at most R1 Combined, framed as a test of a weak prior, not a confirmed effect.
   - An alternative is to carry no Stage 4 variant forward and report Stage 4 as a null.
2. **DSR at the freeze.** Whether the Stage 7 DSR should use a common start date (recommended), because the own-months DSR favours variants that start after the GFC.
3. **Whether Stage 5 should revisit the scaling channel for crash months only.** Scaling and triggers helped in the GFC and COVID episodes but lost carry in recoveries. This is a description, not a proposal for new variants: any new variant would need pre-registration.
4. **D4.11 "Variants added to log".** To be filled: 192, running total 242.
5. **The notebook 08 rerun fix (`0cd6dcf`)** changed only the variant-log step and its text. Theo may want to record it as an interpretation of [P4.22] ("append" now means "append, replacing this notebook's own rows on rerun").
