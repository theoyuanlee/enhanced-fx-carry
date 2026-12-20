# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage. The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 1 chat (2026-12-19)

- **Stage 0** is complete through Revision 2.
- **Stage 1** ran on 2026-12-19 and was reviewed in this chat (`outputs/stage_1_summary.md`). It advances to Stage 2 **without a separate revision**. Its small leftovers go into the Stage 2 prompt as housekeeping (below).
- **Decision log, Stage 1:** results and D1.13 to D1.16 recorded on 2026-12-19.
  - D1.13: the P1 prompt-level specifications.
  - D1.14: Claude Code's interpretations, including the literal D1.7 exit rule, accepted as negligible.
  - D1.15: no 3M substitute for KRW.
  - D1.16: gate recall items and Theo's self-review are deferred to the end of the project.
- **Decision log, Stage 2:** the cost model D2.1 to D2.6 is fully **LOCKED**. D2.2, the D2.4 parameters, the D2.5 level and D2.6 were first proposed by Claude and confirmed by Theo unchanged on 2026-12-19. The next chat writes the Stage 2 prompt directly from them.
- **Gate:**
  - Stage 0 recall item and Stage 1 "explain vol targeting" item: deferred to the end-of-project review (D1.16).
  - Stage 1 benchmark/literature item: satisfied.
- The Stage 2 prompt is written in a **new chat**, using the standard start template (outline Section 2).

## Working preferences (Theo)

- **Language:** discussion in chat is in Chinese. Prompts, code, notebooks and docs are in English (outline principle 7).
- **Guiding principle, stated by Theo:** *everything is judged from the standpoint of actual trading* (一切为了实际交易出发). Data that cannot represent a real trade is not used, and every such exclusion is reported together with a diagnostic version without it (D0.12).
- **Focus and speed (new in Stage 1).**
  - The main question is *which methods improve the strategy*.
  - Secondary layers (transaction costs, benchmark identities) should follow standard academic conventions and not absorb effort. For example, Theo chose the conservative literature cost convention over a more realistic execution model (D2.1), and asked not to spend time on the frozen DB indices.
  - Theo prefers to keep the project moving. Recall quizzes and self-explanations are deferred to the end (D1.16).
- **Evaluate first, then write.** When Theo replies to a review with his views, first evaluate his message point by point (agree, disagree, and why). Write prompts or doc changes only when he asks.
- **Explain new labels in chat first.** Any new label or code (for example A/B/C episode classes, [P1.n] items) is explained in Chinese in chat **before** it appears in a doc.
- **Decisions are discussed first, then written up.** Details that Claude fills in without discussion are marked **PROPOSED** in the decision log, not LOCKED.
- **Clean decision log.** Changes to LOCKED rules say openly what changed, why, and what information was looked at.
- **Use the gate terms precisely.** The gate checklist is the list under each stage in outline Section 6. The self-review (workflow step 3) is a separate step.
- **Challenge with evidence.** Theo questions claims that sound too strong. For example, he asked whether zero spreads must be data artifacts. State uncertainty honestly and propose a test rather than assert.

## Housekeeping for the start of the Stage 2 prompt

1. **Daily versus monthly volatility (variance-ratio diagnostic).**
   - **The problem.** In notebook 03, the daily-based volatility of the held portfolios exceeds their monthly volatility on discovery (variance ratio about 0.69 for G10, 0.72 for EM, 0.67 for Options), and the gap remains without the GFC months. The notebook's explanation (lag-1 autocorrelation −0.02 to −0.08, and "bid-ask bounce") is incomplete:
     - lag-1 autocorrelation of that size gives a variance ratio of only about 0.85;
     - the prices are mids, so bid-ask bounce does not apply.
   - **Diagnostic, pre-evaluation, in a short added step:**
     - variance ratios $VR(q) = \operatorname{Var}(\text{q-day return}) / (q \cdot \operatorname{Var}(\text{daily}))$ for $q$ = 5, 10, 21, for single liquid pairs (at least EUR, JPY, AUD, GBP, CHF) and a few EM (for example MXN, ZAR, KRW, BRL), and for the four held portfolios;
     - autocorrelations at lags 1 to 21;
     - lead-lag cross-correlations between pairs whose markets close at different hours (for example AUD and JPY against EUR and MXN);
     - all split into subperiods (2007-02 to 2009-06, 2009-07 to 2018-06, validation).
   - **How to read it.**
     - If liquid single pairs such as EUR alone show VR(21) clearly below 1, suspect the data or snapshot timing. The New York 5 pm close is an assumption (data dictionary, "Close times").
     - If single pairs are near 1 and only the long-short portfolios are below 1, asynchronous snapshots or genuine cross-currency effects are the likely cause.
   - **Fix the text** in notebook 03 (Step 6 and the closing summary) so that it claims no more than the evidence supports.
   - Do not change any Stage 1 result.
2. **Docs maintained by Claude Code** (small consistency fixes after the Stage 1 chat):
   - `docs/methods_notes.md`, entry on daily carry accrual: "left open for Stages 2 and 6" should read "left open for Stage 6", because the Stage 2 cost model is monthly (D2.1).
   - `docs/artifact_registry.md`: update the `decision_log.md` row (Stage 1 results, D1.13 to D1.16, Stage 2 D2.1 to D2.6), and add rows for `handoff_notes.md` and `discussion_log.md` (chat side; rewritten and append-only, respectively).
3. **Nothing else is pending from Stage 1.** The DB benchmark freeze needs no action (Theo, D1.14).

## Points to check when reviewing Stage 2

- **Formulas and signs.**
  - The D2.1 formulas use the Stage 0 bid/ask after inversion (D0.8): long = $\log S^{\text{bid}}_{t+1} - \log F^{\text{ask}}_t$, short = $\log F^{\text{bid}}_t - \log S^{\text{ask}}_{t+1}$.
  - Check that net is never above gross, and that the cost equals $\sum_i |w|\,(h^F_t + h^S_{t+1})$ to rounding.
- **Exposure, not turnover.** Under D2.1 the cost depends on gross exposure. Vol-targeted portfolios pay in proportion to $s_t$. Turnover should not drive the primary cost; it matters only for the D2.2 robustness model.
- **Zero spreads (D2.4).**
  - The diagnosis must come before any net return is computed.
  - Replacement spreads must use only days up to the trade day (no centered windows).
  - Check how much the treatment changes PHP, COP, IDR, PEN and KRW costs.
- **Missing bid/ask** (ZAR 1M, 2007-09 to 2008-06; crossed quotes set to missing) handled by the same backward-looking rule.
- **D1.7 early exits** close at the exit-day spot bid or ask.
- **Gate item:** the notebook explains how costs differ between G10 and EM and why (liquidity, NDFs, capital controls), with spreads over time including 2008 and 2020-03.
- **Break-even multipliers** reported for all 8 baselines. G10's gross Sharpe ratio is only 0.15, so its break-even may be well below 1x. That is a result, not an error.
- **Evaluation period:** nothing after 2021-06-30 is loaded.

## Later-stage reminders (already in the decision log, repeated for convenience)

- **Stage 3:**
  - option signals at month-end use the same `source_date` as the FX month-end of that currency;
  - delta conventions differ across pairs, so compare RR and BF levels across currencies with care;
  - a 24-month minimum window leaves 2008 as warm-up only;
  - the Stage 2 variance-ratio result decides whether daily realized volatility is a valid monthly risk target.
- **Stage 4:**
  - report every H5 scaling strategy against **both** baselines; vol targeting is a weak hurdle in this sample;
  - keep Sharpe standard errors next to every G10 comparison;
  - for option-signal strategies, also show the Options baseline with $k$ = 5 and 7 (the $k$ grid zig-zags).
- **Stage 6:** FOMC dates must be collected externally. Daily mark-to-market of the held forward is still open.
- **Stage 7:**
  - rerun every data-quality screen, including the CIP gap screen with SOFR or OIS and the pre-committed thresholds (D0.12), before any evaluation-period computation;
  - Theo approves the episode classes first;
  - report the excluded and the not-excluded (diagnostic) versions.
- **End of project (D1.16):** gate quizzes and Theo's notebook explanations, stage by stage, in each stage's chat.
