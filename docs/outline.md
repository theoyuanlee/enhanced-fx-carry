# FX Carry Research Rebuild: Project Outline

## 1. Purpose and Principles

**Goal.** Build an FX carry research project end to end, so that every number, transformation, and decision is fully understood. The project asks whether options-implied, macro, and price-based signals can improve the classic FX carry strategy, either by predicting returns (better currency selection) or by predicting risk (better exposure scaling), and whether any improvement survives transaction costs and out-of-sample testing.

**Core principles (apply to every stage):**

1. **No look-ahead.** Any signal used at month-end t (or day t) uses only information available at the close of t. Trades based on daily signals execute at t+1. What a dated observation means, with a worked example, is in Section 5.6.
2. **Locked evaluation period.** The final chronological block of the sample (target: last ~5 years, exact dates set in Stage 0) is not used for any computation until Stage 7.
3. **Pre-specified hypotheses; explore freely, confirm sparingly.** Every strategy variant tested is logged and counted in multiple-testing corrections (Section 5.5).
4. **Net of costs.** From Stage 2 onward, all strategy comparisons are reported net of transaction costs. From Stage 4 on: D2.1 at 0.5x quoted spreads (primary) and D2.2 at 1x alongside; an improvement is claimed only if both agree (decision D2.10).
5. **All hypotheses are treated symmetrically.** Return predictability and risk predictability are tested with the same rigor, the same controls for known predictors (e.g., carry itself for returns, lagged realized volatility for risk), and the same out-of-sample standards. No result is expected in advance; null results are reported as findings.
6. **Readable code and self-explanatory notebooks.** Sequential numbered notebooks, simple logic, a small shared `src/` module, and step-by-step explanations of what each calculation does and what it found (Section 4).
7. **Language.** All prompts, code, comments, notebook text, and documentation are in English. Discussions between Theo and Claude in chat are in Chinese.

## 2. Workflow

For each stage:

1. **Prompt.** Theo opens a new chat in this project. Claude downloads the public repo (`theoyuanlee/enhanced-fx-carry`), reads `CLAUDE.md`, everything in `docs/`, `src/`, all earlier notebooks (markdown, code, and text outputs; images skipped), and all stage summaries, then writes the Claude Code prompt for the stage.
2. **Execute.** Claude Code implements the stage, commits, and pushes.
3. **Self-review.** Theo reads the notebooks and explains each one in his own words. Anything he cannot explain is flagged. *Since 2026-12-19 (D1.16), this step and the gate items that test Theo's own recall or explanation are deferred to an end-of-project review, held stage by stage in each stage's chat.*
4. **Review.** Theo gives his evaluation in chat. Claude re-reads the updated repo (all changed notebooks, not just summaries), checks for bugs, look-ahead, inconsistencies, and methodological issues, then decides: revise (with a revision prompt) or advance.
5. **Log.** Theo updates `docs/decision_log.md` with what was done, key results, decisions made, and why, then commits.
6. **Chat records.** At the end of each stage's chat, Claude writes two updates in English and Theo commits them:
   - `docs/handoff_notes.md` (current state, rewritten each stage): progress, housekeeping items, review points for the next chat, Theo's working preferences.
   - `docs/discussion_log.md` (history, append-only): one entry per stage with the questions Theo raised, answers and reasoning, decisions and who proposed them, alternatives rejected, open items. Earlier entries are never edited. This preserves the reasoning behind the project independently of any chat account.

**Chat prompt templates (in Chinese):**

- Start a stage: `我们进入第X阶段。repo是 theoyuanlee/enhanced-fx-carry。请读取 CLAUDE.md、docs/ 下所有文件、所有之前阶段的notebook和 outputs/ 下的所有summary，然后生成第X阶段给Claude Code的prompt。`
- Review a stage: `第X阶段Claude Code已经完成并推送。我的评价是：<理解、疑问、觉得有问题的地方>。请读取repo中的更新，检查有没有问题，判断是修改还是进入下一阶段。`

**Repo rules that make this work:**
- The repo is the single source of truth. The outline lives in `docs/outline.md`; when the plan changes, update it there.
- Commit notebooks with their outputs, so results are readable without rerunning. Do not print large slices of raw Bloomberg data in notebook outputs; summary statistics, small samples, tables, and figures are fine.
- Save key result tables as CSV in `outputs/tables/` and key figures as PNG in `outputs/figures/`, so they can be read directly.
- **Output versioning and registry:**
  - The current version of any output always uses the default file name.
  - When a rerun would overwrite an output that may be needed for comparison, the old file is first renamed with a suffix `__v{N}_{YYYYMMDD}` (e.g., `monthly_returns__v1_20270105.parquet`).
  - `docs/artifact_registry.md` lists every output: path, producing notebook, consuming notebooks, status (`required` = used by a later stage, `reference` = kept for comparison, `temporary`), and a short note on what changed between versions.
  - At the end of the project, everything not marked `required` or `reference` can be deleted. Committed CSVs are also versioned by git history, so suffixes matter most for large gitignored files in `data/processed/`.
- Each stage ends with a short `outputs/stage_X_summary.md` written by Claude Code: what was done, key numbers, issues encountered.
- `data/` stays gitignored. Anything Claude needs from the data must be visible through notebook outputs or `data_dictionary.md`.

A stage advances only when its gate checklist (Section 6) is satisfied. Gate items that test Theo's own recall or explanation are checked in the end-of-project review instead (D1.16); gate items that check the work itself are still checked before a stage advances.

## 3. Repository Structure

```
enhanced-fx-carry/
├── CLAUDE.md                 # Rules for Claude Code (separate file)
├── requirements.txt          # Pinned Python packages
├── README.md                 # Project overview, how to run
├── .gitignore                # Must include data/
├── docs/
│   ├── outline.md            # This file
│   ├── decision_log.md       # Running log of decisions and results
│   ├── data_dictionary.md    # Produced in Stage 0
│   ├── methods_notes.md      # Plain-English notes on each method, appended every stage
│   ├── artifact_registry.md  # Every output: producer, consumers, status, versions
│   ├── discussion_log.md     # Append-only history: questions, reasoning, alternatives from each stage's chat
│   └── handoff_notes.md      # Current state for the next chat, rewritten each stage (housekeeping, review points, preferences)
├── data/                     # Gitignored. Bloomberg data stays local only.
│   ├── raw/
│   ├── interim/              # Raw files combined by category (D0.13); read only by notebook 01
│   └── processed/            # Cleaned panels saved as parquet
├── src/
│   ├── data.py               # Loading and cleaning helpers
│   ├── signals.py            # Signal construction, standardization
│   ├── backtest.py           # Portfolio construction, returns, costs
│   ├── metrics.py            # Performance and risk metrics
│   └── stats.py              # Regressions, standard errors, tests
├── notebooks/
│   ├── 00_data_inventory.ipynb
│   ├── 01_data_cleaning.ipynb
│   ├── ...
└── outputs/
    ├── figures/
    └── tables/
```

Notebooks read inputs from `data/processed/` or earlier notebook outputs and save their own outputs, so each notebook can be run and read independently.

## 4. Notebook Documentation Standard and CLAUDE.md

The rules for Claude Code live in `CLAUDE.md` at the repo root (a separate file, not duplicated here). The most important part for understanding the work is the notebook documentation standard, summarized below and specified in full in `CLAUDE.md`.

Every notebook should read like a short, self-explanatory report. A reader who has not seen the code should be able to follow what was done, why, and what was found.

- **Header:** purpose, inputs, outputs, key decisions and why, how this notebook connects to the previous and next ones.
- **Before each step:** what the step does, why it is needed, the formula in LaTeX with every symbol defined, and any convention or assumption used.
- **Worked example:** for each key calculation (e.g., the carry signal, forward return, a z-score, a portfolio weight), show the computation for one currency on one date with actual numbers, step by step.
- **After each result:** what the output shows, with the actual numbers, in plain language. State what is surprising or uncertain. No claims beyond what the numbers support.
- **Sanity checks:** explicit checks with a short note on what passing or failing would mean.
- **Closing summary:** key findings, decisions made, open questions, and what the next notebook will use from this one.
- **Methods notes:** each stage also appends to `docs/methods_notes.md` a plain-English explanation of every method used for the first time (e.g., Fama-MacBeth, Newey-West, HAR, deflated Sharpe ratio): what it is, why it is used here, its main assumptions and limitations. This becomes the study guide at the end of the project.

Interpretation text must match the current outputs. If a notebook is rerun and numbers change, the interpretation cells are updated in the same commit.

## 5. Research Design (finalized and locked in Stage 0)

### 5.1 Sample split

- **Discovery:** earliest ~60% of the sample. Used for exploration, regressions, and strategy design.
- **Validation:** next ~15%. Used to select among pre-specified variants.
- **Evaluation:** final ~25% (target ~5 years). Locked until Stage 7.
- Splits are chronological. Exact dates are set after the data inventory and recorded in the decision log.
- **Locked dates (D0.1;** data runs 2007-01 to 2026-06): discovery 2007-01 to 2018-06, validation 2018-07 to 2021-06, evaluation 2021-07 to 2026-06.
- **Boundary rule (D0.2):** a return belongs to the period in which it is realized (Section 5.6). The last validation return is June 2021.
- **Warm-up (D0.3):** rolling signals (e.g., 60-month z-scores with a 24-month minimum) need a warm-up period, so the effective discovery sample for those signals starts later than 2007.
- Within discovery + validation, out-of-sample forecasts use expanding-window re-estimation.
- Theo has worked with this dataset before, so the evaluation period is not perfectly unseen. Locking it still prevents further tuning on it.

### 5.2 Universes (finalized in Stage 0)

- **G10:** AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK (vs. USD). HKD and DKK are pegged and are excluded from all strategy universes (D0.5).
- **EM:** floating or managed EM currencies with usable forwards: 18 currencies (D0.5).
  - CNY is excluded (no forwards); CNH is used instead, from 2010-08-31.
  - THB enters at 2009-07-31 because of its onshore/offshore separation (D0.11).
  - Every currency with regime breaks or capital controls has a documented rule (D0.5, D0.11, D0.12). Membership dates are in `outputs/tables/currency_metadata.csv`.
- **Options universe:** the subset with option data: 9 G10 plus 12 EM, 21 in total, with CNH options from 2011-02-28 and THB from 2009-07-31 (D0.5). CLP, COP, IDR, MYR, PEN, PHP have no options.
- **Comparison rule:** a strategy that uses option signals is always compared with a baseline run on the same universe. Otherwise performance differences may come from the universe change, not the signal. The baseline is therefore computed on both the full universe and the options universe.

### 5.3 Hypotheses

Each hypothesis is stated so that both a positive and a null result are informative. None is favored in advance.

- **H1 (return predictability, cross section):** Options-implied signals predict which currencies earn higher next-month excess returns, beyond carry itself.
- **H2 (return predictability, time series):** Macro and aggregated option signals predict next-month returns of the carry portfolio.
- **H3 (risk predictability):** Options-implied and macro signals predict next-month realized risk (volatility, downside volatility), at the currency and portfolio level, beyond lagged realized volatility.
- **H4 (strategy improvement via selection):** Modifying the ranking with these signals improves net risk-adjusted performance relative to the baselines.
- **H5 (strategy improvement via scaling):** Scaling exposure with risk or return forecasts improves net risk-adjusted performance relative to the simple volatility-targeting baseline.
- **H6 (momentum):** Combining carry with currency momentum improves net risk-adjusted performance and reduces crash exposure.
- **H7 (intra-month risk management):** Daily de-risking triggers reduce drawdown and expected shortfall net of costs relative to monthly-only rebalancing.

### 5.4 Metrics and tests

- **Strategy metrics:** annualized return, volatility, Sharpe ratio (net), maximum drawdown, expected shortfall (95%, monthly), skewness, turnover, performance in stress episodes.
- **Strategy comparison:** Sharpe ratio difference tests robust to non-normality and correlation between strategies (e.g., Ledoit-Wolf bootstrap), plus bootstrap confidence intervals.
- **Forecast evaluation:** out-of-sample R² relative to the HAR baseline, MSE of log realized volatility, QLIKE loss; Clark-West test for nested model comparisons.
- **Multiple testing:** Benjamini-Hochberg (primary) and Holm (robustness) across each logged family of tests.

### 5.5 Exploration vs. confirmation

The constraint is statistical, not computational: the more variants tested, the more likely the best one is lucky.

- **Exploration (discovery period only):** broad parameter grids are allowed. Every variant is logged in `variant_log.csv`, and the total count is used in multiple-testing adjustments.
- **Report the whole grid, not the best cell.** Show the distribution of results (e.g., share of variants beating the baseline) and sensitivity heatmaps across neighboring parameters. A real effect shows up as a broad stable region; an isolated peak is treated as noise.
- **Selection adjusts for the number of trials:** use BH across the logged family and the deflated Sharpe ratio (Bailey and López de Prado) when picking candidates.
- **Tag every variant** in `variant_log.csv`:
  - `origin`: `pre-registered` (listed in a stage prompt before running) or `grid` (found by exploration).
  - `mechanism`: `ex-ante` (economic reason stated before testing), `ex-post` (reason proposed after seeing the result), or `none`.
  - Nothing is excluded for lacking a mechanism. The tags make it possible to report, for example, whether pre-registered ideas with an ex-ante mechanism hold up better than grid finds.
- **Two tiers in Stage 7:**
  - **Primary set** (small, target ~5, frozen in the decision log before Stage 7): the headline candidates. Fewer tests means more power after multiple-testing correction, which matters because 5 years of evaluation data gives low power.
  - **Secondary set** (any number): every other variant that passed validation. Run on the evaluation period, reported in full, with multiple-testing correction across the secondary set, and labeled exploratory. *(Stage 7 reading of "passed validation": named as a candidate in a stage review before the evaluation, D7.4.)*
  - Conclusions in the final summary rest on the primary set; interesting secondary results are reported as findings that need further confirmation.

### 5.6 Timing: what a dated observation means

**Daily data.**
- A value dated day $d$ is the Bloomberg closing snapshot of that day.
- For FX (spot, forward points, bid/ask) and options, the snapshot is assumed to be the **New York close, 5 pm ET** (`docs/data_dictionary.md`, "Close times"). All currencies are therefore observed at the same moment, not at their own local closes. For Asian currencies, whose onshore markets are closed by then, the price reflects offshore trading or the last quote.
- Other inputs are stamped at or before that moment: US equities close at 4:00 pm, VIX at 4:15 pm, and foreign yields and local rate fixings earlier in the day.
- Fed funds and SOFR are published the next morning, so they are stored lagged by one weekday (D0.9).

**Monthly data.**
- A monthly observation labelled with month $m$ means the values at the **end** of month $m$: the close of its last weekday (D0.6). "2015-01" means the close of 2015-01-30. It is not a monthly average and not the first day of the month.
- A signal at month-end $m$ may use only what was known at that close.

**Signals, trades and returns.**
- A signal formed at month-end $t$ uses data up to the close of $t$.
- Monthly trades are assumed to execute at that same snapshot. This is an idealization; transaction costs are added from Stage 2.
- The return earned is $r_{t+1} = \log S_{t+1} - \log F_t$. It is realized over the following month and named by that month (D0.2): a position formed at the end of January 2015 earns the **February 2015** return.

**Dating of stored series (D1.12).** Every row carries the date at which its content becomes known:
- signals and weights are dated by their formation month-end $t$;
- realized returns are dated by their realization month-end $t+1$.

So the February 2015 return is stored on 2015-02-27, and the return row dated 2015-01-30 is the January return. Portfolio returns pair the weights dated $t$ with the returns dated $t+1$, in one explicit, checked step.

**Worked example: the monthly observation for 2015-01.**

| Input | Value used for "2015-01" | Rule |
|---|---|---|
| Month-end date | 2015-01-30, a Friday (2015-01-31 is a Saturday) | last weekday of the month (D0.6) |
| FX spot and 1M forward | New York close on 2015-01-30. A currency without spot or 1M forward that day uses its latest earlier weekday within 3 weekdays, recorded in `source_date` and `is_fallback` | D0.6 |
| Options | the same day as that currency's FX `source_date` | Stage 3 alignment rule (decision log, open issues) |
| Daily macro (VIX, equities, yields, ...) | each series' close on 2015-01-30, with the same 3-weekday backward fallback applied per series. If a US holiday falls on a month-end, a macro value can come from an earlier day than the FX values; it is still known at the close | `macro_monthly` (data dictionary) |
| Fed funds | the value for 2015-01-29 | 1-weekday lag (D0.9) |
| CPI, M2 | December 2014 values, published during January 2015 | 1-month lag (D0.9) |
| Nominal GDP | the 2014-Q3 value. The 2014-Q4 advance estimate, published on 2015-01-30, enters only at the end of February 2015 | 2-month lag after quarter-end (D0.9), conservative |
| Carry signal and weights | $c = \log S - \log F$ from the 2015-01-30 FX values, and the resulting weights, stored with date 2015-01-30 | `CLAUDE.md`, D1.12 |
| Return earned | $\log S_{\text{2015-02-27}} - \log F_{\text{2015-01-30}}$: the February 2015 return, stored with date 2015-02-27 | D0.2, D1.12 |
| Daily returns in the holding period | 2015-02-02 to 2015-02-27 (20 weekdays): spot log return plus $c/20$ carry accrual per day, adding up exactly to the monthly return | D1.5 |

## 6. Stages

### Stage 0: Repository setup, data inventory, design lock

**Notebooks:** `00_data_inventory.ipynb`, `01_data_cleaning.ipynb`

**Tasks:**
- Set up the repo structure, `CLAUDE.md`, `.gitignore`, and empty `decision_log.md`.
- Inventory every file in `data/`: tickers, fields, frequency, start and end dates, missing data, quote conventions.
- Build the currency universe: list all currencies and classify G10 vs EM. Flag pegged or managed currencies and capital-control cases.
- Options coverage: which currencies have ATM implied vol, risk reversals, butterflies; which deltas (25D, 10D) and tenors; date coverage per currency.
- Macro coverage: list all macro series, source, frequency, and date range.
- Check for daily spot and forward data, bid/ask quotes, and any event-related data (e.g., FOMC dates, fed funds futures).
- Standardize all spot and forward data to the convention in `CLAUDE.md`. Document every conversion.
- Data-specific checks (from a first look at the files, see Section 8):
  - Raw files are long format (date, ticker, field, value) with `value` stored as strings; convert to numeric and pivot.
  - Forward tickers (e.g., `AUD1M Curncy`, `BCN1M Curncy`) are forward points, not outright forwards. The point scale differs by currency. For each currency, derive the scale, compute outright forwards, and verify by backing out the implied annualized rate differential and comparing it with known policy-rate differentials at several dates. Some series (e.g., PHP and PEN NDF points) look suspicious and must be checked.
  - Map NDF tickers to currencies (likely BCN=BRL, CHN=CLP, CLN=COP, IHO=IDR, IRN=INR, KWO=KRW, PPN=PHP, PSN=PEN) and verify.
  - Quote direction: spot tickers mix USD-per-foreign (AUD, EUR, GBP, NZD) and foreign-per-USD (all others). Options tickers are XXXUSD or USDXXX; risk reversal sign must be aligned to "foreign currency depreciation" consistently.
  - Non-trading days: rows exist on some holidays and a few Sundays; define the trading calendar and how month-end is chosen.
  - Pegged or managed currencies (HKD, DKK, CNY, possibly SGD): decide inclusion rules in advance. CNY has spot but no forwards; CNH starts 2010-08.
- Define the universes per Section 5.2 and record exclusion rules with reasons.
- De-duplicate macro series that appear in more than one file; build a macro feature table with documented publication lags for low-frequency series.
- Produce a data coverage heatmap (currency × month) and save cleaned panels as parquet.
- Write `docs/data_dictionary.md`.
- Set and record the sample split dates.

**Gate checklist:**
- Theo can state from memory: number of currencies, G10 vs EM lists, which have options data, what macro series exist, which frequencies are available, sample start and end.
- Quote conventions verified with spot checks on several currency pairs.
- Sample split dates recorded in the decision log.

### Stage 1: Baselines

**Notebooks:** `02_baseline_carry.ipynb`, `03_vol_targeting_baseline.ipynb`

**Tasks:**
- Classic monthly carry: rank currencies by carry at month-end, long top k, short bottom k, equal weight, hold one month. Run for G10, EM, and the combined universe. Choose k in advance and document it, with sensitivity to other k values reported as exploration. **Fixed before Stage 1:** k per universe in D1.2, and the k grid in D1.3.
- Volatility-targeting baseline: scale the carry portfolio by target vol / forecast vol. Forecast vol from trailing daily portfolio returns (e.g., 63-day window or EWMA). If daily data is unavailable, use trailing monthly returns and note the limitation. Set the target vol equal to the unscaled baseline's realized vol over the discovery period. Cap leverage (e.g., 2x). **Fixed before Stage 1 (D1.6):** the primary forecast is the ex-ante volatility of the current weights, from the 63-day covariance of daily currency returns; EWMA (λ = 0.94) is exploration; the cap is 2x.
- Return construction: monthly excess return r_{t+1} = log(S_{t+1}) - log(F_t) using the 1M forward at month-end t (standard approximation; document the value-date mismatch). Daily portfolio returns for vol estimation: spot log return plus daily carry accrual, documented in the notebook.
- Run baselines on both the full universe and the options universe (Section 5.2).
- Sanity check: correlate the G10 and EM baselines with the published carry benchmark indices in `fx_carry_benchmarks_long`. Explain material differences.
- Outputs: performance table, cumulative returns, drawdowns, rolling Sharpe, performance in stress episodes (e.g., 2008, March 2020, 2022, August 2024; the last two fall in the evaluation period and are not looked at until Stage 7), turnover.

**Gate checklist:**
- Baseline behavior consistent with published carry benchmarks and the literature (positive average return, negative skew, crash episodes); any material differences explained.
- Theo can explain why vol targeting changes the return profile.

### Stage 2: Transaction costs

**Notebook:** `04_transaction_costs.ipynb`

**Tasks** (cost-model decisions D2.1 to D2.6 in the decision log, agreed before Stage 2):
- **Primary cost model (D2.1): conservative full round trip every month.** Bid/ask quotes exist for spot and forward points. Every position is treated as opened and closed every month, whether or not the currency stays in the portfolio: a long position buys the 1M forward at the ask at $t$ and closes at the spot bid at $t+1$; a short position sells the forward at the bid and closes at the spot ask. This is a common, conservative convention in the academic carry literature and an upper bound on the cost of a monthly forward strategy. The cost depends on gross exposure, not on turnover.
- **Trading-realistic model as a robustness check (D2.2):** continuing positions in deliverable forwards are rolled with an FX swap and pay only the forward-point spread; changed positions pay spot and forward spreads; NDFs settle at the fixing and pay only the new NDF's spread.
- **Zero and missing spreads (D2.4):** first diagnose whether zero-spread days are data artifacts (local holidays, stale runs, bid = ask = PX_LAST); treat artifacts and missing quotes with a backward-looking typical spread.
- **Scaled spreads (D2.3):** quoted Bloomberg spreads may differ from effective spreads paid by large institutions, and large trades add market impact, so report results under 0.5x, 1x and 2x quoted spreads. Compute the break-even cost multiplier for each baseline.
- **Fixed-cost robustness check (D2.5):** a constant cost level per currency, to show the effect of time-varying spreads (spreads widen in crises).
- Report gross and net side by side for the 8 Stage 1 baselines, with a cost decomposition by currency and component, and spreads over time for G10 and EM (D2.6).
- Add the cost model to `src/backtest.py` so all later stages use it.
- **Outcome (decision log, Stage 2):** ILS points treated as missing (D2.7); $h^P$ floored at zero (D2.8); 2016-09-21 spot quote break recorded, not corrected (D2.9). After the review, Theo set the primary level of D2.1 to **0.5x** quoted spreads, with D2.2 at 1x reported alongside every strategy (D2.10).

**Gate checklist:**
- Net performance of both baselines reported.
- Theo can explain how costs differ between G10 and EM and why.

### Stage 3: Regressions (return and risk predictability)

**Notebooks:** `05_targets_and_features.ipynb` (all Stage 3 targets and predictors; renamed from `05_risk_targets`, P3.1), `06_timeseries_regressions.ipynb`, `07_cross_sectional_regressions.ipynb`

**Tasks:**
- **Targets (05):** monthly realized volatility from daily returns (currency level and portfolio level), log realized vol, downside semi-volatility, and next-month return for directional tests.
- **Portfolio-level time series (06):** two parallel sets of regressions with the same features and the same standards.
  - Returns (H2): next-month carry portfolio return on each feature; controls for the portfolio's own average carry; Newey-West standard errors; out-of-sample R² vs. the historical mean.
  - Risk (H3): baseline is a HAR-style model using lagged realized vol at monthly and quarterly horizons (plus weekly if daily data allows).
  - Add each macro feature (rolling 60-month z-score, lagged) and portfolio-level aggregated option signals (e.g., long-leg minus short-leg average ATM vol and skew) one at a time on top of the HAR baseline.
  - Newey-West standard errors with a documented lag rule; BH and Holm corrections.
  - Expanding-window out-of-sample forecasts within discovery + validation; out-of-sample R² vs HAR; Clark-West tests.
- **Currency-level cross section (07):**
  - Risk Fama-MacBeth (H3): each month, regress next-month currency realized vol on within-class standardized signals (ATM vol, skew, butterfly, carry) plus own lagged realized vol. Newey-West on the time series of monthly coefficients.
  - Return Fama-MacBeth (H1): each month, regress next-month currency excess return on carry, option signals, and their interactions. Newey-West on the coefficient series.
  - Data processing: cross-sectional winsorization rule, z-score vs rank comparison, minimum cross-section size, G10 and EM run separately and pooled.
  - Robustness: pooled panel with two-way clustering and wild cluster bootstrap for comparison with Fama-MacBeth.
- **Signals, pre-specified:** primary tenor 1M (3M as robustness). Option signals: ATM implied vol, 25D risk reversal (depreciation-skew sign), 25D butterfly, and the volatility risk premium (implied vol minus trailing realized vol), a standard signal in the FX literature. Macro features: list fixed in the prompt before running (VIX, MOVE, JPM FX vol indices, DXY, equity and EM equity returns and drawdowns, commodities, 2s10s, BFCI, EMBI spread, dollar carry factor computed from average forward discount).
- Document every processing choice and the reason in the notebook header.
- **Outcome (decision log, Stage 3 and 3b):**
  - **Design:** fixed by D3.1 to D3.12. The primary portfolio risk target became plain RV in Stage 3b, with two-day RV kept as robustness (D3.17); there are no feature tiers (D3.18); absolute-return and lower-10% tail targets were added as secondary targets (D3.19), together with contemporaneous exposures (D3.20) and the carry-slope diagnostic (D3.21).
  - **Results (D3.23):** returns are not predictable (H1, H2). Currency-level risk is predictable from ATM and VRP beyond HAR; this is a cross-sectional result. No portfolio-level feature adds to HAR after BH, but HAR beats D1.6 out-of-sample. Nothing predicts tail months; the currency-level tail result is confounded by the dollar factor, and the dollar-neutral check was deferred to Stage 4 (D3.26), where it left the null unchanged (D4.15).

**Gate checklist:**
- One summary table covering H1, H2, H3 side by side, with the same metrics for return and risk predictability.
- Theo can explain: why control for carry in return regressions and lagged realized vol in risk regressions, why Fama-MacBeth for the cross section, why Newey-West, what out-of-sample R² measures.

### Stage 4: Signal to strategy

**Notebook:** `08_signal_to_strategy.ipynb`

**Tasks:**
- Pre-list all confirmation candidates in the prompt; any exploration grid follows Section 5.5 (log everything, report the whole grid).
- **Ranking channel (H4):** e.g., ranking on a composite of carry and the Stage 3 return forecast, risk-adjusted carry (carry / forecast vol), skew-penalized ranking.
- **Scaling channel (H5):** scaling by forecast risk and, if Stage 3 finds return predictability, by forecast return; portfolio-level scaling with forecast vol from Stage 3; currency-level inverse forecast-vol weights; macro-trigger overlays.
- Compare each variant against both baselines, net of costs, on discovery and validation separately. Costs per D2.10: D2.1 at 0.5x (primary) and D2.2 at 1x for every variant and baseline, D2.1 at 1x as the upper bound; an improvement is claimed only if D2.1 at 0.5x and D2.2 at 1x agree.
- Sharpe difference tests with BH correction across variants. Log all variants.
- **Outcome (decision log, Stage 4):**
  - **Design:** fixed by D4.1 to D4.14. Pre-registered candidates: three rankings (H4); three scaling forecasts, two inverse-vol weightings and five macro triggers (H5); plus a logged trigger grid. Evaluation: matched-volatility tail metrics, Ledoit-Wolf and block-bootstrap tests, BH families, and a claim rule with both cost models, both baselines and the validation sign.
  - **Results (D4.15):** H4 and H5 are not supported. All 80 verdicts are "not supported", and each channel adds roughly zero net Sharpe. Volatility tilts lower volatility but worsen skewness and matched-vol tails: volatility is predictable, crash risk is not. Scaling and triggers helped in the GFC and COVID only.
  - **Review (D4.16, D4.17):** no revision. The Stage 7 primary set is frozen later (R1 Combined at most as a weak-prior candidate). The observation that monthly rules react late is carried to the Stage 6 design.

**Gate checklist:**
- Results reported for every pre-listed variant.
- Clear statement of whether H4 and H5 hold, and how much each channel adds beyond the baselines.

### Stage 5: Extensions (momentum, LASSO)

**Notebooks:** `09_momentum.ipynb`, `10_lasso_vol_forecast.ipynb`

**Tasks:**
- **Momentum (09):** standard cross-sectional currency momentum with conventional formation windows chosen in advance (e.g., 1-month and 12-month). Standalone performance net of costs, correlation with carry, behavior in carry crash periods, combined carry + momentum (e.g., risk-parity blend). Tests H6.
- **LASSO (10):** LASSO and Elastic Net predicting both next-month portfolio return and next-month log realized vol, with the same feature set and the same procedure for each target. Features: HAR terms, macro features, aggregated option signals. Standardize features within the training window. Choose the penalty by time-series cross-validation inside the training window only. Expanding-window re-estimation. Report feature selection frequency across windows. Compare against HAR and the best single-feature model; plug forecasts into vol targeting and compare net performance.
- **Design (decision log, Stage 5; D5.1 to D5.11).** Stage 5 answers two questions left by Stages 1 to 4:
  - **A (H6):** if crashes cannot be predicted, can carry's crash risk be diversified with momentum? Signals MOM1 and MOM12 (excess returns, no skip), G10, EM and Combined; one blend only, the static 50/50 (the risk-parity example is dropped, D5.4); claims on net Sharpe and matched-volatility ES95 against the unscaled carry baseline (D5.6).
  - **B (LASSO):** is the Stage 3 forecasting null robust to combining all features? LASSO and Elastic Net with the controls unpenalized, out-of-sample window 2014-01 to 2021-06. A forecast enters vol targeting only if it beats its benchmark out of sample (D5.10); otherwise the strategy step is not run.
- **Outcome (decision log, Stage 5 and 5b; D5.12 to D5.16).**
  - **A (H6): not supported.** All 12 claims fail under both cost models. One-month momentum hedges carry's crash months, but only persistent ones: it is a one-month timing rule on carry (it turns short carry after a bad carry month), so it loses in sudden crashes and rebounds, and its turnover (30 a year) costs the rest. This is the same lagged-reaction pattern as vol targeting and the Stage 4 rules.
  - **B: the null is robust.** LASSO and Elastic Net do not beat HAR or the carry-spread control out of sample (smallest BH q 0.29); cross-validation keeps no feature in most windows; no forecast passes D5.10.
  - **Stage 5b:** row ownership fixed so every notebook can be rerun alone; REV12 (minus MOM12) logged as an ex-post candidate for the Stage 7 secondary set (D5.15).

**Gate checklist:**
- Momentum results net of costs, including crash-period analysis.
- LASSO out-of-sample comparison vs HAR, with selection frequency table.

### Stage 6: Intra-month risk management (daily)

**Notebook:** `11_daily_risk_management.ipynb`

**Prerequisite:** daily spot and forward (or daily spot plus carry accrual) data confirmed in Stage 0.

**Tasks:**
- Keep the monthly ranking. Add daily de-risking triggers based only on information at the close of day t, executed at t+1. Candidate triggers (pre-listed): short-to-long EWMA vol ratio of the portfolio, VIX jump, drawdown since month start, FOMC-day market reaction (e.g., large 2-year yield move) if direct surprise data is unavailable.
- Pre-specified re-entry rule (e.g., re-enter at next month-end or after the trigger reverses).
- Simpler alternative for comparison: weekly re-estimation of vol targeting.
- Data notes: 1W forwards exist only for the G10 file, so any weekly rebalancing of positions is G10-only; daily de-risking can use spot plus carry accrual for all currencies. FOMC dates must be added from the Federal Reserve website.
- Report drawdown, expected shortfall, number of triggers, false triggers, turnover, and net performance vs monthly-only strategies. Tests H7.
- **Before running:** fix how intra-month trades are costed under D2.1 at 0.5x and D2.2 at 1x (D2.1 is defined for monthly round trips only), and how extreme off-month-end quoted spreads are treated (decision log, Stage 2 open issues).
- **Design (decision log, Stage 6; D6.1 to D6.14; changes outline tasks).** Stage 6 answers one question (Question C): every crash-helping rule of Stages 1 to 5 reacts to the previous month (D5.12); does the same reaction, made faster, reduce ES and drawdown at equal volatility, net of costs? The tasks above change as follows:
  - **Rule A (D6.3):** vol targeting re-estimated weekly, in a 2×2 table of estimator (D1.6 63-day sample, EWMA 0.94) × frequency (monthly, weekly). This is the outline's comparator, extended with the standard fast estimator.
  - **Rule B (D6.4):** the Stage 4 VIX trigger (D4.5) checked daily, with its parameters unchanged. It replaces the outline's "VIX jump".
  - **Rule C (D6.5):** a stop-loss on the return since month start (Kaminski and Lo 2014), cut to 0.5 until the next month-end; sensitivity over three thresholds. It is the outline's "drawdown since month start".
  - **Dropped (D6.6):** the FOMC-day trigger (external data; an event-risk question) and the short-to-long EWMA volatility ratio trigger (a thresholded form of Rule A). No 1W forwards are needed: scale changes adjust the 1M forwards already held.
  - **Execution (D6.2):** signals at the close of day $d$ trade at the close of $d+1$; a same-close version is reported as a non-tradable diagnostic of the one-day lag.
  - **Costs and quotes (D6.8, D6.9):** intra-month reductions pay the spot half-spread and increases the 1M forward half-spread of the execution day, under both cost models; extreme quotes that reverse the next day are replaced by the trailing median.
  - **Universes and claim (D6.11, D6.12):** G10, EM, Combined; both monthly baselines; one tail claim per variant (ES95 at matched volatility, Sharpe not lower), families `H7-...`.
- **Outcome (decision log, Stage 6; D6.15 to D6.19).**
  - **H7: not supported** (0 of 12 verdicts, under both cost models). Reacting inside the month does not reduce ES95 at matched volatility against both monthly baselines.
  - **Why:** mainly timing, not costs. The stop-loss acts after most of a crash month's loss; the fastest crashes are one- or two-day jumps; the daily VIX trigger cuts before rebounds and is worse than its month-end version; weekly vol targeting improves the tail only when both the estimator and the frequency are fast, and only slightly. One day of execution lag costs little.
  - **One hint:** the stop-loss in EM improves the tail significantly against the unscaled baseline only (possible Stage 7 candidate, carried with all three universes, D6.18).
  - **Stage 6b (D6.18 to D6.21):** text corrections, and the daily versions of the other four Stage 4 triggers (JPM FX vol, EMBI, financial conditions, MSCI World drawdown), added after the results and tested in their own families (`H7X`). None is supported; each is worse than its month-end version in discovery (Sharpe lower in all 12 cells), as for VIX. Their COVID gains come from the trigger already being on at the end of 2020-02, not from checking daily.
  - **Stage 6 adds no strong candidate.** Two weak hints for Stage 7: the stop-loss (all three universes as one block, EM stated in advance) and weekly EWMA vol targeting (secondary set). The hedging overlay (D4.6) is not pursued (D6.21).

**Gate checklist:**
- Trigger timing verified (no same-day execution).
- Theo can explain whether the improvement, if any, survives costs and why.

### Stage 7: Final evaluation and write-up

**Notebooks:** `12_evaluation_checks.ipynb`, `13_final_evaluation.ipynb`, `14_summary.ipynb` (three notebooks since D7.2; the original plan was `12_final_evaluation.ipynb` and `13_summary.ipynb`)

**Tasks:**
- Freeze the primary set (target ~5 plus both baselines) and the secondary set in the decision log before running (Section 5.5).
- Run once on the evaluation period. Report every candidate in both sets, including those that fail.
- Sharpe difference tests and bootstrap confidence intervals.
- Summary notebook: key tables and figures across all stages, hypothesis-by-hypothesis conclusions.
- Update README with findings.
- **Design and freeze (decision log, Stage 7; D7.1 to D7.13; committed before any evaluation-period computation; changes outline tasks).** Stage 7 answers two questions on the 60 evaluation months:
  - **A (strategies):** do the weak candidates of Stages 4 to 6 still beat their baselines? **B (forecasts):** does the project's only positive finding, that volatility is predictable, hold? The power and the reading of each outcome are recorded in advance (D7.1): with a Sharpe standard error of about 0.45, the evaluation can detect failure and overfitting, not prove a small improvement.
  - **Two steps (D7.2):** Stage 7a (notebook 12) records the freeze, computes the deflated Sharpe ratios on pre-evaluation data and runs the evaluation-period data checks of D0.12 and D7.8, with no evaluation-period return; Theo approves every CIP episode class; then Stage 7b runs notebook 13 once and notebook 14 summarizes.
  - **Primary set (D7.3):** R1 Combined (S4-003; H4 Sharpe claim) and SL-1.0 in G10, EM and Combined as one block (S6-010 to S6-012; H7 tail claim, EM stated in advance), with both baselines in all four universes. **Secondary set (D7.4), exploratory:** REV12 (S5-013 to S5-015) and VTW-EW (S6-004 to S6-006); "passed validation" is read as "named as a candidate in a stage review before the evaluation".
  - **Forecast replication (D7.5), family `EVAL-H3`:** HAR against the historical mean for the four portfolios; ATM and VRP beyond HAR in the three cross-sections.
  - **Tests and verdicts (D7.6):** the D4.9 tests; families `EVAL-PRIMARY` (7 tests), `EVAL-SECONDARY` (9), `EVAL-H3` (10), BH and Holm per family and decision cost model; labels confirmed, cost-dependent, not confirmed, plus the direction relative to discovery.
  - **Also fixed in advance:** the DSR inputs (D7.7), the code path and separate `evaluation_...` tables with no new variants (D7.9), the stress episodes 2022, 2024-08 and 2025-04 (D7.10), and the handling of any deviation after unblinding (D7.11).

**After Stage 7 (in chat with Claude):** final project summary, resume update based on this project's results, and a memorization sheet of key numbers, methods, and likely follow-up questions. **End-of-project review (D1.16):** Theo returns to each stage's chat for the deferred gate quiz and his own explanation of that stage's notebooks.

## 7. Decision Log Template

Keep `docs/decision_log.md` in this format:

```markdown
## Stage X: <name>
**Date:**
**What was done:**
**Key results:** (numbers with sample period, gross/net)
**Decisions and reasons:**
**Open issues / revisit later:**
**Variants added to log:** (count, running total)
```

## 8. Data Facts and Open Questions

### 8.1 What we already know (first look at the 13 parquet files)

- **Files:** `g10_fx_spot_forward_long.parquet`, `em_fx_spot_forward_long.parquet`, `g10_fx_options_long.parquet`, `em_fx_options_long.parquet`. Long format: date, ticker, field, value.
- **Frequency and range:** daily, 2007-01-01 to 2026-06-30.
- **Fields:** PX_LAST, PX_BID, PX_ASK for every series, so bid/ask-based transaction costs are feasible.
- **Spot universe (30 currencies):**
  - G10 file (11): AUD, CAD, CHF, DKK, EUR, GBP, HKD, JPY, NOK, NZD, SEK. HKD (pegged) and DKK (EUR peg) are in this file but are not G10 in the usual sense.
  - EM file (19): BRL, CLP, CNH, CNY, COP, HUF, IDR, ILS, INR, KRW, MXN, MYR, PEN, PHP, PLN, SGD, THB, TRY, ZAR.
- **Forwards:** tenors 1W (G10 only), 1M, 3M, 6M, 12M. Deliverable forwards for most; NDFs for BRL, CLP, COP, IDR, INR, KRW, PHP, PEN. CNY has no forwards. CNH forwards start 2010-08.
- **Options (24 currencies):** all 11 in the G10 file, plus 13 EM (BRL, CNH, CNY, HUF, ILS, INR, KRW, MXN, PLN, SGD, THB, TRY, ZAR). No options for CLP, COP, IDR, MYR, PEN, PHP. CNH options start 2011-02.
- **Option fields:** ATM implied vol (V), 25D and 10D risk reversals (R) and butterflies (B), tenors 1W, 1M, 3M, 6M, 1Y.
- **Macro and rates data (nine additional files, daily unless noted, 2007-01 to 2026-06/07):**
  - `global_risk_long`: VIX, MOVE, JPM FX vol indices (EM, G7, Global), DXY, SPX, NDX, RTY, MSCI World, MSCI EM, BCOM, WTI, Brent, copper, gold, UST 2Y/10Y, 2s10s.
  - `macro_market_proxies_long`: Bloomberg US Financial Conditions Index, effective fed funds, SOFR (from 2018-04), 2Y/10Y government yields for AU, CA, DE, JP, UK; low-frequency US macro: CPI YoY and CPI NSA (monthly), M2 YoY (monthly), nominal GDP (quarterly). Several tickers duplicate `global_risk_long` and must be de-duplicated.
  - `em_risk_long`: JPM EMBI Global spread (likely; verify).
  - `fx_carry_benchmarks_long`: three published FX carry indices (likely Deutsche Bank G10 and balanced Currency Harvest, and a Bloomberg EM carry index; verify). Useful for sanity-checking the Stage 1 baseline.
  - `usd_riskfree_long`: 3M US Treasury bill.
  - `g10_interest_rates_long`, `g10_rates_gaps_long`, `em_interest_rates_long`, `em_onshore_rates_long`: interbank rates (LIBOR, IBORs), OIS curves, and local money-market and swap rates. Many legacy IBORs stop in 2021 to 2024 (LIBOR cessation), and some EM series stop early.
- `FX_extra_data.xlsx` was described as the raw source of five of the parquet files (`usd_riskfree`, `fx_carry_benchmarks`, `g10_rates_gaps`, `em_onshore_rates`, `em_risk`). **Stage 0 finding:** the workbook was **not delivered** to `data/raw/`, so the statement that its values match could not be re-checked. Two metadata CSVs were delivered instead (`ticker_manifest.csv`, the requested tickers and fields, and `download_coverage_summary.csv`, requested versus fetched counts per group); notebook 00 uses the manifest to list tickers that were requested but not delivered. The parquet files are the only data source.
- **Stage 0 finding, PHP forwards:** PHP has **two forward families**: `PHP{tenor}` (complete, tracks the local PHIREF rate; the primary family) and the NDF family `PPN{tenor}` (coverage collapses after 2016; reference only, excluded as `PHP_PPN`). See decision D0.5.
- **Stage 0 finding, NDF prefixes:** the KRW and IDR NDFs use the non-standard prefixes **KWO** and **IHO** (not KWN and IHN). The mapping was verified in notebook 01 (decision D0.7 and `docs/data_dictionary.md`).
- **No event data** (FOMC dates, policy surprise measures). FOMC dates can be added from the Fed website if needed in Stage 6. *Not used: Stage 6 drops the FOMC trigger (D6.6).*

### 8.2 Still to resolve in Stage 0

Status after Stage 0 and Revision 1 (decision numbers refer to `docs/decision_log.md`):

- Verify the identity of ambiguous tickers (carry benchmarks, EMBI spread, EM rate series). **Resolved (D0.10):** benchmarks accepted as likely, EMBI spread confirmed; the 13 unidentified rate tickers are not used beyond the Stage 0 CIP check.
- Use the interest-rate files to cross-check forward-point scaling via covered interest parity: implied differential from forwards vs. observed short-rate differential. Large persistent gaps flag either a scaling error or a genuine CIP deviation (expected for some NDF currencies). Forwards remain the primary carry source because they are what is traded. **Resolved (D0.7, D0.11, D0.12):** CIP cross-check done; a month-by-month CIP gap screen added in Revision 1 (`outputs/tables/cip_gap_episodes.csv`).
- Release lags for low-frequency macro (CPI, M2, GDP): series are stamped at period end but published weeks later and GDP is revised. Lag them by their publication delay before use. **Resolved (D0.9).**
- Forward point scaling per currency, verified against policy-rate differentials. **Resolved (D0.7).**
- Inclusion rules for HKD, DKK, CNY, CNH, SGD and any currency with regime breaks or capital controls. **Resolved (D0.5, D0.11):** including the THB start date and machine-readable membership in `outputs/tables/currency_metadata.csv`.
- Whether to use 1M forwards for monthly returns and how to compute daily forward returns (daily mark-to-market of the held forward vs. spot return plus carry accrual). **Partly resolved:** 1M forwards for monthly returns (CLAUDE.md data conventions). For Stage 1 volatility estimation, daily returns are spot log returns plus daily carry accrual (D1.5). Daily mark-to-market of the held forward is **still open** for Stage 6. Stage 2 does not need it, because its cost model is monthly (D2.1). **Resolved for Stage 6 (D6.7):** D1.5 daily returns only; daily mark-to-market is not used.
- Is any event data (FOMC dates, policy surprise measures) available? **Resolved: no.** FOMC dates must be collected externally for Stage 6 (decision log, open issues). *Stage 6 does not use them (D6.6).*
- Baseline specification choices (k, weighting, rebalancing day), fixed before Stage 1 runs. **Resolved (D1.1 to D1.12):** fixed before Stage 1, including k per universe, the k grid, month-end mid prices, the vol-targeting method, the missing-data rule and the dating convention.
