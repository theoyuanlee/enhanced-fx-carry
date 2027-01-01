# enhanced-fx-carry

This project tests whether options-implied, macro, and price-based signals improve the classic FX carry strategy. A signal can help in two ways: by predicting **returns** (which currencies to hold) or by predicting **risk** (how much exposure to take). The project also checks whether any improvement survives transaction costs and out-of-sample tests. All hypotheses get the same controls and the same standards, and none has an expected outcome. The full plan is in [`docs/outline.md`](docs/outline.md). Decisions and locked parameters are in [`docs/decision_log.md`](docs/decision_log.md).

**Status (2026-12-26):** The project is complete (Stages 0 to 7, including the revisions 3b, 5b and 6b), and Stage 7b awaits Theo's review. The Stage 7 design was frozen in D7.1 to D7.13 before any evaluation-period return was computed. Theo's Stage 7a decisions are recorded in D7.14. The single evaluation run on 2021-07 to 2026-06 is in notebook 13 (blind version `a997718`, run `1a9d1a6`, one documented post-run fix `28c2dff`). The project summary is in notebook 14. Variant log: 299 rows; Stage 7 adds none.

## Findings

The answer to the project's question, with these data and methods, is **no alpha and no reliable risk control**. No signal improves FX carry net of costs out of sample, and no rule reliably reduces carry's tail losses either. The one robust result is that volatility is predictable. Details are in `outputs/stage_7b_summary.md` and notebook 14.

**Primary results (pre-registered, D7.3; evaluation period 2021-07 to 2026-06, 60 months).**
- **R1 Combined** (carry-to-realized-risk ranking): not confirmed. Its Sharpe difference against the unscaled baseline is approximately zero, −0.001 (90% interval −0.29 to +0.29), against +0.11 in discovery: the discovery result was noise.
- **SL-1.0** (intra-month stop-loss): not confirmed in G10, EM or Combined.
  - In EM, the matched-volatility ES95 improvement has the same sign as discovery and is larger: +1.07 pp against the unscaled baseline and +2.02 pp against the vol-targeted one.
  - It does not survive the correction for multiple tests ($q$ 0.15 under D2.1 at 0.5x, 0.24 under D2.2 at 1x). No claim is made.
- **Volatility forecasting (EVAL-H3, D7.5): confirmed in 9 of 10 tests.**
  - HAR beats the historical mean in all four portfolios (Clark-West $t$ 2.8 to 4.9; $R^2_{OOS}$ 0.19 to 0.54).
  - ATM and VRP predict next-month currency volatility in G10 and EM-options.
  - The exception is the Pooled ATM slope ($t$ 0.49), which is not confirmed; both class-level ATM tests are confirmed.
  - This confirms the volatility half of logic-chain step 3 on held-out data. The crash half ("crashes are not predictable") was not retested in Stage 7, because D7.5 has no tail test. It rests on the pre-evaluation evidence (tail indicator 0 of 27, D3.23).

**Secondary results (exploratory, D7.4).**
- **REV12** (12-month currency reversal): not confirmed, reversed, negative net returns in all three universes.
- **VTW-EW** (weekly EWMA vol targeting): not confirmed.

**Before Stage 7.**
- 0 of 116 strategy verdicts were supported (H4 to H7).
- Returns were not predictable (H1, H2, LASSO).
- **Deflated Sharpe ratio at the freeze (D7.7):** every candidate's DSR is below 0.14, against an $SR_0$ of 0.53 a year for 299 trials. By DSR, no candidate beats the expected best of 299 trials of noise. The candidates were carried to Stage 7 to test weak priors, not as established effects.

**The baselines in the evaluation period.**
- Carry did well outside G10: net Sharpe ratios under D2.1 at 0.5x of 1.16 (EM), 1.11 (Combined) and 0.96 (Options). In discovery the best was 0.18.
- G10 carry earned 0.21 and does not survive full quoted spreads (break-even multiplier 0.72; G10 costs are affected by the D2.9 quote break).
- With a Sharpe standard error of about 0.45 per five-year window, neither period settles the size of the premium.

**Overall: no alpha and no reliable risk control.** No signal improves FX carry net of costs out of sample, and no rule reliably reduces carry's tail losses either. The one robust result is that volatility is predictable, and volatility is not carry's crash risk.

## Folder layout

```
CLAUDE.md               Rules for Claude Code
requirements.txt        Pinned Python packages
docs/
  outline.md            Project plan (stages, hypotheses, research design)
  decision_log.md       Decisions and results, stage by stage
  data_dictionary.md    Every raw file and series, every processed panel
  methods_notes.md      Plain-English notes on each method used
  artifact_registry.md  Every output: producer, consumers, status, versions
  handoff_notes.md      Current state for the next chat (written from the chat side)
  discussion_log.md     Append-only history of the reasoning behind decisions (written from the chat side)
data/                   Local only, gitignored (Bloomberg data)
  raw/                  Raw long-format parquet files as delivered
  interim/              Four category files built by notebook 00 (read only by notebook 01)
  processed/            Cleaned panels written by notebook 01, plus Stage 1 currency-level carry and return panels (notebooks 02 and 03), Stage 2 spread and cost panels (notebook 04), Stage 3 targets and features (notebook 05), Stage 4 strategy weights and grid returns (notebook 08), and Stage 5 momentum scores and weights (notebook 09)
src/
  data.py               Loading, conversion, and cleaning helpers; load_interim(), load_processed(); Stage 0 screen helpers and evaluation-aware period labels (Stage 7a)
  signals.py            Signal construction: carry (Stage 1); z-scores, ranks, option signals, HAR regressors (Stage 3); fixed HAR-style vol, trigger scale (Stage 4); momentum score (Stage 5)
  backtest.py           Membership, returns, ranking, pairing (D1.12), daily returns, vol targeting; costs (Stage 2); score ranking, inverse-vol legs, scaling, cost helper, HAR and ATM portfolio vol (Stage 4)
  metrics.py            Performance metrics, drawdown, expected shortfall, stress episodes; realized-volatility measures (Stage 3); matched-vol factor, worst month (Stage 4)
  stats.py              Variance-ratio diagnostic (Stage 2); regressions, Newey-West, Fama-MacBeth, clustering, out-of-sample tests, BH and Holm (Stage 3); circular block bootstrap, Ledoit-Wolf Sharpe test, deflated Sharpe ratio (Stage 4); strategy comparison and verdict helpers, LASSO / Elastic Net with unpenalized controls (Stage 5)
notebooks/              Numbered notebooks, run in order
outputs/
  tables/               CSV tables
  figures/              PNG figures
  stage_X_summary.md    One summary per stage
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Put the raw Bloomberg files in `data/raw/` (see `docs/data_dictionary.md` for the expected file list).

## Running the notebooks

Run the notebooks in numerical order from the `notebooks/` folder. Each one reads its inputs from `data/raw/`, `data/interim/`, `data/processed/`, or earlier outputs, and writes its own outputs. Notebook 00 must run before notebook 01, because it builds `data/interim/` and `outputs/tables/series_master.csv`.

```bash
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 00_data_inventory.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 01_data_cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace 02_baseline_carry.ipynb
jupyter nbconvert --to notebook --execute --inplace 03_vol_targeting_baseline.ipynb
jupyter nbconvert --to notebook --execute --inplace 04_transaction_costs.ipynb
jupyter nbconvert --to notebook --execute --inplace 05_targets_and_features.ipynb
jupyter nbconvert --to notebook --execute --inplace 06_timeseries_regressions.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 07_cross_sectional_regressions.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 08_signal_to_strategy.ipynb
jupyter nbconvert --to notebook --execute --inplace 09_momentum.ipynb
OMP_NUM_THREADS=1 jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=5400 10_lasso_vol_forecast.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 11_daily_risk_management.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 12_evaluation_checks.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 13_final_evaluation.ipynb
jupyter nbconvert --to notebook --execute --inplace 14_summary.ipynb
```

Notebook 13 is the single evaluation run. Rerunning it reproduces the committed outputs byte for byte (seeded bootstrap); its sanity check 1 verifies from git that the code differs from the pre-unblinding commit only in the switch and the listed post-run fixes. Notebook 14 reads committed tables only.

Notebook 03 reads panels written by notebook 02 (`carry_month_end`, `currency_returns_monthly`), so run 02 first. Notebook 04 reads the panels and weight tables of notebooks 02 and 03, so run it last. It needs the `holidays` package (pinned in `requirements.txt`). Both append their own rows to `outputs/tables/variant_log.csv` (02 writes S1-001 to S1-028, 03 writes S1-029 to S1-050). Notebooks 05 to 07 (Stage 3) run in order: 05 builds every target and predictor, and 06 and 07 run the regressions (07 reads 06's result tables for the summary table, and takes about 15 minutes, mostly the wild cluster bootstraps). Each of 06 and 07 replaces only its own rows in `outputs/tables/test_log.csv` (`stats.write_test_log_rows`), so either can be rerun alone. Stage 3 adds no row to `variant_log.csv`. Notebook 07 also contains Step 3c (Stage 4 housekeeping, D3.26). Notebook 08 (Stage 4) reads the processed panels of notebooks 02 to 05 and the Stage 2 cost inputs; it takes about 2 minutes (mostly the block bootstraps), so the default cell timeout of 600 seconds is enough, but 1800 is set for slower machines. It writes S4-001 to S4-192 to `outputs/tables/variant_log.csv`, replacing its own rows from any earlier run, so it can be rerun alone. Notebooks 09 and 10 (Stage 5) follow. Notebook 09 (under a minute) appends its rows to `strategy_tests.csv`, `strategy_verdicts.csv` (S5-001 to S5-012) and `variant_log.csv` (S5-001 to S5-015, including the ex-post REV12 rows of Stage 5b). Notebooks 08, 09 and 10 each replace only their own rows in these shared tables (08 the `S4-` rows in place, via `stats.replace_own_rows`, since Stage 5b), so each of them can be rerun alone. Notebook 10 runs about 17,000 regularization paths in 8 parallel worker processes and takes about 20 minutes. It writes only its own rows of `test_log.csv` and leaves the three strategy tables unchanged (its check 10 compares them byte for byte). Setting `OMP_NUM_THREADS=1` stops the workers from competing for BLAS threads. Notebook 11 (Stage 6) takes about 5 minutes: about 2 for the engine, tests and outputs, and about 3 for its check 13, which reruns notebooks 08 and 09 alone (executed copies go to a temporary folder) and confirms that every table and figure stays byte-identical. It writes the `S6-` rows of the three strategy tables with `stats.replace_own_rows`, after the Stage 5 rows (S6-001 to S6-042 since Stage 6b, whose rows follow the Stage 6 rows in every table). Each of notebooks 08 to 11 therefore replaces only its own rows and can be rerun alone. Notebook 12 (Stage 7a) takes under a minute. It is the only notebook so far that loads evaluation-period data (`load_processed(..., include_evaluation=True)` for five panels, D7.9), for data checks only: it computes no evaluation-period return and writes no row to the shared tables. It reads the git history to record the freeze commit, so it must run inside the repository.

| Notebook | Stage | What it does |
|---|---|---|
| `00_data_inventory.ipynb` | 0 | Describes every raw file as delivered, by data category; builds the interim layer and the master series table |
| `01_data_cleaning.ipynb` | 0 | Reads the interim layer; conversions, verification, THB start date, CIP gap screen, universes, processed panels |
| `02_baseline_carry.ipynb` | 1 | Carry signals and monthly currency returns; unscaled carry baselines on G10, EM, Combined and Options; k grid, robustness checks, stress episodes, benchmark comparison |
| `03_vol_targeting_baseline.ipynb` | 1 | Daily returns and the daily-to-monthly identity; ex-ante volatility; vol-targeted baselines with the 2x cap; uncapped and EWMA diagnostics; forecast vs realized volatility; Step 6b (added in Stage 2): variance-ratio diagnostic of daily vs monthly volatility |
| `04_transaction_costs.ipynb` | 2 | Quoted bid-ask half-spreads; D2.4 zero-spread diagnosis and backward-looking replacement; G10 vs EM spreads over time; costs under D2.1 (primary), D2.2 and D2.5 with multipliers and break-even; net results of the 8 baselines |
| `05_targets_and_features.ipynb` | 3, 3b | Bad-print rule (D3.2); realized-volatility targets (plain RV primary, two-day estimator as robustness, D3.17); absolute-return and tail targets (D3.19); HAR regressors; currency option signals and portfolio option aggregates; macro features and rolling z-scores |
| `06_timeseries_regressions.ipynb` | 3, 3b | Portfolio-level tests of 37 features for returns (H2) and risk (H3, plain RV): in-sample with Newey-West, out-of-sample with Clark-West, BH and Holm; absolute-return family and tail descriptives; contemporaneous exposure regressions |
| `07_cross_sectional_regressions.ipynb` | 3, 3b, 4 | Currency-level Fama-MacBeth tests of option signals for returns (H1) and risk (H3), including the absolute-return and tail (LPM) targets; rank, 3M and panel fixed-effect robustness; rank and z-score carry slopes; the Stage 3 hypothesis summary table; Step 3c (Stage 4): dollar-neutral tail robustness (D3.26) |
| `08_signal_to_strategy.ipynb` | 4 | H4 ranking variants (R1 to R3) and H5 risk variants (S1 to S3 vol targeting, W1 and W2 inverse-vol legs, 20 macro triggers and the 140-cell grid) against the unscaled and vol-targeted baselines, net under D2.1 0.5x, D2.2 1x and D2.1 1x; Ledoit-Wolf and matched-vol ES tests, BH and Holm, verdicts (D4.10), stress episodes, DSR |
| `09_momentum.ipynb` | 5 | Question A (H6): currency momentum (MOM1, MOM12) and the 50/50 netted carry-momentum blend on G10, EM, Combined, net of costs; momentum versus carry (correlation, overlap); crash and rebound months; D1.10 episodes; H6 Sharpe and matched-vol ES tests and verdicts |
| `10_lasso_vol_forecast.ipynb` | 5 | Question B: LASSO and Elastic Net forecasts of next-month portfolio log RV and returns with unpenalized controls, forward-chaining cross-validation, expanding window; Clark-West and $R^2_{OOS}$ against the control model, the best single feature and the historical mean; selection frequency; the D5.10 conditional strategy rule |
| `11_daily_risk_management.ipynb` | 6 | Question C (H7): intra-month risk management with daily signals executed at the next close: weekly vol targeting (sample and EWMA, a 2×2 with the monthly versions), the Stage 4 VIX trigger checked daily, and an intra-month stop-loss; timing engine, intra-month costs (D6.8), extreme-quote screen, same-close diagnostic, tests, verdicts and crash-month analysis; Stage 6b: the FXV, EMBI, FCI and MDD triggers checked daily (Step 6b, exploratory) |
| `12_evaluation_checks.ipynb` | 7a | Freeze record (D7.3 to D7.6), deflated Sharpe ratios at the freeze (D7.7), and the LOCKED data checks on the evaluation period (D7.8): FX coverage and quotes, stale runs, forward-point scales, bad prints, zero spreads and spread levels, CIP gap screen, options inputs, benchmarks and membership. Computes no evaluation-period return |
| `13_final_evaluation.ipynb` | 7b | The single evaluation run (D7.9 to D7.11, P7.18): rebuilds the 8 baselines and 10 candidates with regression checks against every committed pre-evaluation table, then computes evaluation metrics, the EVAL-PRIMARY and EVAL-SECONDARY tests and verdicts, EVAL-H3 forecast replication, and stress episodes. Blind development switch `RUN_EVALUATION` |
| `14_summary.ipynb` | 7b | Project summary from committed outputs only (D7.12): one table per hypothesis, the logic chain updated with the evaluation, evaluation baselines, DSR table, four figures, totals |
| `15_summary_support.ipynb` | summary | Descriptive per-currency tables of the 8 baselines (contribution, performance by period, costs by year, weights of both variants) and a descriptive-only evaluation-period table ([P8.1]); no test or decision |

Later notebooks must load processed data through `src.data.load_processed()`, which drops the evaluation period (after 2021-06-30) by default. They must not read `data/raw/` or `data/interim/`.
