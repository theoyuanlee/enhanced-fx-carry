# Discussion Log

This file records the discussions between Theo and Claude (chat) that shaped the project: questions raised, answers and reasoning, alternatives considered, and who proposed what. It complements `decision_log.md`, which records only final decisions and results.

Purpose: if the project is continued by another person or AI, this file explains *why* the project looks the way it does.

Entry format:

```markdown
## Stage X: <name> (<date range>)
**Context:**
**Questions raised and answers:**
**Decisions (who proposed):**
**Alternatives considered and rejected:**
**Open items carried forward:**
```

---

## Planning phase (before Stage 0, December 2026)

**Context:**
Theo decided to build an FX carry research project from scratch in a new public repo, using Bloomberg data (13 parquet files, daily, 2007-01 to 2026-06). The repo will be used for job applications. Workflow: Claude (chat) writes stage prompts and reviews results; Claude Code writes the code.

**Questions raised and answers:**

- *Is a project built on regressions plus position and ranking changes too "toy"?*
  Claude's view: the methods are standard, and the signals are known in the literature, so the project does not claim a novel model. Its value lies in rigor: correct data handling, avoiding look-ahead, honest out-of-sample testing, and multiple-testing control. Most real quant research looks like this.
- *Should we add machine learning or many more factors to make it fancier?*
  Claude advised against adding complexity for its own sake: with a few hundred monthly observations and low signal-to-noise, flexible models mostly fit noise, and more factors worsen multiple testing. Useful additions are those that answer obvious questions: a simple volatility-targeting baseline, transaction costs, currency momentum (literature-backed, different skew profile from carry), and LASSO/Elastic Net as a regularized forecaster.
- *What is volatility targeting?*
  Scale exposure by target vol / forecast vol, with forecast vol from recent realized volatility. Reference: Moreira and Muir (2017, Journal of Finance), which includes currency carry. Later work questions how much survives real-time implementation. It is the simplest form of exposure scaling, so any signal-based scaling must beat it.
- *Momentum references?* Menkhoff, Sarno, Schmeling, Schrimpf (2012, JFE), "Currency Momentum Strategies": momentum returns differ from carry (slightly positive vs. negative skew) and are sensitive to transaction costs. Asness, Moskowitz, Pedersen (2013, JF), "Value and Momentum Everywhere": use simple standard definitions to limit data mining.
- *Were the earlier regression setups reasonable?*
  Claude identified issues to fix in the new design: (1) no control for lagged realized volatility, so "signals predict risk" could just reflect volatility persistence; (2) |r| and r² of monthly returns are noisy risk proxies; realized vol from daily data is better; (3) cross-sectional z-scores with ~10 currencies per group are noisy; ranks are a robust alternative; (4) only ~20 currency clusters, too few for reliable clustered standard errors; Fama-MacBeth is the standard alternative for cross-sectional predictability; (5) univariate-only macro regressions cannot show incremental information; (6) event thresholds (80th/20th percentiles) add researcher degrees of freedom.
- *How long should the evaluation period be? Is one or two years enough?*
  No. Annualized Sharpe standard error is roughly sqrt((1 + SR²/2) / T): about 1.1 for one year, 0.76 for two years, still about 0.48 for five years. The evaluation period cannot prove an improvement; it detects overfitting and failure. Proposed: final ~5 years, chosen chronologically, not by which crises it contains.
- *Why limit the number of strategy variants if computation is cheap?*
  The constraint is statistical. With ~19 years of data (Sharpe SE ≈ 0.23), the best of 270 independent zero-skill strategies has an expected Sharpe near 0.23 × sqrt(2 ln 270) ≈ 0.77. Resolution: explore freely in discovery, log everything, report the whole grid (stable regions vs. isolated peaks), and adjust selection for the number of trials (BH, deflated Sharpe ratio).
- *Why only ~5 candidates in Stage 7 when there are many tests?*
  Fewer tests keep power after correction, which matters with only 5 years of evaluation data. Theo worried about losing interesting findings, so a two-tier design was adopted (see decisions).
- *Is "risk prediction" the right central hypothesis?*
  Theo argued that a new study should treat all hypotheses equally, since return predictability might appear this time. Claude agreed: presetting a conclusion biases the design. Hypotheses were rewritten symmetrically (H1 to H7), with matched controls and standards for return and risk predictability.
- *Can Claude read the repo?* Yes. The repo is public, so Claude can download all files and parse notebooks (markdown, code, text outputs) in its sandbox, which avoids context limits. Private-repo access through the connector was not tested.

**Data findings (from Claude inspecting the files):**
- 30 spot currencies (11 in the G10 file including HKD and DKK, 19 EM). CNY has no forwards; CNH starts 2010-08.
- Forwards are forward points with currency-specific scale; some series (PHP, PEN NDF points) looked suspicious (Stage 0 outcome: PHP has two forward families, see D0.5; all scales verified, see D0.7). Verification plan: back out implied rate differentials and compare with short-rate differentials from the rates files (covered interest parity check).
- 24 currencies have options (ATM vol, 25D/10D risk reversals and butterflies, 1W to 1Y). No options for CLP, COP, IDR, MYR, PEN, PHP.
- Bid/ask exists for all series, so transaction costs can use actual quotes.
- Macro and rates files cover VIX, MOVE, JPM FX vol indices, DXY, equities, commodities, UST yields, BFCI, EMBI spread, IBOR/OIS rates, carry benchmark indices, and low-frequency US macro (needs publication lags).
- `FX_extra_data.xlsx`: Claude checked the copy uploaded to the planning chat; its five sheets match five parquet files (`usd_riskfree`, `fx_carry_benchmarks`, `g10_rates_gaps`, `em_onshore_rates`, `em_risk`). Stage 0 later found the workbook was not placed in `data/raw/`; the parquet files are the only data source.

**Decisions (who proposed):**
- Build as a standalone project; no references to or comparisons with any earlier version; resume will use only this project's results (Theo).
- Locked evaluation period, final ~5 years; proposed split discovery 2007-01 to 2018-06, validation 2018-07 to 2021-06, evaluation 2021-07 to 2026-06 (Claude; confirmed in Stage 0 as D0.1).
- Volatility-targeting baseline alongside classic carry (Claude).
- Transaction costs from bid/ask, applied from Stage 2 onward (Claude).
- Universes: G10 = 9 currencies excluding HKD and DKK; options universe defined separately; option-signal strategies compared with a baseline on the same universe (Claude).
- Symmetric hypotheses (Theo proposed, Claude agreed).
- Two-tier Stage 7: small pre-registered primary set for headline conclusions, unlimited secondary set reported as exploratory with correction (compromise after Theo's objection).
- Variant tags `origin` and `mechanism`; no variant excluded for lacking a mechanism (Theo).
- Output versioning: default name for current version, suffix `__v{N}_{YYYYMMDD}` for kept old versions, `artifact_registry.md` with required/reference/temporary status, cleanup at the end (Theo proposed, Claude refined).
- Detailed notebook documentation: explanations before each step, LaTeX formulas, worked numerical examples, interpretation after each result, `methods_notes.md` (Theo proposed, Claude specified).
- English for all repo artifacts; chat in Chinese (Theo).
- Public repo, used for job applications; existing rule against printing large slices of raw data is sufficient (Theo).
- Claude reads all previous notebooks each stage, not just summaries (Theo).
- This discussion log, updated at the end of each stage (Theo).

**Alternatives considered and rejected:**
- Adding ML for return prediction to make the project look more sophisticated: rejected as likely overfitting without a clear question.
- Running all combinations and picking the best: rejected; replaced by logged exploration with trial-adjusted selection.
- One- or two-year evaluation period: too little power.
- Reading only the last stage summary each stage: rejected by Theo; earlier outputs and methods may matter.
- Stricter limits on printing data in a public repo: rejected by Theo as unnecessary.

**Open items carried forward to Stage 0 (outcomes recorded in `decision_log.md`):**
- Confirm split dates, universes, and inclusion rules for pegged/managed currencies (resolved: D0.1, D0.5, D0.11).
- Verify forward point scaling and NDF ticker mapping (resolved: D0.7).
- Identify ambiguous tickers (carry benchmarks, EMBI, EM rate series) (resolved: D0.10).
- Add `.ipynb_checkpoints/`, `__pycache__/`, `.DS_Store` to `.gitignore` (done).

---

## Stage 0: Repository setup, data inventory, design lock (2026-12-18 to 2026-12-19)

**Note:** this entry was created on 2026-12-19 by moving the Q&A section out of `handoff_notes.md`. Other parts of the Stage 0 chat were not recorded in this format.

**Context:** see `decision_log.md`, Stage 0, and `outputs/stage_0_summary.md` (initial run, Revision 1, Revision 2). Stage 1 design choices (D1.1 to D1.11) were also agreed in the Stage 0 chat.

**Questions raised and answers** (the reference for consistency in later chats):

1. **Timing.**
   - All FX data are one Bloomberg closing snapshot, assumed to be New York 5 pm. This is an assumption, recorded in the data dictionary; Theo may verify the pricing source on Bloomberg.
   - Other inputs are stamped at or before that time, except fed funds and SOFR, which are lagged one day.
   - Month-end values use `month_end_values`: the last weekday, a backward-only fallback of up to 3 weekdays, and the same `source_date` for all instruments of a currency.
   - **Worked example, 2015-01:**
     - month-end = 2015-01-30, with FX, options and daily macro taken from that day;
     - fed funds from 2015-01-29;
     - CPI and M2 for 2014-12;
     - GDP for 2014-Q3;
     - the first return is $\log S_{\text{2015-02-27}} - \log F_{\text{2015-01-30}}$.
2. **CIP gap.** It is the forward-implied rate differential minus the observed local-minus-USD rate differential.
   - The screen uses 3M because the rate data are most complete there, and because 1M noise is multiplied by 12 when annualized (3M by 4).
   - **Class B:** a structurally segmented market that is internally consistent, with long-lasting and recurring deviations (NDFs, CNH).
   - **Class C:** an integrated market under temporary stress (e.g. KRW 2008).
   - Both classes are kept, because the forward prices are real and tradable.
3. **Step F.** It establishes which currency each NDF ticker family belongs to, because NDF tickers do not contain the ISO code. See also housekeeping item 2.
4. **Crossed quotes.** The BGN composite mixes contributors and times, so bid and ask can cross, mostly in illiquid series and on holidays. 0.05% of rows are affected; bid and ask are set to missing and flagged.
5. **RR alignment.** The aligned RR is the implied vol of the foreign-currency put minus the implied vol of the foreign-currency call, at equal delta. Higher means more expensive protection against foreign depreciation.
6. **MYR1M coverage.** It is the share of weekdays with MYR 1M forward data. It fell to 23 to 45% in 2016-11 to 2017-02, after the central bank's measures against offshore NDF trading.
7. **Missing data.** The rule was agreed in chat and is now LOCKED as D1.7.

**Decisions (who proposed):** recorded in `decision_log.md` (D0.1 to D0.12, D1.1 to D1.11).

**Alternatives considered and rejected:** not recorded.

**Open items carried forward:** see `handoff_notes.md`.
