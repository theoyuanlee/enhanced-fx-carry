# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage. The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 3 chat (2026-12-20)

- **Stages 0, 1 and 2** are complete.
- **Stage 3** ran on 2026-12-20 under D3.1 to D3.12 (`outputs/stage_3_summary.md`). It was reviewed in this chat, and Theo asked for a revision.
- **Stage 3b**, the revision, applied D3.17 to D3.22 (`outputs/stage_3b_summary.md`):
  - plain RV became the primary portfolio risk target;
  - feature tiers were removed;
  - absolute-return and tail targets were added;
  - contemporaneous exposures and the carry-slope diagnostic were added.

  Every Stage 3 number reproduced, and no Stage 1 or Stage 2 output changed.
- **Decision log, Stage 3:** D3.1 to D3.26, all LOCKED.
  - D3.13 to D3.16: Stage 3 interpretations.
  - D3.17 to D3.22: the Stage 3b decisions.
  - D3.23: Stage 3b results, with Claude's additions on the dollar factor in the tail target and on the statistical weakness of the carry premium.
  - D3.24 and D3.25: Claude Code's interpretations.
  - D3.26: dollar-neutral tail robustness, deferred to the Stage 4 housekeeping.
- **What Stage 3 found (short version; details in D3.23):**
  - **Returns are not predictable** (H1, H2). The single H2-OOS survivor is not used.
  - **Currency-level risk is predictable.** ATM and VRP predict next-month RV and the absolute return beyond HAR, including within currency. This is a cross-sectional result.
  - **Portfolio-level risk.** No feature adds to HAR after BH. HAR itself beats the historical mean and the D1.6 forecast out-of-sample in all four portfolios.
  - **Tails.** Nothing predicts tail months. The currency-level null is confounded by the dollar factor (D3.26).
  - **Exposures.** Carry has large, stable same-month exposures to risk shocks (D3.20).
  - **Weak premium.** The carry premium is not statistically established in discovery (gross Sharpe about 0.15 to 0.47, each with standard error about 0.30).
- **Gate:**
  - Stage 3 "one summary table with H1, H2 and H3 side by side": satisfied (`stage3_hypothesis_summary.csv`).
  - Stage 3 "Theo can explain …": deferred to the end-of-project review (D1.16).
- **Stage 4 has no pre-agreed design decisions yet.** The next chat first lists the open choices below in Chinese, with a proposed default and a reason for each. Theo confirms them, they are recorded, and only then is the Stage 4 prompt written.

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

## Stage 4 design choices to settle before the prompt

The outline (Stage 4), D2.10 and D3.23 to D3.26 leave these open. Propose a default for each, with a short reason, and say whether each method is standard in the literature.

1. **Confirmation candidates by channel** (outline Stage 4; pre-listed in the prompt; anything else follows Section 5.5).
   - **H4, ranking:**
     - **Risk-adjusted carry** (carry divided by forecast vol). Which forecast: ATM where available, HAR or D1.6 otherwise?
     - **Skew-penalized ranking** on RR25. Stage 3 found no return information in RR: keep it as a pre-registered test of the null, or drop it?
     - **Composite with the Stage 3 return forecast.** Stage 3 found no return predictability. The outline makes return-based scaling conditional on predictability; apply the same rule here and drop it?
   - **H5, scaling and weighting:**
     - (a) the HAR forecast replacing D1.6 in vol targeting (supported by D3.23);
     - (b) an ATM-based portfolio-vol forecast: ATM vols with historical correlations, and HAR or D1.6 vols for currencies without options. Ex-ante mechanism, weak Stage 3 support;
     - (c) currency-level inverse forecast-vol weights within each leg, using ATM or HAR. This is the cross-sectional risk allocation supported by H3-CS and H3CS-ABS;
     - (d) macro-trigger overlays. Stage 3 support is weak: a few ex-ante triggers, or a logged grid?
   - **Hedging overlay** (not in the outline; D3.23 and D3.26 open issues). Include in Stage 4, move it to Stage 6, or drop it?
2. **Real-time estimation of fitted forecasts.** HAR coefficients estimated on an expanding window need a training period. With 60 months, strategies start in 2014 and the comparison sample with the baselines shrinks. Options:
   - a shorter minimum window;
   - a fixed, unfitted HAR-style combination;
   - comparison on the common sample only.
3. **Coverage of ATM-based variants.** They are native to the Options universe. For Combined, use a hybrid (ATM where available, HAR otherwise), or restrict ATM-based variants to Options?
4. **Evaluation and claim rule.**
   - The outline's Sharpe difference tests are underpowered (D3.23). Proposal: add risk metrics (volatility, maximum drawdown, ES95, worst months) with block-bootstrap confidence intervals.
   - Define what counts as an H5 improvement (for example, lower risk without a lower Sharpe), combined with the D2.10 rule (D2.1 at 0.5x and D2.2 at 1x must agree) and with comparisons against both baselines.
5. **Variant logging and multiple testing.** Stage 4 variants go to `variant_log.csv` (`S4-nnn`, `origin` and `mechanism` tags). Choose the BH families (by channel or all variants) and how the count feeds the deflated Sharpe ratio later.
6. **Scaling mechanics.** Target vol, leverage cap (D1.6 uses a cap of 2), monthly rebalancing, and how weights within a leg are normalized for (c).
7. **D3.26 definition.** Confirm the proposed dollar-neutral tail (class-mean-adjusted return, own lower 10% over discovery, D3.24 membership).

## Housekeeping for the start of the Stage 4 prompt

1. **Dollar-neutral tail robustness (D3.26).** It goes into notebook 07 as a robustness check of `H3CS-TAIL` (family `none`), with a regression check that every other Stage 3 and 3b row is unchanged.
2. **A shared cost helper** that returns gross, D2.1 0.5x, D2.2 1x and D2.1 1x net returns for any weight table (D2.10), if it does not exist yet.
3. Nothing else is pending from Stage 3.

## Points to check when reviewing Stage 4

- **No look-ahead in forecasts.** Every forecast used at $t$ is estimated only on data realized by $t$, including HAR coefficients and the rolling z-scores. The pairing of weights at $t$ with returns realized in month $t+1$ goes through `pair_weights_with_returns`.
- **Costs per D2.10** for every variant and both baselines. Turnover is reported next to every variant.
- **Both baselines** (unscaled and vol-targeted), with discovery and validation reported separately. Vol targeting is a weak hurdle in this sample, so every H5 strategy is reported against both baselines.
- **G10 validation:** net levels are inflated by the 2016-09-21 quote break (D2.9). Keep Sharpe standard errors next to every G10 comparison.
- **Uncertainty.** Sharpe standard errors are reported, and the risk-metric intervals follow the agreed claim rule. No claim is made on point estimates alone.
- **Logging.** Every variant is logged, with origin and mechanism, and the whole grid is reported if a grid is used.
- **Option-signal strategies** also show the Options baseline with $k$ = 5 and 7.
- **Evaluation period:** nothing after 2021-06-30 is loaded.

## Later-stage reminders (already in the decision log, repeated for convenience)

- **Stage 6:** before running, fix the costing of intra-month trades under D2.1 at 0.5x and D2.2 at 1x, and a rule for extreme off-month-end quoted spreads. FOMC dates must be collected externally. Daily mark-to-market of the held forward is still open. Eight EM currencies are snapped before the New York close (data dictionary), which matters for daily triggers.
- **Stage 7:**
  - rerun every data-quality screen, including the CIP gap screen with SOFR or OIS and the pre-committed thresholds (D0.12), and the D2.4 zero-spread diagnosis with the same categories and 80% rule, before any evaluation-period computation;
  - check whether the DB benchmark freeze and the 2016 composite pattern continue;
  - Theo approves the episode classes first;
  - report the excluded and the not-excluded (diagnostic) versions.
- **End of project (D1.16):** gate quizzes and Theo's notebook explanations, stage by stage, in each stage's chat.
