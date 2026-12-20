# enhanced-fx-carry

This project tests whether options-implied, macro, and price-based signals improve the classic FX carry strategy. A signal can help in two ways: by predicting **returns** (which currencies to hold) or by predicting **risk** (how much exposure to take). The project also checks whether any improvement survives transaction costs and out-of-sample tests. All hypotheses get the same controls and the same standards, and none has an expected outcome. The full plan is in [`docs/outline.md`](docs/outline.md). Decisions and locked parameters are in [`docs/decision_log.md`](docs/decision_log.md).

**Status (2026-12-20):** Stages 0 to 3 are done (data, baselines, transaction costs, regressions). Stage 3 is awaiting Theo's review; Stage 4 (strategies) has not started. Each stage's results are in `outputs/stage_X_summary.md`.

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
  processed/            Cleaned panels written by notebook 01, plus Stage 1 currency-level carry and return panels (notebooks 02 and 03) Stage 2 spread and cost panels (notebook 04), and Stage 3 targets and features (notebook 05)
src/
  data.py               Loading, conversion, and cleaning helpers; load_interim(), load_processed()
  signals.py            Signal construction: carry (Stage 1); z-scores, ranks, option signals, HAR regressors (Stage 3)
  backtest.py           Membership, returns, ranking, pairing (D1.12), daily returns, vol targeting
  metrics.py            Performance metrics, drawdown, expected shortfall, stress episodes; realized-volatility measures (Stage 3)
  stats.py              Variance-ratio diagnostic (Stage 2); regressions, Newey-West, Fama-MacBeth, clustering, out-of-sample tests, BH and Holm (Stage 3)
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
```

Notebook 03 reads panels written by notebook 02 (`carry_month_end`, `currency_returns_monthly`), so run 02 first. Notebook 04 reads the panels and weight tables of notebooks 02 and 03, so run it last. It needs the `holidays` package (pinned in `requirements.txt`). Both append their own rows to `outputs/tables/variant_log.csv` (02 writes S1-001 to S1-028, 03 writes S1-029 to S1-050). Notebooks 05 to 07 (Stage 3) run in order: 05 builds every target and predictor, 06 rewrites `outputs/tables/test_log.csv` with its own rows, and 07 appends its rows after them, so 07 must run after 06 (07 takes about 10 minutes, mostly the wild cluster bootstraps). Stage 3 adds no row to `variant_log.csv`.

| Notebook | Stage | What it does |
|---|---|---|
| `00_data_inventory.ipynb` | 0 | Describes every raw file as delivered, by data category; builds the interim layer and the master series table |
| `01_data_cleaning.ipynb` | 0 | Reads the interim layer; conversions, verification, THB start date, CIP gap screen, universes, processed panels |
| `02_baseline_carry.ipynb` | 1 | Carry signals and monthly currency returns; unscaled carry baselines on G10, EM, Combined and Options; k grid, robustness checks, stress episodes, benchmark comparison |
| `03_vol_targeting_baseline.ipynb` | 1 | Daily returns and the daily-to-monthly identity; ex-ante volatility; vol-targeted baselines with the 2x cap; uncapped and EWMA diagnostics; forecast vs realized volatility; Step 6b (added in Stage 2): variance-ratio diagnostic of daily vs monthly volatility |
| `04_transaction_costs.ipynb` | 2 | Quoted bid-ask half-spreads; D2.4 zero-spread diagnosis and backward-looking replacement; G10 vs EM spreads over time; costs under D2.1 (primary), D2.2 and D2.5 with multipliers and break-even; net results of the 8 baselines |
| `05_targets_and_features.ipynb` | 3 | Bad-print rule (D3.2); realized-volatility targets (two-day estimator for portfolios); HAR regressors; currency option signals and portfolio option aggregates; macro features and rolling z-scores |
| `06_timeseries_regressions.ipynb` | 3 | Portfolio-level tests of 37 features for returns (H2) and risk (H3): in-sample with Newey-West, out-of-sample with Clark-West, BH and Holm |
| `07_cross_sectional_regressions.ipynb` | 3 | Currency-level Fama-MacBeth tests of option signals for returns (H1) and risk (H3); rank, 3M and panel fixed-effect robustness; the Stage 3 hypothesis summary table |

Later notebooks must load processed data through `src.data.load_processed()`, which drops the evaluation period (after 2021-06-30) by default. They must not read `data/raw/` or `data/interim/`.
