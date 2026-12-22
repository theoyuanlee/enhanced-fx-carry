# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage. The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 4 chat (2026-12-22)

- **Stages 0 to 3** are complete (Stage 3 with the 3b revision).
- **Stage 4 is complete.**
  - **Design:** D4.1 to D4.14, proposed by Claude and agreed by Theo unchanged (2026-12-20).
  - **Run:** prompt [P4.1] to [P4.23]; commits `c708863` to `d46d37f`; `outputs/stage_4_summary.md`.
  - **Review:** reviewed in this chat; D4.15 to D4.17, all LOCKED (2026-12-22).
  - **Housekeeping:** the D3.26 dollar-neutral tail check and the shared cost helper (`backtest.strategy_net_returns`) were done in the Stage 4 run.
- **What Stage 4 found (short version; details in D4.15):**
  - **H4 and H5 are not supported.** All 80 verdicts are "not supported"; no test survives BH at $q \le 0.10$ in any family, under either decision cost model.
  - **Each channel adds roughly zero.** Median discovery $\Delta$Sharpe against the unscaled baseline: ranking −0.04, scaling −0.01, weighting 0.00, triggers −0.03. The median standard error of a Sharpe difference is 0.08.
  - **The failures have different causes:**
    - R3: cost (annual turnover 13.6);
    - triggers: timing (they fire after shocks, before rebounds);
    - scaling: forecast gains too small (better forecasts, no better net Sharpe).
  - **Volatility tilts lower volatility but worsen tails.** R1 Combined: skewness −0.75 against −0.39. W2 Options: skewness −0.82 against −0.32, and matched-vol ES95 −5.13% against −4.69%. Low-vol managed currencies (INR, CNH) hide jump risk. Together with H3CS-TAIL (unchanged after D3.26), this gives: volatility is predictable, crash risk is not.
  - **Scaling helped in episodes only.** It helped in the GFC (S2 and S3, median +3.6 pp) and COVID (triggers, +3.2 pp), but not over whole periods.
- **Gate:**
  - Stage 4 "results reported for every pre-listed variant" and "clear statement of whether H4 and H5 hold, and how much each channel adds": satisfied (`strategy_verdicts.csv`, summary Section 4).
- **Stage 5 has no pre-agreed design decisions yet.** The next chat first lists the open choices below in Chinese, with a proposed default and a reason for each, and says whether each method is standard. Theo confirms them, they are recorded, and only then is the Stage 5 prompt written.

## Working preferences (Theo)

- **Language:** discussion in chat is in Chinese. Prompts, code, notebooks and docs are in English (outline principle 7).
- **Guiding principle, stated by Theo:** *everything is judged from the standpoint of actual trading* (一切为了实际交易出发). Data that cannot represent a real trade is not used, and every such exclusion is reported together with a diagnostic version without it (D0.12).
- **Focus and speed.**
  - The main question is *which methods improve the strategy*.
  - Secondary layers (transaction costs, benchmark identities) follow standard academic conventions and should not absorb effort. Theo wants convention choices **backed by literature** (for example the 0.5x level in D2.10) and documented as such.
  - Theo prefers to keep the project moving. Recall quizzes and self-explanations are deferred to the end (D1.16). He declined an optional diagnostic of rebalancing off month-end (Stage 2 chat); do not re-propose it.
- **Evaluate first, then write.** When Theo replies to a review with his views, first evaluate his message point by point (agree, disagree, and why). Write prompts or doc changes only when he asks.
- **Open decisions before documents (new, 2026-12-20).** Before generating any prompt or doc update, list every item that still needs Theo's decision (including PROPOSED entries the update would create) and wait for his answers. Only then write the files, so that a new document never ends with "there is something else to decide".
- **Explain new labels in chat first.** Any new label or code (for example A/B/C episode classes, [P2.n] items, new decision numbers) is explained in Chinese in chat **before** it appears in a doc.
- **Decisions are discussed first, then written up.** Details that Claude or Claude Code fills in without discussion are marked **PROPOSED** in the decision log, not LOCKED.
- **Clean decision log.** Changes to LOCKED rules say openly what changed, why, and what information was looked at (as in D2.10).
- **Use the gate terms precisely.** The gate checklist is the list under each stage in outline Section 6. The self-review (workflow step 3) is a separate step.
- **Challenge with evidence.** Theo questions claims that sound too strong. State uncertainty honestly and propose a test rather than assert.
- **Detailed explanations on request.** Theo asks for step-by-step explanations with the notebook's own numbers (for example how the cost is computed, what a variance ratio is). Use worked examples from the repo.
- **Say whether a method is standard (new, Stage 3).** When proposing a method or convention, state whether it is the literature standard or Claude's own choice, and cite the standard alternative. Theo approved the two-day RV estimator (D3.1) without knowing it was non-standard, and it was later replaced (D3.17).
- **Test the data we have (Stage 3).** Theo prefers that available series be tested rather than pruned by Claude on redundancy grounds (D3.4 extension, D3.18 no tiers). Handle the multiple-testing cost explicitly instead (full-family BH, correlation matrix of features).
- **Decision log before the prompt (Stage 3b).** Theo commits the new decision-log entry before sending a prompt that refers to it. When Claude hands over a prompt together with a decision-log entry, it says so explicitly. If the entries are missing from the repo, Claude Code stops and asks, as it did in Stage 3b.
- **Reviews end with a numbered list of pending items (Stage 4).** After a run, Claude lists the review decisions in Chinese with a recommendation each. In Stage 4, Theo's instruction to update all documents was taken as accepting the five listed recommendations (recorded in D4.17 and the discussion log); if that reading is ever doubtful, ask first.

## Stage 5 design choices to settle before the prompt

The outline (Stage 5: `09_momentum.ipynb`, `10_lasso_vol_forecast.ipynb`), H6, D2.10 and D4.9 to D4.11 leave these open. Propose a default for each, with a short reason, and say whether each method is standard in the literature.

**Momentum (09), H6: "combining carry with currency momentum improves net risk-adjusted performance and reduces crash exposure".**

1. **Signal.**
   - Formation windows: the outline suggests 1 and 12 months. Menkhoff, Sarno, Schmeling and Schrimpf (2012, *JFE*, "Currency momentum strategies") use 1, 3, 6, 9 and 12 months with a 1-month holding period.
   - Measure: past excess returns (spot change plus carry, the FX standard) or spot changes only.
   - Skipping the most recent month: an equity convention, usually not used in FX.
   - Which windows are pre-registered, and whether the rest are a logged grid.
2. **Portfolio.**
   - Long top $k$ / short bottom $k$ with the D1.2 $k$ (comparable with carry), or quintile-style sorts.
   - Equal weights; monthly rebalancing.
   - Universes: G10, EM and Combined. Options only if needed for a combination.
3. **Carry plus momentum.** The outline's "risk-parity blend" needs a real-time definition. Options:
   - inverse rolling volatility of each strategy's own returns (window to choose);
   - a static 50/50 split;
   - a combined ranking score $z(c) + z(\text{mom})$.

   Choose which are pre-registered.
4. **Crash analysis.**
   - Define carry crash months: the D1.10 episodes, the worst 10% of baseline months in discovery, or both.
   - Report momentum's return and the blend's drawdown in those months, and the conditional correlation with carry.
   - Stage 4 showed that tail claims need matched volatility (D4.9).
5. **H6 claim rule.** Reuse the D4.10 structure?
   - a Sharpe claim and a tail claim (matched-vol ES95, or crash-month returns);
   - both cost models;
   - discovery test plus validation sign.
   - Baselines: the unscaled carry baseline, the vol-targeted carry baseline, or both. Momentum alone is reported, not claimed.
   - Momentum turnover is high, so D2.2 matters.

**LASSO (10).**

6. **Targets and features.**
   - Targets: next-month portfolio log RV (primary) and next-month portfolio return. Testing both keeps outline principle 5, even though Stage 3 found returns unpredictable.
   - Features: 3 HAR terms, 29 macro z24 features and the portfolio option aggregates; about 40 in total.
   - Standardize inside each training window.
7. **Real-time design.**
   - The z24 features start 2008-12-31. With a 60-month minimum (D3.8), the first LASSO forecast is around 2014-01, which leaves about 54 discovery months. Choose between this, a shorter minimum, and HAR terms only before 2014.
   - Penalty by time-series cross-validation inside the training window (fold design to choose).
   - Elastic Net mixing grid.
   - Feature selection frequency across windows.
8. **Benchmarks.**
   - HAR (S1's model) and "the best single-feature model". The latter must be chosen in real time (best in-sample fit in each training window), not by Stage 3's out-of-sample result.
   - Clark-West against HAR; results go to `test_log.csv` (regression-type tests).
9. **Plugging into strategies.**
   - Vol forecasts go into vol targeting and are compared with S1 and both baselines with the Stage 4 machinery, on identical months.
   - Return forecasts are used only if they beat the historical mean out of sample (the D4.1 condition).
10. **Logging.**
    - Variant IDs `S5-nnn`.
    - BH families per hypothesis and channel (as D4.11); strategy tests go to `strategy_tests.csv`.
    - Running variant total before Stage 5: 242.

## Housekeeping for the start of the Stage 5 prompt

1. **Move the notebook 08 comparison helpers to `src/`** (append only): `compare`, `es95_rows`, `mdd_rows`, and the per-path matched-vol factor. Add a regression check that reproduces the Stage 4 rows of `strategy_tests.csv` exactly.
2. Nothing else is pending from Stage 4.

## Points to check when reviewing Stage 5

- **Momentum dating.** The formation window ends at $t$ and the holding month is $t+1$; the excess return in the window uses carry known at each month's start. Pairing goes through `pair_weights_with_returns`.
- **LASSO without look-ahead.** Cross-validation, standardization and penalty choice happen inside each training window only. Features are dated $t$, targets $t+1$.
- **Costs per D2.10** for every variant, with turnover next to every one.
- **Comparisons on identical months,** with matched-vol tail metrics (D4.9) and both baselines where H6 or the vol-targeting comparison needs them.
- **Crash periods:** the D1.10 episodes reported for momentum, carry and the blend.
- **Logging:** every variant and grid cell in `variant_log.csv`; the whole grid reported.
- **G10 validation:** the 2016-09-21 quote break caveat (D2.9).
- **Evaluation period:** nothing after 2021-06-30 is loaded.

## Later-stage reminders (already in the decision log, repeated for convenience)

- **Stage 6:** carry the Stage 4 observation into the H7 design (monthly scaling and month-end triggers react only after a crash has started; D4.17). Before running, fix the costing of intra-month trades under D2.1 at 0.5x and D2.2 at 1x, and a rule for extreme off-month-end quoted spreads. FOMC dates must be collected externally. Daily mark-to-market of the held forward is still open. Eight EM currencies are snapped before the New York close (data dictionary), which matters for daily triggers.
- **Stage 7:**
  - rerun every data-quality screen, including the CIP gap screen with SOFR or OIS and the pre-committed thresholds (D0.12), and the D2.4 zero-spread diagnosis with the same categories and 80% rule, before any evaluation-period computation;
  - check whether the DB benchmark freeze and the 2016 composite pattern continue;
  - Theo approves the episode classes first;
  - report the excluded and the not-excluded (diagnostic) versions;
  - freeze the primary set before any evaluation-period run (D4.14, D4.17): R1 Combined at most as a weak-prior candidate, with skewness and matched-vol ES next to its Sharpe ratio; the DSR computed on a common start date.
- **End of project (D1.16):** gate quizzes and Theo's notebook explanations, stage by stage, in each stage's chat.
- **Hedging overlay (D4.6):** optional extension after Stage 6.
