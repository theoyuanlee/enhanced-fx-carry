# Artifact registry

Every output file, the notebook that produces it, the notebooks that consume it, and its status.
- **required:** later stages depend on it. Never delete.
- **reference:** documents a check or decision. Never delete.
- **temporary:** can be regenerated or removed.

When a rerun overwrites an output that may be needed for comparison, the old file is renamed with the suffix `__v{N}_{YYYYMMDD}`, and the change is recorded in the table below.

## Interim data (`data/interim/`, local only, gitignored; built by notebook 00, read only by notebook 01)

Later stages must **not** read these files; they use `src.data.load_processed()`. Notebook 01 reads them with `src.data.load_interim()`.

| Path | Producer | Consumers | Status | Notes |
|---|---|---|---|---|
| `data/interim/fx_spot_forward_long.parquet` | 00_data_inventory | 01_data_cleaning | required | G10 + EM spot and forward points; 2,400,264 rows, 161 tickers |
| `data/interim/fx_options_long.parquet` | 00_data_inventory | 01_data_cleaning | required | G10 + EM options; 9,018,048 rows, 600 tickers |
| `data/interim/rates_long.parquet` | 00_data_inventory | 01_data_cleaning | required | 5 rate files; 613,267 rows, 136 tickers (90 post-sample rows dropped) |
| `data/interim/macro_long.parquet` | 00_data_inventory | 01_data_cleaning | required | 4 macro files; 179,088 rows, 40 tickers (16 post-sample rows and 34,998 rows of the 7 duplicate tickers removed) |

## Processed data (`data/processed/`, local only, gitignored; full sample to 2026-06-30, load with `src.data.load_processed`)

| Path | Producer | Consumers | Status | Notes |
|---|---|---|---|---|
| `data/processed/fx_daily.parquet` | 01_data_cleaning | Stage 1+ (baselines, costs, daily risk management) | required | spot and outright forwards in USD per foreign; bid/mid/ask/last; `bid_ask_crossed` flag |
| `data/processed/fx_month_end.parquet` | 01_data_cleaning | Stage 1+ (monthly signals and returns) | required | month-end values with `source_date`, `is_fallback` |
| `data/processed/options_daily.parquet` | 01_data_cleaning | Stage 3+ (option signals) | required | ATM vol, aligned and raw RR, BF |
| `data/processed/macro_daily.parquet` | 01_data_cleaning | Stage 3+, Stage 6 | required | 37 de-duplicated daily series; FEDL01 and SOFR lagged 1 day |
| `data/processed/macro_monthly.parquet` | 01_data_cleaning | Stage 3+ | required | month-end daily series plus lagged CPI, M2 and GDP with `_ref_period` columns |
| `data/processed/rates_daily.parquet` | 01_data_cleaning | reference (CIP checks) | reference | 136 rate series, tidy, with currency, rate type and tenor |
| `data/processed/{fx_daily,fx_month_end,options_daily,macro_daily,macro_monthly,rates_daily}__v1_20261218.parquet` | 01_data_cleaning (Stage 0, before Revision 1) | 01_data_cleaning (regression check) | reference | pre-Revision-1, kept for the regression check |
| `data/processed/carry_month_end.parquet` | 02_baseline_carry | 03_vol_targeting_baseline, Stage 2+ | required | month-end spot, 1M forward, carry, PX_LAST flags, `source_date`; `date` = formation month-end; pre-evaluation only |
| `data/processed/currency_returns_monthly.parquet` | 02_baseline_carry | 03_vol_targeting_baseline, Stage 2+ | required | monthly log excess returns with `formation_date`, D1.7 `early_exit` and `exit_date`; `date` = realization month-end; pre-evaluation only |
| `data/processed/currency_returns_daily.parquet` | 03_vol_targeting_baseline | Stage 2+ (daily risk, Stage 3 targets, Stage 6) | required | D1.5 daily returns (spot change + carry accrual) with flags; `date` = day of realization; pre-evaluation only |
| `data/processed/half_spreads_daily.parquet` | 04_transaction_costs (Step 4) | Stage 4+ (costs of every strategy) | required | daily quoted and effective log half-spreads per currency × component (`spot`, `points`, `forward`), with status, replacement reason and window (D2.4, P2.5); `date` = day of the quote; pre-evaluation only |
| `data/processed/position_costs_monthly.parquet` | 04_transaction_costs (Step 6) | docs, Stage 4 (checks) | reference | D2.1 cost per held position of the 8 baselines; `date` = realization date $t+1$, `formation_date` = $t$ |
| `data/processed/currency_risk_targets_monthly.parquet` | 05_targets_and_features | 07, Stage 4+ (currency risk targets) | required | log RV, downside semi-vol and monthly log return per currency; `date` = realization $t+1$; daily inputs after the D3.2 bad-print rule |
| `data/processed/currency_har_regressors.parquet` | 05_targets_and_features | 07, Stage 4+ | required | currency HAR terms (log RV over 5, 21, 63 weekdays); `date` = formation $t$ |
| `data/processed/option_signals_month_end.parquet` | 05_targets_and_features | 07, Stage 4+ (option signals) | required | ATM, aligned RR25, BF25, VRP at 1M and 3M on the FX source date (P3.6); `date` = formation $t$ |
| `data/processed/macro_features_monthly.parquet` | 05_targets_and_features | 06, Stage 4+ (macro signals) | required | 29 D3.4 features plus AFD per universe, raw and rolling z-scores (min 24 and 12); `date` = formation $t$ |
| `data/processed/portfolio_option_aggregates.parquet` | 05_targets_and_features | 06, Stage 4+ | required | long-minus-short spread and level of each option signal for the 4 unscaled baselines, z-scores, coverage (D3.5); `date` = formation $t$ |
| `data/processed/currency_dollar_neutral_tail_monthly.parquet` | 07_cross_sectional_regressions (Step 3c, Stage 4 H1) | docs | reference | dollar-neutral return and tail indicator per currency (D3.26, D4.13); `date` = realization $t+1$ |
| `data/processed/strategy_weights.parquet` | 08_signal_to_strategy | Stage 5+ (overlays, attribution), Stage 7 | required | long weights of S4-001 to S4-052 and the baselines; `date` = formation $t$ |
| `data/processed/strategy_grid_returns_monthly.parquet` | 08_signal_to_strategy | docs | reference | gross, cost and net returns of the 160 trigger-grid cells, discovery only; `date` = realization $t+1$ |
| `data/processed/momentum_weights.parquet` | 09_momentum | Stage 7 (possible candidates), docs | required | signed non-zero weights of S5-001 to S5-012 (MOM1, MOM12, B1 netted blends) and, since Stage 5b, S5-013 to S5-015 (REV12 = minus MOM12); `date` = formation $t$ |
| `data/processed/momentum_scores.parquet` | 09_momentum | docs | reference | MOM1 and MOM12 scores per currency (D5.2); `date` = formation $t$ |
| `data/processed/daily_rm_scale_paths.parquet` | 11_daily_risk_management | docs, Stage 7 | required | in-force scale per Stage 6 variant × currency × return day (S6-001 to S6-042 since Stage 6b); `date` = return day (load guard applies) |
| `data/processed/daily_rm_trades.parquet` | 11_daily_risk_management | docs, Stage 7 | required | currency-level intra-month trades of the S6 variants (30 in Stage 6, 42 since Stage 6b) with the spreads charged (D6.8, D6.9); `date` = execution day |

## Tables (`outputs/tables/`)

| Path | Producer | Consumers | Status | Notes |
|---|---|---|---|---|
| `inventory_files.csv` | 00_data_inventory | docs | reference | one row per raw file |
| `series_master.csv` | 00_data_inventory | 01_data_cleaning (rate labels), docs, every stage | required | one row per ticker (937): category, description, currency, instrument, delta, tenor, fields, dates, coverage, frequency, units, source file, identification confidence |
| `inventory_fx.csv` | 00_data_inventory | 01_data_cleaning, docs | reference | per currency: tickers, quote direction, forward type, bid/ask shares (kept: adds bid/ask shares and per-tenor dates) |
| `inventory_options.csv` | 00_data_inventory | docs | reference | per currency: pattern, instruments, tenors, dates (kept: per-instrument and per-tenor dates) |
| `inventory_macro_rates.csv` | 00_data_inventory | docs | reference | identification evidence and confidence of the 176 macro and rate tickers (kept: adds the identification reasoning); Revision 1 version has one row per ticker and a `source_file` column |
| `macro_duplicates.csv` | 00_data_inventory (Revision 1; previously 01_data_cleaning) | docs | reference | comparison of the 7 duplicated macro tickers, pre-evaluation |
| `variant_log.csv` | setup; Stage 1: 02_baseline_carry (S1-001 to S1-028), 03_vol_targeting_baseline (S1-029 to S1-050); Stage 4: 08_signal_to_strategy (S4-001 to S4-192); Stage 5: 09_momentum (S5-001 to S5-015) | every stage | required | header only in Stage 0; 50 Stage 1 variants (P1.10); 192 Stage 4 variants (52 pre-registered, 140 grid); 12 Stage 5 variants (pre-registered; notebook 10 logged none, D5.10); 3 Stage 5b variants S5-013 to S5-015 (REV12, `grid`, `ex-post`, D5.15); running total 257. Each producing notebook replaces only its own rows; notebook 08 does so in place (`stats.replace_own_rows`, Stage 5b) |
| `forward_point_scales.csv` | 01_data_cleaning | Stage 1, docs | required | scale, implied vs policy differentials, CIP gaps and verdict per family × tenor |
| `ndf_mapping_check.csv` | 01_data_cleaning | docs | reference | NDF ticker → currency tests |
| `currency_metadata.csv` | 01_data_cleaning | Stage 1+ (universes) | required | `group`, `inclusion_rule`, regime flags, scales; `include_from`, `include_to`, `options_from`, `robustness_checks` (Revision 1); Revision 2 renames `proposed_group`/`proposed_inclusion_rule` and sets THB from 2009-07-31 |
| `currency_metadata__v2_20261218.csv` | 01_data_cleaning (Revision 1) | none | reference | Revision 1 version (THB from 2008-05-30, columns `proposed_group`, `proposed_inclusion_rule`); the pre-Revision-1 version is in git history |
| `thb_gap_monthly.csv` | 01_data_cleaning | docs, decision D0.11 | reference | THB onshore/offshore gap $G_m$ at 3M and 1M, 2007-01 to 2009-12, the three-month condition, and `after_last_class_A` (Revision 2) |
| `cip_gap_monthly.csv` | 01_data_cleaning | docs, Stage 7 screen | reference | monthly CIP gap and deviation per currency, pre-evaluation (D0.12) |
| `cip_gap_episodes.csv` | 01_data_cleaning | 01_data_cleaning (THB rule), docs, decision D0.12, Stage 1 flags | reference | CIP gap episodes with proposed class A/B/C and `theo_decision` (Revision 2) |
| `stale_runs_fx.csv` | 01_data_cleaning | Stage 1 (data-quality flags) | reference | runs of 5+ identical values, pre-evaluation |
| `known_event_checks.csv` | 01_data_cleaning | docs | reference | historical event sign checks |
| `rr_sign_checks.csv` | 01_data_cleaning | docs | reference | aligned RR in 2008 and 2020 risk-off episodes |
| `options_coverage.csv` | 01_data_cleaning | Stage 3, docs | reference | first and last date and coverage per currency × instrument × tenor |
| `month_end_fallbacks.csv` | 01_data_cleaning | Stage 1 | reference | fallback and missing month-ends per currency |
| `inventory_series__v1_20261218.csv` | 00_data_inventory (Stage 0) | none | reference (superseded by `series_master.csv`) | 2,466 ticker × field rows |
| `rates_metadata__v1_20261218.csv` | 01_data_cleaning (Stage 0) | none | reference (superseded by `series_master.csv`) | rate identification and cessation; now produced once in notebook 00 |
| `inventory_macro_rates__v1_20261218.csv` | 00_data_inventory (Stage 0) | none | reference (old version of `inventory_macro_rates.csv`) | 183 rows (ticker × source file); replaced by the one-row-per-ticker version |
| `universe_sizes.csv` | 02_baseline_carry | docs | reference | universe sizes at six formation dates; matches Stage 0 |
| `zero_spread_counts.csv` | 02_baseline_carry | Stage 2 | required | pre-evaluation days with bid = ask, spot and 1M forward, per currency (P1.15) |
| `krw_thin_months.csv` | 02_baseline_carry | docs | reference | KRW fallbacks, missing month-ends, sit-outs and early exits in the two thin windows (H3) |
| `baseline_weights.csv` | 02_baseline_carry | 03_vol_targeting_baseline, Stage 2 (turnover, costs) | required | unscaled weights per universe; `formation_date`; weights and legs only |
| `baseline_returns_monthly.csv` | 02_baseline_carry | 03_vol_targeting_baseline (cross-check), Stage 2+ | required | unscaled gross portfolio returns per universe; `realization_date` |
| `baseline_performance.csv` | 02_baseline_carry | stage summary | reference | metrics per universe × period (P1.3), full sample from 2007-02 |
| `portfolio_composition.csv` | 02_baseline_carry | docs | reference | share of months long / short per currency and universe |
| `stress_episodes.csv` | 02_baseline_carry | docs | reference | D1.10 episodes, unscaled |
| `benchmark_comparison.csv` | 02_baseline_carry | docs | reference | correlations and metrics vs DBHVG10U, DBHVBUSI, FXCTEM8 (DB indices up to 2020-02) |
| `k_grid_discovery.csv` | 02_baseline_carry | docs, Stage 7 multiple-testing count | reference | full k grid on discovery (D1.3) |
| `robustness_checks.csv` | 02_baseline_carry | docs | reference | D1.8 checks, unscaled, vs main |
| `stage1_variant_metrics.csv` | 02_baseline_carry and 03_vol_targeting_baseline | Stage 7 (variant counts, deflated Sharpe) | required | full metrics per variant ID and period |
| `daily_identity_check.csv` | 03_vol_targeting_baseline | docs | reference | D1.5 identity: counts per currency and cause (no return levels) |
| `daily_identity_mismatches.csv` | 03_vol_targeting_baseline | docs | reference | the 69 mismatching currency-months with difference, cause and source dates |
| `vol_forecasts.csv` | 03_vol_targeting_baseline | Stage 2 (scaled turnover), Stage 4/5 (comparison) | required | $\hat\sigma_t$, $s_t$, cap and short-history flags per universe and method; `formation_date` |
| `vol_target_weights.csv` | 03_vol_targeting_baseline | Stage 2 (costs) | required | scaled weights $s_t w_t$; `formation_date` |
| `vol_target_returns_monthly.csv` | 03_vol_targeting_baseline | Stage 2+ | required | vol-targeted gross returns per universe from 2007-05; `realization_date` |
| `vol_target_performance.csv` | 03_vol_targeting_baseline | stage summary | reference | scaled vs unscaled on the common sample |
| `vol_target_stress_episodes.csv` | 03_vol_targeting_baseline | docs | reference | D1.10 episodes, scaled vs unscaled |
| `vol_target_robustness_checks.csv` | 03_vol_targeting_baseline | docs | reference | D1.8 checks, vol-targeted, each with its own $\sigma^*$ |
| `vol_forecast_vs_realized.csv`, `vol_forecast_vs_realized_monthly.csv` | 03_vol_targeting_baseline | Stage 3 (risk targets) | reference | forecast vs realized volatility, summary and month by month |
| `variance_ratios.csv`, `daily_autocorrelations.csv`, `lead_lag_correlations.csv` | 03_vol_targeting_baseline (Step 6b, Stage 2) | Stage 3 (risk targets), Stage 6 (daily triggers) | reference | daily-vs-monthly volatility diagnostic: VR(q) with Lo-MacKinlay z*, autocorrelations lags 1-21, lead-lag correlations; pre-evaluation, per subperiod |
| `quoted_spread_counts.csv` | 04_transaction_costs (Step 2) | Stage 2 summary | reference | counts of observed, zero, negative and missing spot and points quotes per currency, pre-evaluation |
| `zero_spread_diagnosis.csv` | 04_transaction_costs (Step 3) | Stage 2 (D2.4 treatment), Theo's decision | required | D2.4 artifact categories per currency × component, with the 80% verdict; ILS points fail |
| `zero_spread_diagnosis_days.csv` | 04_transaction_costs (Step 3) | Stage 2 (D2.4 treatment) | reference | one row per zero-spread day with the five category flags; no quote values |
| `spread_replacements.csv` | 04_transaction_costs (Step 4) | docs | reference | counts of replaced and unresolved days per currency, component, reason and window |
| `half_spreads_monthly_by_group.csv` | 04_transaction_costs (Step 5) | docs, gate review | reference | monthly cross-sectional mean and median effective half-spread, G10 vs EM, spot and forward |
| `half_spreads_by_currency.csv` | 04_transaction_costs (Step 5) | docs, gate review | reference | median effective half-spreads per currency, discovery and validation |
| `spread_break_2016.csv` | 04_transaction_costs (Step 5b) | Theo's decision | reference | quoted half-spreads before vs after the 2016-09-21 spot quote break |
| `cost_breakeven.csv` | 04_transaction_costs (Step 8) | Stage 4+ (comparison) | required | break-even multipliers and round-trip costs; Sharpe at 0.5x, 1x, 2x |
| `cost_by_currency.csv`, `cost_by_component.csv` | 04_transaction_costs (Step 9) | docs | reference | D2.1 cost decomposition by currency and by component |
| `fixed_cost_levels.csv` | 04_transaction_costs (Step 11) | docs | reference | D2.5 fixed half-spreads per currency (discovery medians) |
| `net_stress_episodes.csv` | 04_transaction_costs (Step 12) | docs | reference | D1.10 episodes, gross and net under D2.1, D2.2, D2.5 |
| `net_returns_monthly.csv` | 04_transaction_costs | Stage 4+ (net hurdles) | required | monthly gross, cost and net returns per universe × variant × scenario; `realization_date` |
| `net_performance.csv` | 04_transaction_costs | Stage 4+ (net hurdles) | required | P1.3 metrics per universe × variant × sample × scenario × period, with mean cost and gross exposure |
| `ewma_discovery.csv` | 03_vol_targeting_baseline | docs | reference | EWMA vs sample covariance, discovery only (P1.7) |
| `bad_prints.csv` | 05_targets_and_features | docs | reference | the 6 D3.2 hits (4 known cases, PEN 2010-10-19, THB 2007-04-13) with $\hat\sigma$ and ratio |
| `portfolio_risk_targets_monthly.csv` | 05_targets_and_features | 06, Stage 4+ (H5 risk targets) | required | plain RV (primary since Stage 3b, D3.17), two-day RV (robustness), downside semi-vol of the 4 unscaled baselines; `realization_date`. Values unchanged in Stage 3b |
| `portfolio_har_regressors.csv` | 05_targets_and_features | 06, Stage 4+ | required | portfolio HAR terms (plain primary since Stage 3b, two-day robustness), D1.6 reference forecast, carry spread; `formation_date` |
| `portfolio_abs_tail_targets_monthly.csv` | 05_targets_and_features (Stage 3b) | 06, Stage 4+ | required | absolute return and lower-10% tail indicators (discovery and expanding thresholds) of the 4 unscaled baselines (D3.19); `realization_date` |
| `tail_thresholds.csv` | 05_targets_and_features (Stage 3b) | 06, 07, docs | reference | 10th-percentile thresholds per currency and portfolio: discovery (fixed) and expanding (first, 2018-06-29, 2021-06-30) |
| `risk_target_summary.csv` | 05_targets_and_features | docs | reference | summary statistics of the RV targets by level and period |
| `option_alignment_counts.csv` | 05_targets_and_features | docs | reference | option signals on the source date, on fallback days, missing (P3.6) |
| `option_month_end_screen.csv` | 05_targets_and_features | docs | reference | per-currency range of the month-end option signals |
| `portfolio_option_coverage.csv` | 05_targets_and_features | docs | reference | option coverage of each portfolio leg (D3.5) |
| `macro_feature_summary.csv` | 05_targets_and_features | 06, Stage 4+ | required | feature list with transformation, units, first dates, mechanism notes (D3.4); `tier` column removed in Stage 3b (D3.18) |
| `macro_feature_correlations.csv` | 05_targets_and_features | 06 | reference | correlations of the 29 primary z24 features (discovery) |
| `ts_insample_results.csv` | 06_timeseries_regressions | 07, Stage 4 (signal choice) | required | every in-sample time-series regression (1,036 since Stage 3b), with BH and Holm in the families H2-IS, H3TS-IS (plain RV) and H3TS-ABS; the two-day rows carry BH and Holm within their own set |
| `ts_oos_results.csv` | 06_timeseries_regressions | 07, Stage 4 | required | every out-of-sample comparison (since Stage 3b: 296 primary on plain RV, 148 two-day robustness, 12 reference rows): $R^2_{OOS}$, Clark-West, MSE, QLIKE |
| `ts_tail_descriptive.csv` | 06_timeseries_regressions (Stage 3b) | docs | reference | portfolio tail rate in the top and bottom tercile of each feature, both thresholds (D3.19, descriptive) |
| `contemporaneous_exposures.csv` | 06_timeseries_regressions (Stage 3b) | docs, Stage 4 | reference | same-month exposures of the 4 portfolios to 6 market moves, univariate and all six, discovery and validation (D3.20) |
| `fm_results.csv` | 07_cross_sectional_regressions | Stage 4 (signal choice) | required | every Fama-MacBeth test (primary, rank, 3M, all-in, semi-vol; from Stage 3b the H3CS-ABS and H3CS-TAIL families and the expanding-threshold tail robustness), with BH and Holm in the families; since Stage 4 (H1) 27 dollar-neutral tail robustness rows (D3.26), 298 rows |
| `fm_coefficients_monthly.csv` | 07_cross_sectional_regressions | docs, Stage 4 | reference | monthly cross-sectional coefficients of the 51 primary tests; `formation_date` = month of the cross-section |
| `panel_results.csv` | 07_cross_sectional_regressions | docs | reference | panel OLS with month FE and with month + currency FE; two-way clustered se, wild cluster bootstrap p; from Stage 3b also spec (a) for the absolute-return and tail targets (column `target`) |
| `fm_reference_carry_slope.csv` | 07_cross_sectional_regressions | docs | reference | classic carry slope on the full G10, EM and Combined universes; from Stage 3b also rank and z-score carry and EM without the top-carry currency (column `carry_measure`, D3.21) |
| `stage3_hypothesis_summary.csv` | 07_cross_sectional_regressions | Stage 4, docs | required | D3.11 gate table: H1, H2, H3-CS, H3-TS side by side; since Stage 3b H3-TS on plain RV, plus secondary-target rows (H3TS-ABS, H3CS-ABS, H3CS-TAIL) and one two-day robustness row (column `row_type`); since Stage 4 (H1) one `robustness: dollar-neutral tail (D3.26)` row, 33 rows |
| `test_log.csv` | 06_timeseries_regressions, 07_cross_sectional_regressions, 10_lasso_vol_forecast | Stage 4+ (running test count) | required | one row per Stage 3 test (D3.9), including robustness, secondary and reference rows; since Stage 3b written with `stats.write_test_log_rows`, so 06 and 07 can each be rerun alone; no `tier` or `bh_q_core_only` columns (D3.18); since Stage 4 (H1) 27 more notebook 07 rows (2,196 rows); Stage 5 adds 44 notebook 10 rows (H3TS-LASSO 8, H2-LASSO 8, 28 reference; 2,240 rows) |
| `ts_insample_results__v1_20261220.csv`, `ts_oos_results__v1_20261220.csv`, `test_log__v1_20261220.csv` | 06_timeseries_regressions (Stage 3) | docs | reference (superseded by the Stage 3b files) | Stage 3 versions: two-day RV primary, tiers, core-only BH |
| `fm_results__v1_20261220.csv`, `panel_results__v1_20261220.csv`, `fm_reference_carry_slope__v1_20261220.csv`, `stage3_hypothesis_summary__v1_20261220.csv` | 07_cross_sectional_regressions (Stage 3) | 07 (regression check), docs | reference (superseded by the Stage 3b files) | Stage 3 versions, kept for the Stage 3b regression check |
| `fm_results__v2_20261220.csv`, `test_log__v2_20261220.csv`, `stage3_hypothesis_summary__v2_20261220.csv` | 07_cross_sectional_regressions (Stage 3b) | 07 (Step 3c regression check), docs | reference (superseded by the Stage 4 H1 files) | Stage 3b versions, before the 27 D3.26 rows and the one summary row were added |
| `strategy_returns_monthly.csv` | 08_signal_to_strategy | Stage 5+, Stage 7 | required | monthly gross, cost and net returns of S4-001 to S4-052 and the 10 baselines, 4 scenarios; `realization_date` = $t+1$ |
| `strategy_scales.csv` | 08_signal_to_strategy | Stage 5+, Stage 7 | required | $\hat\sigma_t$, $s_t$, cap binding, status, `n_train` of the scaling, trigger and grid variants; `formation_date` = $t$ |
| `strategy_metrics.csv` | 08_signal_to_strategy | Stage 5+, Stage 7, docs | required | metrics per variant × scenario × period × sample (own, common) × basis (native, matched vs each baseline), with DSR |
| `strategy_tests.csv` | 08_signal_to_strategy (Stage 4 rows), 09_momentum (S5 rows, appended) | Stage 5+, Stage 7 (freeze), docs | required | Ledoit-Wolf Sharpe-difference and matched-vol ES95 / MDD bootstrap tests with BH and Holm per family × decision scenario (D4.9, D4.11); 2,880 Stage 4 rows + 108 Stage 5 rows (H6-SR, H6-ES, D5.6) = 2,988. Since Stage 5b notebook 08 replaces only its `S4-` rows in place (`stats.replace_own_rows`), so 08, 09 and 10 can each be rerun alone |
| `strategy_tests__v1_20261222.csv`, `strategy_verdicts__v1_20261222.csv` | 08_signal_to_strategy (Stage 4) | 09_momentum (check 10), docs | reference | Stage 4 versions (2,880 and 80 rows), kept before notebook 09 appended its rows |
| `strategy_verdicts.csv` | 08_signal_to_strategy (Stage 4 rows), 09_momentum (S5 rows, appended) | Stage 7 (freeze), docs | required | D4.10 verdict per variant × claim: 80 Stage 4 + 12 Stage 5 (H6, D5.6) = 92, all `not supported`; column `h6_full` added in Stage 5 (empty for Stage 4 rows); notebook 08 replaces its rows in place since Stage 5b |
| `trigger_grid_summary.csv` | 08_signal_to_strategy | docs | reference | the full 160-cell trigger grid against the unscaled baseline, discovery (D4.5) |
| `strategy_stress_episodes.csv` | 08_signal_to_strategy | docs | reference | cumulative return, worst month and drawdown in the six D1.10 episodes, native and matched |
| `forecast_diagnostics.csv` | 08_signal_to_strategy | docs | reference | forecast vs realized volatility at portfolio level (D1.6, S1, S2, S3) and currency level ($\sigma^{RV}$, $\sigma^{ATM}$) |
| `stage4_variant_metrics.csv` | 08_signal_to_strategy | docs | reference | metrics of the 192 Stage 4 variants per period and scenario (source of the `variant_log.csv` key metrics) |
| `har_forecast_coefficients.csv` | 08_signal_to_strategy | docs | reference | S1 HAR coefficients, residual variance, forecast and `n_train` per formation date and portfolio |
| `momentum_scores_summary.csv` | 09_momentum | docs | reference | first score date, valid count and dropped counts per window and currency (P5.2) |
| `momentum_returns_monthly.csv` | 09_momentum | Stage 7 (possible candidates; REV12 in the secondary set), docs | required | monthly gross, cost and net returns of S5-001 to S5-012 and the 6 carry baselines (G10, EM, Combined), 4 scenarios, then (Stage 5b) the REV12 rows S5-013 to S5-015 appended at the end; `realization_date` = $t+1$ |
| `momentum_metrics.csv` | 09_momentum | Stage 7, docs | required | metrics as `strategy_metrics.csv` for the S5 variants and the carry baselines (own and common samples; native and matched); 720 Stage 5 rows, then 144 REV12 rows (Stage 5b) |
| `momentum_timing_diagnostic.csv` | 09_momentum (Step 10b, Stage 5b) | docs, Stage 5b summary | reference | MOM1 timing diagnostic (P5.28, D5.15, ex post): Table 1 conditional exposure of MOM1 and MOM12 to carry by the sign of the previous carry month; Table 2 crash months split the same way; long format with a `table` column |
| `momentum_vs_carry.csv` | 09_momentum | docs | reference | return correlation, score-carry Spearman and position overlap of MOM1 and MOM12 with carry (D5.5) |
| `momentum_crash_months.csv` | 09_momentum | docs | reference | carry crash and rebound months with the net returns of carry, momentum and the blends (D5.5) |
| `momentum_crash_summary.csv` | 09_momentum | docs | reference | mean net return, hit rate and momentum-carry correlation in crash, rebound and other months (extra table beyond P5.10) |
| `momentum_stress_episodes.csv` | 09_momentum | docs | reference | D1.10 episodes for carry, momentum and the blends, native and matched (D5.5) |
| `lasso_forecasts.csv` | 10_lasso_vol_forecast | docs, Stage 7 (reference) | required | expanding-window forecasts of LASSO, Elastic Net, control, historical mean and best single feature per formation date, portfolio and target, with lambda, l1_ratio, selection count, residual variance and status |
| `lasso_coefficients.csv` | 10_lasso_vol_forecast | docs | reference | non-zero standardized coefficients per window (numerical zeros removed) |
| `lasso_oos_results.csv` | 10_lasso_vol_forecast | Stage 7 (test count), docs | required | out-of-sample R2, Clark-West, MSE and QLIKE of every comparison (H3TS-LASSO, H2-LASSO, reference rows) with BH and Holm |
| `lasso_selection_frequency.csv` | 10_lasso_vol_forecast | docs | reference | share of out-of-sample windows with a non-zero coefficient (LASSO, Elastic Net) or chosen (best single), per feature (gate item, D5.8) |
| `lasso_missing_fills.csv` | 10_lasso_vol_forecast | docs | reference | number of missing z-scores set to 0 per feature and portfolio (D5.7) |
| `daily_rm_returns_monthly.csv` | 11_daily_risk_management | Stage 7, docs | required | gross, cost, intra-month cost and net returns of the S6 variants, 6 baselines and the references (Stage 6b appends S6-031 to S6-042 and their 12 Stage 4 references after the Stage 6 rows), 4 scenarios; `realization_date` = $t+1$ |
| `daily_rm_decisions.csv` | 11_daily_risk_management | docs | reference | portfolio-level intra-month decisions (signal and execution days, decided scales, void flag) |
| `daily_rm_metrics.csv` | 11_daily_risk_management | Stage 7, docs | required | metrics per series × scenario × period × sample × basis, with intra-month cost, turnover and mean scale ([P6.11]) |
| `daily_rm_vt_2x2.csv` | 11_daily_risk_management | docs | reference | the D6.3 estimator × frequency table for vol targeting |
| `daily_rm_trigger_stats.csv` | 11_daily_risk_management | docs | reference | decisions, trades, delays, days at reduced scale, false triggers, D6.9 screen effect per variant and period ([P6.14]) |
| `daily_rm_spread_screen.csv` | 11_daily_risk_management | docs | reference | D6.9 extreme-quote hits on intra-month trade days |
| `daily_rm_lag_diagnostic.csv` | 11_daily_risk_management | docs | reference | same-close minus tradable Sharpe and matched ES95 (value of one day of lag; diagnostic, not tradable) |
| `daily_rm_crash_months.csv` | 11_daily_risk_management | docs | reference | D6.13 crash and episode months: baseline loss, previous month, worst day, each rule's first execution and net difference |
| `daily_rm_crash_summary.csv` | 11_daily_risk_management | docs | reference | D6.13 summaries by previous-month sign and worst-day share (discovery crash months) |
| `daily_rm_stress_episodes.csv` | 11_daily_risk_management | docs | reference | D1.10 episodes, native and matched (discovery lambda), for the pre-registered S6 variants, baselines and references |
| `stage6_variant_metrics.csv` | 11_daily_risk_management | docs | reference | native own-sample metrics of the S6 variants (as `stage4_variant_metrics.csv`; S6-031 to S6-042 appended in Stage 6b) |
| `daily_rm_cuts_by_year.csv` | 11_daily_risk_management (Stage 6b, [P6.27]) | docs | reference | cuts, re-entries and void decisions by calendar year of the signal day for VIX-D, the stop-loss variants and S6-031 to S6-042 (D6.18 (c)) |
| `strategy_tests__v2_20261222.csv`, `strategy_verdicts__v2_20261222.csv`, `variant_log__v2_20261222.csv` | 11_daily_risk_management ([P6.3]) | 11 (check 13), docs | reference | Stage 5b versions (2,988, 92 and 257 rows), kept before notebook 11 first wrote its `S6-` rows; `variant_log.csv` had no earlier copy |
| `strategy_tests__v3_20261222.csv`, `strategy_verdicts__v3_20261222.csv`, `variant_log__v3_20261222.csv` | 11_daily_risk_management (Stage 6b) | 11 (checks 14 and 19), docs | reference | Stage 6 versions (4,257, 104 and 287 rows), kept before the Stage 6b rerun appended S6-031 to S6-042 |
| `daily_rm_returns_monthly__v1_20261222.csv`, `daily_rm_decisions__v1_20261222.csv`, `daily_rm_metrics__v1_20261222.csv`, `daily_rm_trigger_stats__v1_20261222.csv`, `daily_rm_spread_screen__v1_20261222.csv`, `daily_rm_crash_months__v1_20261222.csv`, `daily_rm_crash_summary__v1_20261222.csv`, `daily_rm_stress_episodes__v1_20261222.csv`, `stage6_variant_metrics__v1_20261222.csv` | 11_daily_risk_management (Stage 6b) | 11 (check 14), docs | reference | Stage 6 versions of the nine tables that gain rows in Stage 6b; equal to the files of commit 2907804 |
| `freeze_candidates.csv` | 12_evaluation_checks (Stage 7a, [P7.5]) | 13_final_evaluation, docs | required | the 18 Stage 7 series (D7.3 primary, D7.4 secondary, baselines) with specification, claim, family, required baselines, expected sign, statement recorded in advance, origin and mechanism |
| `freeze_families.csv` | 12_evaluation_checks (Stage 7a, [P7.5]) | 13_final_evaluation, docs | required | the three D7.6 families (EVAL-PRIMARY 7, EVAL-SECONDARY 9, EVAL-H3 10 tests per decision scenario), test methods, correction and verdict labels |
| `freeze_dsr.csv` | 12_evaluation_checks (Stage 7a, [P7.6]) | 14_summary, docs | required | deflated Sharpe ratios at the freeze (D7.7): 10 candidates and 6 baselines, 161 common months 2008-02 to 2021-06, N = 299, V = 0.002777 |
| `eval_check_fx_coverage.csv` | 12_evaluation_checks (Stage 7a, [P7.7]) | docs | reference | evaluation coverage of SPOT, FWD_1M, FWD_3M per code; month-end fallbacks and missing months |
| `eval_check_quotes.csv` | 12_evaluation_checks (Stage 7a, [P7.7]) | docs | reference | crossed quotes and PX_LAST inside / near the spread, evaluation against pre-evaluation |
| `eval_check_stale_runs.csv` | 12_evaluation_checks (Stage 7a, [P7.8]) | docs | reference | runs of 5+ identical PX_LAST on spot and rebuilt 1M and 3M points, evaluation against pre-evaluation, flags |
| `eval_check_scale_breaks.csv` | 12_evaluation_checks (Stage 7a, [P7.9]) | docs | reference | level and joint breaks of the implied 1M and 3M differentials at evaluation month-ends; 1M-3M correlation and gap |
| `eval_check_bad_prints.csv` | 12_evaluation_checks (Stage 7a, [P7.10]) | 13_final_evaluation, docs | reference | D3.2 hits dated 2021-06-30 or later (none in this run; header only) |
| `eval_check_zero_spread_diagnosis.csv` | 12_evaluation_checks (Stage 7a, [P7.11]) | 13_final_evaluation, docs | required | D2.4 diagnosis on the evaluation zero-spread days: 11 currency-components, all artifacts (treated as missing in Stage 7b) |
| `eval_check_trade_day_quotes.csv` | 12_evaluation_checks (Stage 7a, [P7.11]) | docs | reference | missing, zero or crossed quotes on the 60 evaluation month-end source dates per currency |
| `eval_check_spread_levels.csv` | 12_evaluation_checks (Stage 7a, [P7.11]) | docs | reference | median half-spreads, validation against evaluation, ratio and D2.9 flag |
| `eval_cip_gap_rate_coverage.csv` | 12_evaluation_checks (Stage 7a, [P7.12]) | docs | reference | coverage of every rate in the evaluation CIP screen (SOFR OIS, D7.8 OIS substitutes, Stage 0 local rates) |
| `eval_cip_gap_monthly.csv` | 12_evaluation_checks (Stage 7a, [P7.12]) | docs | reference | monthly CIP gap, deviation from the evaluation-period median, G' and screenable flags per currency and month |
| `eval_cip_gap_episodes.csv` | 12_evaluation_checks (Stage 7a, [P7.12]) | 13_final_evaluation, docs | required | the 10 evaluation CIP episodes with proposed class, cause, reason and re-entry month; `theo_decision` empty until Theo decides (D7.2) |
| `eval_check_options.csv` | 12_evaluation_checks (Stage 7a, [P7.13]) | docs | reference | 1M ATM availability at evaluation month-ends, cross-section sizes, stale runs in daily ATM vol |
| `eval_check_benchmarks.csv` | 12_evaluation_checks (Stage 7a, [P7.14]) | docs | reference | availability of the three carry benchmarks; DB indices frozen, FXCTEM8 live (no benchmark return) |
| `eval_check_membership.csv` | 12_evaluation_checks (Stage 7a, [P7.14]) | 13_final_evaluation, docs | reference | members and valid-carry counts per universe and evaluation month-end; months below 2k |
| `evaluation_regression_check.csv` | 13_final_evaluation (Stage 7b, [P7.21], [P7.22], [P7.26]) | docs | reference | 113 regression rows: every rebuilt series against the committed tables up to 2021-06 (all PASS) |
| `evaluation_returns_monthly.csv` | 13_final_evaluation (Stage 7b, [P7.23]) | 14_summary, docs | required | monthly gross, cost, intra-month cost and net returns of the 8 baselines and 10 candidates, 60 evaluation months × 5 scenarios |
| `evaluation_metrics.csv` | 13_final_evaluation (Stage 7b, [P7.23]) | docs | required | evaluation-period metrics per series × scenario × basis (native, matched against each baseline); `es95` (frozen metric) and `es95_worst3` (D7.6) |
| `evaluation_baselines.csv` | 13_final_evaluation (Stage 7b, [P7.23]) | 14_summary, docs | required | the 8 baselines: gross and net Sharpe (4 scenarios plus D2.1 2x), break-even multiplier, round-trip cost, FXCTEM8 comparison |
| `evaluation_tests.csv` | 13_final_evaluation (Stage 7b, [P7.24]) | 14_summary, docs | required | 165 test rows: EVAL-PRIMARY (7), EVAL-SECONDARY (9) per scenario, family `none` (Sharpe, matched MDD, ES90, R1 ES95); BH, Holm, direction |
| `evaluation_verdicts.csv` | 13_final_evaluation (Stage 7b, [P7.25]) | 14_summary, docs | required | one verdict per candidate (10; 0 confirmed), D7.1 reading (corrected in post-run fix 1), conditions per baseline and scenario |
| `evaluation_forecast_tests.csv` | 13_final_evaluation (Stage 7b, [P7.26]) | 14_summary, docs | required | EVAL-H3: 4 portfolio Clark-West tests and 6 Fama-MacBeth tests with BH, Holm, verdict (9 confirmed), Stage 3 comparison |
| `evaluation_stress_episodes.csv` | 13_final_evaluation (Stage 7b, [P7.27]) | 14_summary, docs | reference | the three D7.10 episodes per series × basis × scenario (gross, D2.1 0.5x) |
| `summary_hypotheses.csv` | 14_summary (Stage 7b, [P7.31]) | docs, README | reference | one row per hypothesis H1 to H7: tested in, discovery/validation result, evaluation result |
| `summary_logic_chain.csv` | 14_summary (Stage 7b, [P7.31]) | docs, README | reference | the seven logic-chain steps with pre-evaluation and evaluation evidence |
| `summary_totals.csv` | 14_summary (Stage 7b, [P7.31]) | docs, README | reference | project totals: variants, test and verdict rows before Stage 7, evaluation tests and verdicts |
| `summary_currency_contribution_monthly.csv` | 15_summary_support (summary stage, [P8.1] Table 1) | docs, summary write-up | reference | one row per universe × variant × formation month × held currency for the 8 baselines (S1-001 to S1-004, S1-029 to S1-032), 2007-02 to 2021-06 returns: scale, weight, carry, return, gross contribution, D2.1 0.5x and D2.2 1x cost, net contribution; sums to the portfolio values of `net_returns_monthly.csv` (D2.2 with the closing trades of Table 3) |
| `summary_currency_performance.csv` | 15_summary_support ([P8.1] Table 2) | docs, summary write-up | reference | one row per universe × variant × currency × period (discovery, validation, discovery+validation): holdings, carry and return by leg, hit rate, annualized gross/net/cost contributions (0 when not held) summing to `net_performance.csv`, shares, worst month |
| `summary_currency_costs_by_year.csv` | 15_summary_support ([P8.1] Table 3) | docs, summary write-up | reference | one row per universe × variant × currency × realization year: trade-day half-spreads (bp), months held, D2.1 0.5x and D2.2 1x cost in bp of portfolio return; sums to the annual cost in `net_returns_monthly.csv` |
| `summary_weights_all_baselines.csv` | 15_summary_support ([P8.1] Table 4) | docs, summary write-up | reference | weights of both variants of all four universes with the scale $s_t$, formation 2007-01 to 2021-06; unscaled rows identical to `baseline_weights.csv` |
| `summary_currency_performance_evaluation_descriptive.csv` | 15_summary_support ([P8.1] Part C) | docs, summary write-up | reference | Table 2 columns for the evaluation period 2021-07 to 2026-06 (weights rebuilt as in notebook 13, checked against `evaluation_returns_monthly.csv`); `descriptive_only = True`: no family, no test, no decision |

## Figures (`outputs/figures/`)

| Path | Producer | Status | Notes |
|---|---|---|---|
| `00_benchmarks_embi_pre_eval.png` | 00_data_inventory | reference | carry benchmarks and EMBI spread, pre-evaluation |
| `01_implied_differentials_pre_eval.png` | 01_data_cleaning | reference | implied 1M and 3M differentials at the chosen scales, pre-evaluation |
| `01_cip_gap_monthly_pre_eval.png` | 01_data_cleaning | reference | small multiples of the monthly 3M CIP gap deviation $d_m$ with episodes shaded (D0.12) |
| `01_pen_investigation.png` | 01_data_cleaning | reference | PEN implied differential vs policy differential |
| `01_php_investigation.png` | 01_data_cleaning | reference | PHP and PPN families vs PHIREF |
| `01_thb_onshore_offshore_gap.png` | 01_data_cleaning | reference | THB forward-implied vs THBFIX-implied differential and daily gap, 2007-2009; $T_{\text{THB}}$ = 2009-07-31, original 2008-05-30 dashed, class-A episodes shaded (D0.11) |
| `01_rr_alignment_2008.png` | 01_data_cleaning | reference | aligned 25D RR around 2008 |
| `01_coverage_heatmap_spot.png` | 01_data_cleaning | reference | availability, full sample |
| `01_coverage_heatmap_fwd_1m.png` | 01_data_cleaning | reference | availability, full sample (mid) |
| `01_coverage_heatmap_atm_vol_1m.png` | 01_data_cleaning | reference | availability, full sample |
| `01_coverage_heatmap_rr25_aligned_1m.png` | 01_data_cleaning | reference | availability, full sample |
| `02_funding_carry_2008.png` | 02_baseline_carry | reference | 1M carry of funding currencies, 2008-2009 (formation-dated) |
| `02_baseline_cumulative_drawdown_rolling_sharpe.png` | 02_baseline_carry | reference | three panels, unscaled baselines (realization-dated) |
| `02_baseline_cumulative.png`, `02_baseline_drawdown.png`, `02_baseline_rolling_sharpe.png` | 02_baseline_carry | reference | the same three panels as separate figures |
| `02_benchmarks.png` | 02_baseline_carry | reference | baselines vs benchmark indices, rescaled to the same discovery volatility |
| `02_k_grid_discovery.png` | 02_baseline_carry | reference | k grid metrics on discovery |
| `03_scale_over_time.png` | 03_vol_targeting_baseline | reference | $s_t$ per universe with cap-binding months |
| `03_scaled_vs_unscaled_cumulative_drawdown.png` | 03_vol_targeting_baseline | reference | cumulative returns and drawdowns, common sample |
| `03_forecast_vs_realized_vol.png` | 03_vol_targeting_baseline | reference | scatter of $\hat\sigma_t$ vs realized volatility of the same holdings |
| `03_variance_ratios.png` | 03_vol_targeting_baseline (Step 6b) | reference | VR(q) by subperiod for 9 currencies and the 4 held portfolios |
| `04_zero_spread_diagnosis.png` | 04_transaction_costs (Step 3) | reference | share of zero-spread days in at least one D2.4 category, per currency × component, with the 80% line |
| `04_half_spreads_over_time.png` | 04_transaction_costs (Step 5) | reference | monthly G10 vs EM effective half-spreads, spot and 1M forward, D1.10 episodes shaded |
| `04_gross_vs_net_cumulative.png` | 04_transaction_costs (Step 7) | reference | additive cumulative gross and net (D2.1, 1x) returns, 8 baselines, realization-dated |
| `04_cost_by_currency.png` | 04_transaction_costs (Step 9) | reference | annualized D2.1 cost contribution of the top 12 currencies per universe (unscaled, discovery) |
| `05_portfolio_risk_targets.png` | 05_targets_and_features | reference | plain (primary, D3.17) vs two-day RV of the 4 unscaled baselines over time |
| `05_macro_feature_correlations.png` | 05_targets_and_features | reference | correlation heatmap of the 29 primary features (discovery) |
| `06_insample_t_heatmap.png` | 06_timeseries_regressions | reference | in-sample t of each feature × portfolio: H2, H3 (plain RV) and H3TS-ABS |
| `06_oos_r2_heatmap.png` | 06_timeseries_regressions | reference | out-of-sample $R^2$ of each feature × portfolio, H2 and H3 (plain RV) |
| `06_pvalue_histograms.png` | 06_timeseries_regressions | reference | distribution of p-values in the 5 time-series families |
| `07_fm_t_heatmap.png` | 07_cross_sectional_regressions | reference | Fama-MacBeth t of each specification × group, H1 and H3-CS |
| `07_fm_cumulative_coefficients.png` | 07_cross_sectional_regressions | reference | cumulative monthly coefficients of the 4 signals, Pooled, H1 (a) and H3 (a) |
| `08_cumulative_net_by_universe.png` | 08_signal_to_strategy | reference | additive cumulative net (D2.1 0.5x) returns of the pre-registered variants and both baselines per universe, realization-dated |
| `08_scales_over_time.png` | 08_signal_to_strategy | reference | $s_t$ of S1, S2, S3 vs D1.6, D1.10 episodes shaded |
| `08_differences_forest.png` | 08_signal_to_strategy | reference | discovery ΔSharpe and ΔES95 (matched) with 90% intervals against both baselines, both cost models |
| `08_trigger_grid_heatmaps.png` | 08_signal_to_strategy | reference | ΔSharpe and ΔES95 of the trigger grid by threshold × reduced scale |
| `09_cumulative_net.png` | 09_momentum | reference | additive cumulative net (D2.1 0.5x) returns of carry, MOM1, MOM12 and the blends per universe, each from its own first month |
| `09_crash_rebound_months.png` | 09_momentum | reference | mean net returns of carry, momentum and the blends in carry crash and rebound months |
| `10_selection_frequency.png` | 10_lasso_vol_forecast | reference | heatmap of selection frequency per feature, portfolio, target and model |
| `10_forecast_vs_realized.png` | 10_lasso_vol_forecast | reference | realized log RV with the control, LASSO and Elastic Net forecasts per portfolio, 2014-01 to 2021-06 |
| `11_timing_engine.png` | 11_daily_risk_management | reference | D6.2 timeline of the worked example (VIX-D Combined, August 2011): VIX, decisions, in-force scales by return day |
| `11_cumulative_net.png` | 11_daily_risk_management | reference | additive cumulative net (D2.1 0.5x) returns of the pre-registered S6 variants and both baselines per universe, each from its own first month |
| `11_scales_in_episodes.png` | 11_daily_risk_management | reference | daily in-force portfolio scales of the four rules in Combined in 2008-09 to 2009-02, 2013-05 to 2013-08, 2015-01 and 2020-02 to 2020-04, with the baseline's cumulative daily return |
| `11_vt_2x2.png` | 11_daily_risk_management | reference | net Sharpe and matched ES95 of the D6.3 2×2 table, discovery and validation |
| `11_crash_month_differences.png` | 11_daily_risk_management | reference | per discovery crash month, each rule's net return minus its comparison baseline's (D2.2 1x) |
| `11_daily_triggers_extension.png` | 11_daily_risk_management (Stage 6b, [P6.28]) | reference | per universe, cumulative net (D2.1 0.5x) returns of the five daily triggers (VIX-D, FXV-D, EMBI-D, FCI-D, MDD-D) and their Stage 4 month-end versions, with the unscaled baseline |
| `12_implied_differentials_eval.png` | 12_evaluation_checks (Stage 7a, [P7.9]) | reference | implied 1M and 3M differentials at month-ends, 2021-06 to 2026-06, strategy currencies |
| `12_half_spreads_eval.png` | 12_evaluation_checks (Stage 7a, [P7.11]) | reference | monthly median quoted half-spreads by group (spot, 1M forward), 2016-01 to 2026-06, with 2016-09-21 and 2021-07-01 marked |
| `12_cip_gap_monthly_eval.png` | 12_evaluation_checks (Stage 7a, [P7.12]) | reference | CIP gap deviation d_m per currency, 2021-07 to 2026-06, with the ±1.5 pp band, episodes and not-screenable months |
| `13_cumulative_eval.png` | 13_final_evaluation (Stage 7b, [P7.28]) | reference | cumulative net (D2.1 0.5x) evaluation returns by universe: both baselines and the candidates (secondary dashed), stress episodes shaded |
| `13_test_intervals.png` | 13_final_evaluation (Stage 7b, [P7.28]) | reference | EVAL-PRIMARY and EVAL-SECONDARY estimates with 90% intervals, both decision scenarios, discovery estimates marked |
| `13_h3_replication.png` | 13_final_evaluation (Stage 7b, [P7.28]) | reference | EVAL-H3 t-statistics, Stage 3 against evaluation |
| `14_baselines_full_sample.png` | 14_summary (Stage 7b, [P7.31]) | reference | cumulative net (D2.1 0.5x) unscaled baselines 2007-02 to 2026-06 with the three periods shaded |
| `14_primary_three_periods.png` | 14_summary (Stage 7b, [P7.31]) | reference | primary claim estimates in discovery, validation and evaluation, with the evaluation 90% interval |
| `14_h3_replication.png` | 14_summary (Stage 7b, [P7.31]) | reference | portfolio R2_OOS and currency Fama-MacBeth t, Stage 3 against evaluation |
| `14_counts_by_stage.png` | 14_summary (Stage 7b, [P7.31]) | reference | variants, strategy-test rows and verdict rows by stage, with the Stage 7 evaluation rows |

## Summaries and documents

| Path | Producer | Status | Notes |
|---|---|---|---|
| `outputs/stage_0_summary.md` | Stage 0 | reference | stage summary for review, with a Revision 1 section |
| `outputs/stage_1_summary.md` | Stage 1 | reference | stage summary for review, with a proposed Stage 1 decision-log entry |
| `outputs/stage_2_summary.md` | Stage 2 | reference | stage summary for review, with the "Stopped at D2.4" record, Theo's ILS decision and a proposed Stage 2 decision-log entry |
| `outputs/stage_3_summary.md` | Stage 3 | reference | stage summary for review, with the hypothesis summary table and a proposed Stage 3 decision-log entry |
| `outputs/stage_3b_summary.md` | Stage 3b | reference | Stage 3 revision summary, with a proposed decision-log entry |
| `outputs/stage_4_summary.md` | Stage 4 | reference | stage summary for review: verdicts, gate statement, proposed Stage 4 decision-log entry and possible Stage 7 candidates |
| `notebooks/08_signal_to_strategy.ipynb` | Stage 4 | required | H4 and H5 strategies, costs, tests and verdicts (D4.1 to D4.14) |
| `outputs/stage_5_summary.md` | Stage 5 | reference | stage summary for review: H6 verdicts, the answer to Question B, proposed Stage 5 decision-log text |
| `notebooks/09_momentum.ipynb` | Stage 5 | required | currency momentum and the 50/50 carry-momentum blend, H6 tests and verdicts (D5.2 to D5.6) |
| `notebooks/10_lasso_vol_forecast.ipynb` | Stage 5 | required | LASSO and Elastic Net forecasts of portfolio risk and returns, out-of-sample tests, selection frequency, D5.10 condition (D5.7 to D5.10) |
| `notebooks/11_daily_risk_management.ipynb` | Stage 6 | required | intra-month risk management (Rules A, B, C), timing engine, intra-month costs, H7 tests and verdicts (D6.1 to D6.14); Stage 6b: the four other Stage 4 triggers checked daily (D6.19, Step 6b) and the corrected 2×2 reading (D6.18) |
| `outputs/stage_6_summary.md` | Stage 6 | reference | stage summary for review: H7 verdicts, 2×2 table, lag diagnostic, crash-month reading, proposed decision-log text D6.15 onward (2×2 reading corrected in Stage 6b, D6.18) |
| `outputs/stage_6b_summary.md` | Stage 6b | reference | Stage 6b summary: text corrections, the four daily triggers S6-031 to S6-042 (H7X), regression checks 14 to 19, proposed D6.20 |
| `notebooks/12_evaluation_checks.ipynb` | Stage 7a | required | freeze record, deflated Sharpe ratios and the evaluation-period data checks (D7.2, D7.7, D7.8); no evaluation-period return |
| `outputs/stage_7a_summary.md` | Stage 7a | reference | Stage 7a summary: check results, items for Theo's decision (CIP episode classes and flags), proposed D7.14 |
| `notebooks/13_final_evaluation.ipynb` | Stage 7b | required | the single evaluation run (D7.9 to D7.12): pre-unblinding commit `a997718`, run commit `1a9d1a6`, post-run fix 1 `28c2dff` |
| `notebooks/14_summary.ipynb` | Stage 7b | required | project summary from committed outputs (D7.12) |
| `notebooks/15_summary_support.ipynb` | summary stage ([P8.1]) | reference | per-currency contribution, performance, cost and weight tables of the 8 baselines (descriptive; no test, variant or decision); evaluation-period file descriptive only |
| `outputs/stage_7b_summary.md` | Stage 7b | reference | Stage 7b summary: commits, checks, Question A and B results, evaluation baselines, interpretations, proposed D7.15 |
| `docs/decision_log.md` | every stage (edited by Theo only) | required | Stage 0 entry; LOCKED by Theo; D0.11 and D0.12 results filled in Revision 1; D0.11 revised and D0.12 extended by Theo for Revision 2. Stage 1 results and D1.13 to D1.16 recorded by Theo; Stage 2 decisions D2.1 to D2.6 LOCKED; Stage 2 results, D2.7 to D2.12 (incl. D2.10: D2.1 at 0.5x primary, D2.2 at 1x alongside, D2.1 at 1x upper bound) and the D1.14 correction (6 of 9 early exits hit a held position) recorded by Theo; Stage 3 decisions D3.1 to D3.12 LOCKED; Stage 3 results and D3.13 to D3.22 recorded by Theo (incl. D3.17 plain-RV primary, D3.18 no tiers, D3.19 to D3.21 new targets and diagnostics) |
| `docs/handoff_notes.md` | chat (Theo and Claude) | required | working context between chats; rewritten at the end of each stage; not edited by Claude Code |
| `docs/discussion_log.md` | chat (Theo and Claude) | required | history of each stage's discussion; append-only; not edited by Claude Code |
| `docs/data_dictionary.md` | Stage 0, Stage 1 (Section 9), Stage 2 (Section 10), Stage 3 (Section 11), Stage 4 (Section 12), Stage 5 (Section 13), Stage 6 (Section 14), Stage 7a (Section 15), Stage 7b (Sections 16 and 17), summary stage (Section 18) | required | reference for all series and processed columns |
| `docs/methods_notes.md` | every stage | required | method entries |

## Version history

| Date | Path | Change |
|---|---|---|
| 2026-12-18 | all of the above | first version (Stage 0) |
| 2026-12-18 | `data/interim/*` | new (Revision 1): category files, decision D0.13 |
| 2026-12-18 | `series_master.csv` | new (Revision 1): one row per ticker |
| 2026-12-18 | `inventory_series.csv` → `inventory_series__v1_20261218.csv` | superseded by `series_master.csv` |
| 2026-12-18 | `rates_metadata.csv` → `rates_metadata__v1_20261218.csv` | superseded by `series_master.csv` (rate labels now produced in notebook 00) |
| 2026-12-18 | `inventory_macro_rates.csv` (v1 kept as `__v1_20261218`) | now one row per ticker (176) with `source_file`; identifications unchanged |
| 2026-12-18 | `macro_duplicates.csv` | producer moved from notebook 01 to notebook 00; content unchanged |
| 2026-12-18 | `currency_metadata.csv` | Revision 1: added `include_from`, `include_to`, `options_from`, `robustness_checks`; THB rule, flags and reason updated (D0.11) |
| 2026-12-18 | `thb_gap_monthly.csv`, `cip_gap_monthly.csv`, `cip_gap_episodes.csv`, `01_thb_onshore_offshore_gap.png`, `01_cip_gap_monthly_pre_eval.png` | new (Revision 1) |
| 2026-12-18 | `data/processed/*__v1_20261218.parquet` | Stage 0 panels renamed before the Revision 1 rerun, for the regression check |
| 2026-12-19 | `currency_metadata.csv` → `currency_metadata__v2_20261218.csv` | Revision 1 version kept as reference before the Revision 2 overwrite |
| 2026-12-19 | `currency_metadata.csv` | Revision 2: `proposed_group` → `group`, `proposed_inclusion_rule` → `inclusion_rule`; THB `include_from` and `options_from` 2009-07-31; THB `robustness_checks`, `reason`, `inclusion_rule` and `regime_flags` updated |
| 2026-12-19 | `cip_gap_episodes.csv` | Revision 2: new column `theo_decision`; other columns unchanged |
| 2026-12-19 | `thb_gap_monthly.csv` | Revision 2: new column `after_last_class_A`; other columns unchanged |
| 2026-12-19 | `series_master.csv` | Revision 2: `weekday_coverage_px_last` missing for the 4 non-daily series; 11 macro descriptions no longer repeat units (1 nested bracket, 10 "(index)" suffixes) |
| 2026-12-19 | `01_thb_onshore_offshore_gap.png` | Revision 2: main line at $T_{\text{THB}}$ = 2009-07-31, dashed 2008-05-30 (original rule, diagnostic), class-A episodes shaded |
| 2026-12-19 | `cip_gap_episodes.csv` | Stage 1 housekeeping (H1): `class_reason` of THB 2008-09 to 2009-04 updated to "approved class A by Theo (Revision 2); falls before T_THB = 2009-07-31". Only this cell changed; the old text is in git history |
| 2026-12-19 | `notebooks/01_data_cleaning.ipynb` | Stage 1 housekeeping (H2): Step F text now says the F/S ratio test is weak evidence; results unchanged. Regression check after the rerun: 0 differing cells |
| 2026-12-19 | Stage 1 outputs (`data/processed/carry_month_end.parquet`, `currency_returns_monthly.parquet`, `currency_returns_daily.parquet`; 23 tables and 10 figures listed above) | new (Stage 1, notebooks 02 and 03) |
| 2026-12-19 | `variant_log.csv` | Stage 1: 50 rows added (S1-001 to S1-050) |
| 2026-12-19 | `docs/data_dictionary.md` | Stage 1: Section 9 (new panels and date conventions); frozen DB benchmark note; fixed a broken `\text` in the THB `include_from` row |
| 2026-12-19 | `docs/methods_notes.md`, `docs/artifact_registry.md` | Stage 2 housekeeping (H2): daily carry accrual entry now says "left open for Stage 6"; registry rows for `decision_log.md` updated and rows for `handoff_notes.md` and `discussion_log.md` added |
| 2026-12-19 | `notebooks/03_vol_targeting_baseline.ipynb`, `src/stats.py` | Stage 2 housekeeping (H1): Step 6b variance-ratio diagnostic added; Step 6 and closing-summary text corrected. Rerun: no Stage 1 table or figure changed (`git diff --stat`) |
| 2026-12-19 | `variance_ratios.csv`, `daily_autocorrelations.csv`, `lead_lag_correlations.csv`, `03_variance_ratios.png` | new (Stage 2 housekeeping, notebook 03 Step 6b) |
| 2026-12-19 | `quoted_spread_counts.csv`, `zero_spread_diagnosis.csv`, `zero_spread_diagnosis_days.csv`, `04_zero_spread_diagnosis.png`, `notebooks/04_transaction_costs.ipynb` | new (Stage 2, run stopped at D2.4 after Step 3) |
| 2026-12-19 | `requirements.txt`, `README.md`, `docs/data_dictionary.md` | Stage 2: `holidays==0.111` pinned; notebook 04 added to the run order and notebook table; data dictionary Section 10 |
| 2026-12-19 | `src/backtest.py` | Stage 2: `effective_half_spreads`, `trade_day_half_spreads`, `full_round_trip_costs`, `trading_realistic_costs`, `net_returns`, `breakeven_multiplier` added; existing functions unchanged |
| 2026-12-19 | `notebooks/04_transaction_costs.ipynb` | Stage 2 resumed after Theo's ILS decision ("treat as missing"): Steps 4-13 added, including Step 5b (2016 spot quote break). Steps 1-3 outputs unchanged on rerun |
| 2026-12-19 | `data/processed/half_spreads_daily.parquet`, `position_costs_monthly.parquet`; `spread_replacements.csv`, `half_spreads_monthly_by_group.csv`, `half_spreads_by_currency.csv`, `spread_break_2016.csv`, `cost_breakeven.csv`, `cost_by_currency.csv`, `cost_by_component.csv`, `fixed_cost_levels.csv`, `net_stress_episodes.csv`, `net_returns_monthly.csv`, `net_performance.csv`; `04_half_spreads_over_time.png`, `04_gross_vs_net_cumulative.png`, `04_cost_by_currency.png` | new (Stage 2, notebook 04 Steps 4-13) |
| 2026-12-20 | `notebooks/04_transaction_costs.ipynb` | Stage 3 housekeeping (H1): D2.10 reading added (header, Steps 7, 8, 10, closing summary); statements about D2.1 at 1x labelled as the upper bound; new Step 7 table of Sharpe ratios under gross, D2.1 0.5x, D2.2 1x, D2.1 1x, read from `net_performance.csv` and checked against the freshly computed table. Rerun: no Stage 2 table or figure changed (`git diff --stat`) |
| 2026-12-20 | `docs/methods_notes.md` | Stage 3 housekeeping (H2): new entry "Quoted versus effective spreads and the 0.5x convention"; D2.10 notes in "Full round trip" and "Cost multipliers" |
| 2026-12-20 | `notebooks/02_baseline_carry.ipynb` | Stage 3 housekeeping (H3): one sentence in Step 3 on the D1.14 correction (markdown only, not rerun) |
| 2026-12-19 | `docs/methods_notes.md`, `docs/data_dictionary.md`, `README.md` | Stage 2: methods entries on the full-round-trip convention, FX swaps and NDF settlement, backward-looking replacement, multipliers and break-even; data dictionary Section 10 completed (panels, tables, 2016 quote break); README notebook table updated |
| 2026-12-19 | `outputs/stage_2_summary.md` | Stage 2: rewritten from the "Stopped at D2.4" report into the full stage summary |
| 2026-12-20 | `src/data.py`, `src/metrics.py`, `src/signals.py`, `src/stats.py`, `requirements.txt` | Stage 3 (Part A): bad-print rule, risk measures, z-scores and ranks, option signals, HAR regressors, regressions (OLS, Newey-West, Fama-MacBeth, two-way clustering, wild cluster bootstrap), out-of-sample tests, BH and Holm, the predictor-target pairing; existing functions unchanged; `statsmodels`, `scipy`, `patsy` pinned (statsmodels used only in sanity checks) |
| 2026-12-20 | Stage 3 notebook 05 outputs (5 processed panels, 9 tables, 2 figures listed above); `docs/outline.md` | new (Stage 3, notebook 05); outline Stage 3 notebook list updated for the rename to `05_targets_and_features` (P3.1) |
| 2026-12-20 | `ts_insample_results.csv`, `ts_oos_results.csv`, `test_log.csv`, `06_*.png` | new (Stage 3, notebook 06) |
| 2026-12-20 | `fm_results.csv`, `fm_coefficients_monthly.csv`, `panel_results.csv`, `fm_reference_carry_slope.csv`, `stage3_hypothesis_summary.csv`, `07_*.png`; `test_log.csv` | new (Stage 3, notebook 07); notebook 07 rows appended to the test log after the notebook 06 rows |
| 2026-12-20 | `docs/methods_notes.md`, `docs/data_dictionary.md`, `README.md` | Stage 3: methods entries (RV and two-day estimator, bad-print rule, HAR, rolling and cross-sectional z-scores, VRP, AFD, option aggregates, Newey-West, Fama-MacBeth, clustering and the wild bootstrap, out-of-sample tests, QLIKE, BH and Holm); data dictionary Section 11; README notebook table and status |
| 2026-12-20 | `src/signals.py`, `src/stats.py` | Stage 3b (Part A): `tail_threshold`, `tail_indicator`, `read_test_log`, `write_test_log_rows` added; existing functions unchanged |
| 2026-12-20 | `notebooks/05_targets_and_features.ipynb`; `macro_feature_summary.csv`; `05_portfolio_risk_targets.png`; new `portfolio_abs_tail_targets_monthly.csv`, `tail_thresholds.csv`, `data/processed/currency_abs_tail_targets_monthly.parquet` | Stage 3b: D3.17 text and figure labels (plain RV primary), tier column removed (D3.18), new Step 4b absolute-return and tail targets (D3.19). Regression check: all processed panels and all other notebook 05 tables unchanged |
| 2026-12-20 | `notebooks/06_timeseries_regressions.ipynb`; `ts_insample_results.csv`, `ts_oos_results.csv`, `test_log.csv`, `06_*.png`; new `ts_tail_descriptive.csv`, `contemporaneous_exposures.csv` | Stage 3b: H3-TS families on plain RV (D3.17), two-day set as robustness; tiers and core-only BH removed (D3.18); H3TS-ABS family and tail descriptives (D3.19); exposure regressions (D3.20). Stage 3 versions kept as `__v1_20261220`; H2 and the two-day rows reproduce them exactly |
| 2026-12-20 | `notebooks/07_cross_sectional_regressions.ipynb`; `fm_results.csv`, `panel_results.csv`, `fm_reference_carry_slope.csv`, `stage3_hypothesis_summary.csv`, `test_log.csv`, `07_*.png` | Stage 3b: H3CS-ABS and H3CS-TAIL families and their robustness (D3.19); rank and z-score carry slopes (D3.21); summary table rebuilt (plain-RV H3-TS, secondary-target and two-day rows); test log via `write_test_log_rows`. Stage 3 versions kept as `__v1_20261220`; every Stage 3 row reproduced exactly; `fm_coefficients_monthly.csv` unchanged |
| 2026-12-20 | `docs/methods_notes.md`, `docs/data_dictionary.md`, `README.md` | Stage 3b: two-day entry revised (now robustness, D3.17, literature context); new entries on the absolute return, the tail indicator and LPM, contemporaneous exposures, rank and z-score carry slopes; data dictionary Section 11 updated; README status and notebook table |
| 2026-12-20 | `outputs/stage_3b_summary.md` | new (Stage 3b); `stage_3_summary.md` kept unchanged as history |
| 2026-12-20 | `fm_results.csv`, `test_log.csv`, `stage3_hypothesis_summary.csv` → `__v2_20261220` | Stage 3b versions kept as reference before the Stage 4 H1 rerun of notebook 07 |
| 2026-12-20 | `notebooks/07_cross_sectional_regressions.ipynb`; `fm_results.csv` (+27), `test_log.csv` (+27 notebook 07 rows), `stage3_hypothesis_summary.csv` (+1); new `data/processed/currency_dollar_neutral_tail_monthly.parquet` | Stage 4 housekeeping (H1): Step 3c dollar-neutral tail robustness (D3.26, D4.13). Regression check: every earlier row unchanged; `panel_results.csv`, `fm_reference_carry_slope.csv`, `fm_coefficients_monthly.csv` and `07_*.png` unchanged |
| 2026-12-20 | `src/backtest.py`, `src/signals.py`, `src/metrics.py`, `src/stats.py` | Stage 4 (Part A, append only): strategy weights, inverse-vol legs, scaling, cost helper `strategy_net_returns`, HAR and ATM portfolio vol forecasts, trigger scale, matched-vol factor, circular block bootstrap, Ledoit-Wolf test, bootstrap difference, deflated Sharpe ratio; existing functions unchanged |
| 2026-12-20 | `notebooks/08_signal_to_strategy.ipynb` and its 10 tables, 4 figures and 2 local panels (listed above); `variant_log.csv` (+192, S4-001 to S4-192) | new (Stage 4) |
| 2026-12-20 | `docs/methods_notes.md`, `docs/data_dictionary.md`, `README.md` | Stage 4: 11 methods entries (risk-adjusted and skew-penalized ranking, HAR vol targeting, fixed HAR-style combination, ATM portfolio vol, inverse-vol legs, macro triggers, matched vol, circular block bootstrap, Ledoit-Wolf test, DSR); dictionary Section 12 and a Section 11 addition for D3.26 |
| 2026-12-20 | `outputs/stage_4_summary.md` | new (Stage 4) |
| 2026-12-22 | `src/stats.py`; `notebooks/08_signal_to_strategy.ipynb` | Stage 5 housekeeping (P5.1): comparison helpers (`es95_rows`, `mdd_rows`, `matched_lambda_rows`, `es_difference`, `mdd_difference`, `compare_strategies`, `bootstrap_paths_cache`) and the verdict logic (`claim_verdict`) moved from notebook 08 to `src/stats.py` (append only); notebook 08 imports them and was rerun; every notebook 08 output byte-identical |
| 2026-12-22 | `src/signals.py`, `src/stats.py`, `requirements.txt` | Stage 5 (append only): `momentum_score`; LASSO / Elastic Net section (standardization, Frisch-Waugh residualization, lambda grid, penalized path, forward-chaining folds, window forecasts, best single feature, expanding-window driver, hand-written coordinate descent); scikit-learn 1.9.0 and joblib 1.5.3 pinned |
| 2026-12-22 | `strategy_tests.csv`, `strategy_verdicts.csv` → `__v1_20261222` | Stage 4 versions kept before notebook 09 appended its rows |
| 2026-12-22 | `notebooks/09_momentum.ipynb` and its 7 tables, 2 figures and 2 local panels (listed above); `strategy_tests.csv` (+108), `strategy_verdicts.csv` (+12, new column `h6_full`), `variant_log.csv` (+12, S5-001 to S5-012) | new (Stage 5, Question A) |
| 2026-12-22 | `notebooks/10_lasso_vol_forecast.ipynb` and its 5 tables and 2 figures (listed above); `test_log.csv` (+44 notebook 10 rows; the 2,196 rows of notebooks 06 and 07 unchanged) | new (Stage 5, Question B); no variant logged (D5.10 not met) |
| 2026-12-22 | `docs/methods_notes.md`, `docs/data_dictionary.md`, `README.md` | Stage 5: 11 methods entries (currency momentum, netting, position overlap, crash-month analysis, LASSO, Elastic Net, forward-chaining cross-validation, Frisch-Waugh controls, LASSO degrees of freedom, best single feature, selection frequency); data dictionary Section 13; README status, notebook table and run order |
| 2026-12-22 | `outputs/stage_5_summary.md` | new (Stage 5) |
| 2026-12-22 | `src/stats.py` (`replace_own_rows`); `notebooks/08_signal_to_strategy.ipynb` | Stage 5b (P5.27): new append-only helper; notebook 08 replaces only its `S4-` rows in `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv`, in place (earlier stages, own rows, later stages); check 13 rewritten; rerun alone, every output and the three shared files byte-identical |
| 2026-12-22 | `notebooks/09_momentum.ipynb`; `momentum_returns_monthly.csv` (+1,932 rows), `momentum_metrics.csv` (+144), `variant_log.csv` (+3, S5-013 to S5-015); new `momentum_timing_diagnostic.csv`; `momentum_weights.parquet` (local, + REV12) | Stage 5b (P5.28 to P5.31): Step 10b MOM1 timing diagnostic, Step 10c REV12 (ex post, metrics only), checks 17 and 18; existing rows unchanged and new rows appended; every other output byte-identical |
| 2026-12-22 | `notebooks/10_lasso_vol_forecast.ipynb` | Stage 5b (P5.32): check 10 compares the contents of the three strategy tables before and after the run instead of fixed row counts; rerun, every output byte-identical |
| 2026-12-22 | `outputs/stage_5_summary.md` (Section 5, last bullet), `README.md`, `docs/methods_notes.md`, `docs/data_dictionary.md` | Stage 5b (P5.33): H7 description corrected; rerun note replaced; 2 methods entries; Section 13 additions |
| 2026-12-22 | `outputs/stage_5b_summary.md` | new (Stage 5b) |
| 2026-12-22 | `notebooks/08_signal_to_strategy.ipynb`, `notebooks/09_momentum.ipynb` | Stage 6 housekeeping ([P6.1], [P6.2], D6.14): notebook 08 `STAGE_ORDER` gains `S6-` and `S7-`; notebook 09's row helper places later-stage rows after the Stage 5 rows (its check 10 made stage-aware); both rerun alone, every output byte-identical |
| 2026-12-22 | `src/backtest.py`, `src/signals.py` | Stage 6 (append only): `intra_month_scale_paths`, `intra_month_strategy_returns`, `trading_realistic_costs_held`, `screen_intra_month_spreads`; `vix_daily_z`, `month_to_date_return` |
| 2026-12-22 | `strategy_tests.csv`, `strategy_verdicts.csv`, `variant_log.csv` → `__v2_20261222` | Stage 5b versions kept before notebook 11 wrote its rows ([P6.3]) |
| 2026-12-22 | `strategy_tests.csv` (+1,269 rows), `strategy_verdicts.csv` (+12), `variant_log.csv` (+30, S6-001 to S6-030); 11 new `daily_rm_*` and `stage6_*` tables, 5 `11_*` figures, 2 local panels | Stage 6, notebook 11; rows of other stages unchanged and in place; notebooks 08 and 09 rerun alone afterwards leave every output byte-identical (check 13) |
| 2026-12-22 | `docs/methods_notes.md`, `docs/data_dictionary.md` (Section 14), `README.md` | Stage 6 ([P6.18]): 5 methods entries; Stage 6 tables and panels; status and rerun note |
| 2026-12-22 | `outputs/stage_6_summary.md` | new (Stage 6) |
| 2026-12-22 | `src/signals.py` | Stage 6b: `vix_daily_z` docstring corrected ([P6.20], no code change); `daily_drawdown` appended ([P6.22]) |
| 2026-12-22 | `outputs/stage_6_summary.md`, `notebooks/11_daily_risk_management.ipynb` (markdown) | Stage 6b ([P6.21], D6.18): the 2×2 reading of Rule A corrected (only the weekly EWMA corner improves matched ES95 consistently); Section 8 marked superseded by D6.15 to D6.18 |
| 2026-12-22 | the nine Stage 6 tables that gain rows → `__v1_20261222`; `strategy_tests.csv`, `strategy_verdicts.csv`, `variant_log.csv` → `__v3_20261222` | Stage 6 versions kept before the Stage 6b rerun |
| 2026-12-22 | `strategy_tests.csv` (+648 rows, 4,905), `strategy_verdicts.csv` (+12, 116), `variant_log.csv` (+12, S6-031 to S6-042, 299); `daily_rm_returns_monthly` (+7,092), `daily_rm_decisions` (+456), `daily_rm_metrics` (+576), `daily_rm_trigger_stats` (+24), `daily_rm_spread_screen` (+3), `daily_rm_crash_months` (+276), `daily_rm_crash_summary` (+60), `daily_rm_stress_episodes` (+144), `stage6_variant_metrics` (+96); new `daily_rm_cuts_by_year.csv` and `11_daily_triggers_extension.png` | Stage 6b, notebook 11 Step 6b (D6.19): rows appended after the Stage 6 rows; every Stage 6 row, the five Stage 6 figures, `daily_rm_vt_2x2.csv` and `daily_rm_lag_diagnostic.csv` byte-identical (check 14) |
| 2026-12-22 | `docs/data_dictionary.md` (Section 14), `README.md` | Stage 6b: new IDs, H7X families, tables, figure, `signals.daily_drawdown`; status line and variant count 299 |
| 2026-12-22 | `outputs/stage_6b_summary.md` | new (Stage 6b) |
| 2026-12-23 | `notebooks/08_signal_to_strategy.ipynb`, `09_momentum.ipynb`, `10_lasso_vol_forecast.ipynb`, `11_daily_risk_management.ipynb`; `README.md` | Stage 7a housekeeping ([P7.2], D7.13): each rerun alone, in order; every table and figure byte-identical; notebooks change only in printed counts, timings and metadata. README status and rows for notebooks 12 to 14 |
| 2026-12-23 | `src/data.py` | Stage 7a ([P7.3], append only): `raw_points_from_outright`, `implied_differential_pp`, `level_breaks`, `joint_breaks`, `find_cip_episodes`, `cip_reentry_month` (notebook 01 logic, unchanged), `assign_period_with_evaluation` |
| 2026-12-23 | `notebooks/12_evaluation_checks.ipynb`; 17 new tables (`freeze_*`, `eval_check_*`, `eval_cip_gap_*`) and 3 figures (`12_*`) | new (Stage 7a); `variant_log.csv`, `strategy_tests.csv`, `strategy_verdicts.csv`, `test_log.csv` unchanged (check 9) |
| 2026-12-23 | `docs/data_dictionary.md` (Section 15), `docs/methods_notes.md`, `README.md` | Stage 7a ([P7.16]): notebook 12 tables; entry "Pre-registered hold-out evaluation"; notebook 12 run command |
| 2026-12-23 | `outputs/stage_7a_summary.md` | new (Stage 7a) |
| 2026-12-26 | `notebooks/12_evaluation_checks.ipynb`, `eval_cip_gap_episodes.csv` | Stage 7b ([P7.17]): Theo's D7.14 decisions recorded (`theo_decision` filled, all ten episodes class B); every other output byte-identical |
| 2026-12-26 | `src/backtest.py`, `src/signals.py`, `src/stats.py`, `src/metrics.py` | Stage 7b ([P7.19], append only): shared helpers moved from notebooks 07, 08, 09, 11 and the evaluation verdict rule (`stats.evaluation_verdict`) |
| 2026-12-26 | `notebooks/13_final_evaluation.ipynb`; 8 `evaluation_*` tables, 3 `13_*` figures | new (Stage 7b): blind version `a997718` (inputs cut at 2021-06-30), single run `1a9d1a6`, result text `4fec795` |
| 2026-12-26 | `evaluation_verdicts.csv` (column `d7_1_reading`), `notebooks/13_final_evaluation.ipynb` | post-run fix 1 (P7.18, `28c2dff`): the D7.1 reading text was built from test names instead of direction labels; one-line fix; only that column changed; the run version is in `1a9d1a6` |
| 2026-12-26 | `notebooks/14_summary.ipynb`; 3 `summary_*` tables, 4 `14_*` figures | new (Stage 7b) |
| 2026-12-26 | `docs/data_dictionary.md` (Sections 16 and 17), `docs/methods_notes.md`, `README.md` | Stage 7b ([P7.32]): notebook 13 and 14 tables; entry "Blind development before a single run"; findings section and status |
| 2026-12-26 | `outputs/stage_7b_summary.md` | new (Stage 7b) |
| 2027-01-01 | `notebooks/15_summary_support.ipynb`; 5 `summary_currency_*` / `summary_weights_all_baselines.csv` tables | new (summary stage, [P8.1]): descriptive per-currency tables; no existing output changed |
