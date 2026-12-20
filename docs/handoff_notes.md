# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage. The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 2 chat (2026-12-20)

- **Stages 0 and 1** are complete.
- **Stage 2** ran on 2026-12-19 (`outputs/stage_2_summary.md`). The first run stopped at D2.4 on ILS forward points; Theo decided to treat them as missing (D2.7), and Claude Code completed the stage. It was reviewed in this chat and advances to Stage 3 **without a separate revision**. Its leftovers go into the Stage 3 prompt as housekeeping (below).
- **Decision log, Stage 2:** results, D2.7 to D2.12 and the D1.14 correction recorded on 2026-12-19 and 2026-12-20. All Stage 2 decisions are LOCKED.
  - D2.7: ILS zero points spreads treated as missing.
  - D2.8: log points component floored at zero.
  - D2.9: the 2016-09-21 spot quote break is recorded, not corrected.
  - **D2.10: from Stage 4 on, D2.1 at 0.5x quoted spreads is the primary cost level, D2.2 at 1x is reported alongside every strategy, and D2.1 at 1x stays as the upper bound. An improvement is claimed only if D2.1 at 0.5x and D2.2 at 1x agree.** Changed after seeing the Stage 2 results; recorded openly with the literature support.
  - D2.11: the P2.1 to P2.12 prompt-level specifications.
  - D2.12: Claude Code's interpretations (holiday calendars, D2.2 early exits and monthly timing, arithmetic versus geometric mid, report-only additions), confirmed by Theo on 2026-12-20.
- `docs/outline.md` (principle 4, Stage 2 outcome, Stage 4 comparison, Stage 6 pre-run note) and `CLAUDE.md` (Testing and reporting) were updated for D2.10.
- **Gate:**
  - Stage 2 "net performance of both baselines reported": satisfied.
  - Stage 2 "Theo can explain how costs differ between G10 and EM": deferred to the end-of-project review (D1.16), as are the Stage 0 and Stage 1 recall items.
- **Stage 3 has no pre-agreed design decisions yet** (unlike Stages 1 and 2). The next chat first lists the open choices (below) in Chinese for Theo to confirm, records them, then writes the Stage 3 prompt.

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

## Stage 3 design choices to settle before the prompt

The outline (Stage 3) and the decision-log reminders leave these open. Propose a default for each, with a short reason, and let Theo confirm:
1. **Risk targets (notebook 05).** Monthly realized volatility from D1.5 daily returns, log realized vol, downside semi-volatility; at currency and portfolio level. For portfolios that mix time zones, how to handle the eight early-snapshot EM currencies (lag-1 cross-covariances added to the daily covariance, or two-day returns). The Stage 2 variance-ratio result supports daily realized volatility as a target; single-currency targets need no adjustment.
2. **Bad prints** in daily spot (PEN 2011-01-14, 2011-01-24, 2012-02-01; PHP 2010-10-04): a pre-specified, data-quality rule for daily inputs (for example a one-day move above a threshold that reverses almost fully the next day is set to missing). It uses the next day, so it is a data-validity rule, like D0.12. Stage 1 and 2 results stay unchanged.
3. **HAR baseline** for risk (H3): monthly and quarterly lagged realized vol, plus weekly if used; in logs or levels.
4. **Macro feature list** (fixed in the prompt before running): VIX, MOVE, JPM FX vol indices, DXY, equity and EM equity returns and drawdowns, commodities, 2s10s, BFCI, EMBI spread, dollar carry factor from the average forward discount. Rolling 60-month z-score lagged, minimum window (24 months leaves 2008 as warm-up only, D0.3).
5. **Option signals:** ATM vol, 25D RR (aligned), 25D BF, VRP (implied minus trailing realized vol: which window); 1M primary, 3M robustness; same `source_date` as the FX month-end; delta conventions differ across pairs.
6. **Cross-section (07):** winsorization rule, z-score versus rank, minimum cross-section size, G10 and EM separately and pooled, within-class standardization.
7. **Standard errors and tests:** Newey-West lag rule; Fama-MacBeth with Newey-West on the coefficient series; pooled panel with two-way clustering and wild cluster bootstrap as robustness; BH (primary) and Holm families.
8. **Out-of-sample design:** first estimation window and expanding re-estimation within discovery plus validation; out-of-sample R² against the historical mean (returns) and HAR (risk); MSE of log RV, QLIKE; Clark-West.
9. **Variant logging** of regression specifications (how tests are counted for BH and the deflated Sharpe ratio later).

## Housekeeping for the start of the Stage 3 prompt

1. **D2.10 in notebook 04** (text only; numbers already exist in `net_performance.csv` under `d21_0.5x` and `d22_1x`):
   - header, Step 7, Step 8, Step 10 and the closing summary name D2.1 at 0.5x as primary, D2.2 at 1x alongside and D2.1 at 1x as the upper bound;
   - wording such as "every baseline is unprofitable net" is qualified as "under D2.1 at 1x (upper bound)";
   - a small table with gross, D2.1 0.5x, D2.2 1x and D2.1 1x for the 8 baselines.
   - If the notebook is rerun, the regression check must show no change in any Stage 2 table.
2. **Methods notes** (Claude Code): a new entry "Quoted versus effective spreads and the 0.5x convention" (Lyons 2001; Menkhoff, Sarno, Schmeling and Schrimpf 2012 JFE use the full quoted spread and call it too large; their later order-flow work and Goyal and Saretto 2009 use 50%; Gilmore and Hayashi 2011 find lower still), and a note in "Cost multipliers" and "Full round trip" that D2.10 makes 0.5x primary and why D2.2 is reported alongside (D2.1 is turnover-blind).
3. **D1.14 correction:** correct any Stage 1 notebook or doc text that says only one D1.7 early exit hits a held position (6 of 9 do). Markdown only; stage summaries are historical and stay as they are.
4. **Artifact registry:** update the `decision_log.md` row (Stage 2 results, D2.7 to D2.12, D1.14 correction) and note the D2.10 changes to `outline.md` and `CLAUDE.md` if they are listed.
5. Nothing else is pending from Stage 2.

## Points to check when reviewing Stage 3

- **Timing.** Every regressor at $t$ uses data up to the close of $t$; option signals use the FX `source_date`; macro z-scores lagged; low-frequency macro with D0.9 lags. Pairing of signals dated $t$ with targets dated $t+1$ through one explicit step (D1.12).
- **Risk targets.** The asynchronous adjustment for portfolios is applied as agreed; bad prints handled by the pre-specified rule; daily RV and monthly targets dated by realization month.
- **Controls.** Return regressions control for carry; risk regressions for lagged realized vol (HAR). Return and risk get the same features and standards (principle 5).
- **Standard errors.** Method and lag rule stated for every regression.
- **Out-of-sample.** Expanding windows only; no full-sample statistic in any forecast; Clark-West for nested models.
- **Multiple testing.** BH and Holm families defined in advance; all tests logged.
- **One summary table** with H1, H2 and H3 side by side (gate item).
- **Evaluation period:** nothing after 2021-06-30 loaded.

## Later-stage reminders (already in the decision log, repeated for convenience)

- **Stage 4:**
  - net results under **D2.10** for every variant and both baselines: D2.1 at 0.5x (primary), D2.2 at 1x, D2.1 at 1x (upper bound); claim an improvement only if D2.1 0.5x and D2.2 1x agree. A shared helper that returns all three for any weight table avoids repeated code;
  - D2.1 ignores turnover, so report turnover next to every variant;
  - report every H5 scaling strategy against **both** baselines; vol targeting is a weak hurdle in this sample;
  - keep Sharpe standard errors next to every G10 comparison; G10 validation net levels are inflated by the 2016 quote break (D2.9);
  - for option-signal strategies, also show the Options baseline with $k$ = 5 and 7.
- **Stage 6:** before running, fix the costing of intra-month trades under D2.1 at 0.5x and D2.2 at 1x, and a rule for extreme off-month-end quoted spreads. FOMC dates must be collected externally. Daily mark-to-market of the held forward is still open. Eight EM currencies are snapped before the New York close (data dictionary), which matters for daily triggers.
- **Stage 7:**
  - rerun every data-quality screen, including the CIP gap screen with SOFR or OIS and the pre-committed thresholds (D0.12), and the D2.4 zero-spread diagnosis with the same categories and 80% rule, before any evaluation-period computation;
  - check whether the DB benchmark freeze and the 2016 composite pattern continue;
  - Theo approves the episode classes first;
  - report the excluded and the not-excluded (diagnostic) versions.
- **End of project (D1.16):** gate quizzes and Theo's notebook explanations, stage by stage, in each stage's chat.
