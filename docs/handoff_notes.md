# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage. The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 5 chat (2026-12-22)

- **Stages 0 to 4** are complete (Stage 3 with the 3b revision).
- **Stage 5 is complete, with the 5b revision.**
  - **Design:** D5.1 to D5.11. Claude listed the handoff choices; Theo asked for a filtered set with a clear logic chain ("only what is necessary"); Claude proposed it and Theo accepted it, with three explicit deviations (no risk-parity blend, scikit-learn as solver, conditional strategy step).
  - **Run:** prompt [P5.1] to [P5.26]; commits `3cb1028` to `31e50df`; `outputs/stage_5_summary.md`.
  - **Review:** D5.12 to D5.15, all LOCKED (2026-12-22).
  - **Stage 5b:** prompt [P5.27] to [P5.34]; commits `86695ba` to `612178d`; `outputs/stage_5b_summary.md`; D5.16.
- **What Stage 5 found (short version; details in D5.12, D5.13, D5.16):**
  - **Question A (H6): not supported.** All 12 claims fail under both cost models. MOM1 hedges carry's crash months, but it is a one-month timing rule on carry: after a bad carry month it is short carry (correlation −0.62 to −0.68 in discovery, −0.67 to −0.81 in validation). It earns in persistent crashes, loses in sudden crashes and rebounds, and turns over 30 times a year.
  - **Question B: the null is robust.** LASSO and Elastic Net do not beat HAR or the carry-spread control out of sample (smallest BH $q$ 0.29); cross-validation keeps no feature in most windows; Stage 3's in-sample leads do not survive cross-validation. No forecast passes D5.10.
  - **Power.** Blend Sharpe-difference standard errors are 0.22 to 0.27; only differences of about 0.45 are detectable.
  - **REV12** (minus MOM12) is logged as an ex-post candidate for the Stage 7 secondary set (D5.15): net discovery Sharpe 0.01 to 0.14, specification frozen.
- **Gate (outline Section 6, Stage 5):** "momentum results net of costs, including crash-period analysis" and "LASSO out-of-sample comparison vs HAR, with selection frequency table": satisfied (notebooks 09 and 10).
- **Counts:** 257 variants; 2,988 strategy-test rows; 92 verdict rows; 2,240 regression tests.
- **The logic chain so far (for the write-up and interviews; Theo asked for it to be kept explicit):**
  1. The carry premium is weak in this sample (gross Sharpe s.e. about 0.30; net discovery Sharpe 0.18 at best under the primary cost level D2.1 at 0.5x).
  2. Returns are not predictable from the signals (H1, H2), also when the features are combined (LASSO).
  3. Volatility is predictable (HAR; ATM and VRP across currencies), but crashes are not (H3 tails, D4.15).
  4. Every rule that helps in crashes is a reaction to the previous month: vol targeting (Stage 1), Stage 4 scaling and triggers, and one-month momentum (Stage 5). They help when a crash persists (the GFC) and fail when a crash starts from calm (2013, 2015-01, 2020-03) or when carry rebounds. Net of costs, none beats the plain baselines.
  5. Stage 6 asks whether a **faster, intra-month** reaction escapes this lag (H7).
- **Stage 6 has no pre-agreed design decisions yet.** The next chat first lists the open choices below in Chinese, filtered to what is necessary, each with a default, a reason and a note on whether it is standard. Theo confirms them, they are recorded, and only then is the Stage 6 prompt written.

## Working preferences (Theo)

- **Language:** discussion in chat is in Chinese. Prompts, code, notebooks and docs are in English (outline principle 7).
- **Guiding principle, stated by Theo:** *everything is judged from the standpoint of actual trading* (一切为了实际交易出发). Data that cannot represent a real trade is not used, and every such exclusion is reported together with a diagnostic version without it (D0.12).
- **Focus and speed.**
  - The main question is *which methods improve the strategy*.
  - Secondary layers (transaction costs, benchmark identities) follow standard academic conventions and should not absorb effort. Theo wants convention choices **backed by literature** (for example the 0.5x level in D2.10) and documented as such.
  - Theo prefers to keep the project moving. Recall quizzes and self-explanations are deferred to the end (D1.16). He declined an optional diagnostic of rebalancing off month-end (Stage 2 chat); do not re-propose it.
- **Only what is necessary, with a clear logic chain (new, Stage 5).** When listing design choices, Claude filters them: each item must answer the stage's question. Theo uses the project in interviews, so every stage should state the question it answers, how each outcome would be read, and how it connects to the stages before and after.
- **Fix known small problems now (new, Stage 5).** When a review finds a small defect (for example a rerun fragility or a wrong sentence in a summary), fix it in a small revision run of the same stage rather than deferring it to the next stage's housekeeping.
- **Ex-post ideas (new, Stage 5).** Theo may propose ideas after seeing results (REV12). Evaluate them openly: they can enter the Stage 7 secondary set under the D5.15 rule (mechanism written first, specification frozen, every universe), tagged `ex-post`, never as confirmed evidence. Explain why a pattern found in a sample cannot be confirmed on that sample.
- **Evaluate first, then write.** When Theo replies to a review with his views, first evaluate his message point by point (agree, disagree, and why). Write prompts or doc changes only when he asks.
- **Open decisions before documents (2026-12-20).** Before generating any prompt or doc update, list every item that still needs Theo's decision (including PROPOSED entries the update would create) and wait for his answers. Only then write the files, so that a new document never ends with "there is something else to decide". Prompt-level details that Claude fills in (labelled [Pn.m]) are flagged in chat when they differ from what was discussed (as for the test-log numbering in Stage 5).
- **Explain new labels in chat first.** Any new label or code (for example A/B/C episode classes, [P2.n] items, new decision numbers, family names) is explained in Chinese in chat **before** it appears in a doc.
- **Decisions are discussed first, then written up.** Details that Claude or Claude Code fills in without discussion are marked **PROPOSED** in the decision log, not LOCKED.
- **Clean decision log.** Changes to LOCKED rules say openly what changed, why, and what information was looked at (as in D2.10).
- **Use the gate terms precisely.** The gate checklist is the list under each stage in outline Section 6. The self-review (workflow step 3) is a separate step.
- **Challenge with evidence.** Theo questions claims that sound too strong. State uncertainty honestly and propose a test rather than assert.
- **Detailed explanations on request.** Theo asks for step-by-step explanations with the notebook's own numbers. Use worked examples from the repo.
- **Say whether a method is standard (Stage 3).** When proposing a method or convention, state whether it is the literature standard or Claude's own choice, and cite the standard alternative.
- **Test the data we have (Stage 3).** Theo prefers that available series be tested rather than pruned by Claude on redundancy grounds. Handle the multiple-testing cost explicitly instead. (This applies to features within a pre-registered test; Stage 5's "only what is necessary" applies to the number of strategy designs.)
- **Decision log before the prompt.** Theo commits the new decision-log entry before sending a prompt that refers to it. When Claude hands over a prompt together with a decision-log entry, it says so explicitly. In Stage 5b the entry was committed after the run (Claude Code used the working-tree text, D5.16 workflow note); remind Theo at hand-over.
- **Reviews end with a numbered list of pending items (Stage 4).** After a run, Claude lists the review decisions in Chinese with a recommendation each, and waits.

## Stage 6 design choices to settle before the prompt

Outline Stage 6 (`11_daily_risk_management.ipynb`), H7, D4.17 and D5.12 leave these open. Filter to what answers the stage's question; propose a default for each, with a short reason, and say whether each method is standard.

**The question (Question C).** Every crash-helping rule so far reacts one month late (D5.12). Does a daily de-risking rule, deciding at the close of day $d$ and trading at $d+1$, reduce drawdown and expected shortfall net of costs relative to monthly-only rebalancing? Record in advance how each outcome is read. A known limit: a one-day crash from calm (2015-01-15, SNB) cannot be caught by any rule that trades at $d+1$; the test is about crashes that unfold over days or weeks.

1. **Triggers (pre-listed in the outline).** Short-to-long EWMA volatility ratio of the held portfolio; VIX jump; drawdown since month start; FOMC-day reaction (needs FOMC dates from the Federal Reserve website, not in the data). Choose a small pre-registered set; decide whether the FOMC trigger is worth the external data, and whether a logged grid is needed (Stage 4's grid found no stable region).
2. **Action and re-entry.** Reduced scale (0.5 or 0) and the re-entry rule (next month-end, or when the trigger reverses). One pre-registered rule, the alternative logged.
3. **Simpler comparator.** Weekly re-estimation of vol targeting. Daily de-risking can use spot plus carry accrual for all currencies; 1W forwards exist only for G10.
4. **Daily returns.** D1.5 spot plus carry accrual (default) or daily mark-to-market of the held forward (still open since Stage 0); the D3.2 bad-print rule applies.
5. **Costs of intra-month trades** (open since Stage 2). How a de-risking trade and its reversal are costed under D2.1 at 0.5x and D2.2 at 1x, on which day's spreads, and a rule for extreme off-month-end quoted spreads (for example PHP forward 11,649 bp on 2010-02-11).
6. **Asynchronous snapshots.** Eight EM currencies are recorded before the New York close (data dictionary). A daily portfolio signal mixes snapshot times; decide whether triggers use G10-only or all-currency inputs, or a two-day measure.
7. **Universes and baselines.** Which universes (all four, or a subset); comparison with the monthly unscaled and vol-targeted baselines on identical months, matched-volatility tails (D4.9).
8. **H7 claim rule and families.** Drawdown and ES95 net of costs (the outline's metrics), plus number of triggers, false triggers and turnover; both cost models; validation sign; BH families (`H7-...`); variant IDs `S6-nnn`.
9. **Episodes.** D1.10 episodes, split into persistent and sudden crashes (the D5.12 reading), descriptive.

## Housekeeping for the start of the Stage 6 prompt

1. **`STAGE_ORDER` in notebook 08** gains `"S6-"` and `"S7-"`, so that rerunning 08 alone does not stop once Stage 6 writes `S6-` rows (D5.16). Rerun 08 and confirm byte-identical outputs.
2. Stage 6 notebooks write to the shared tables with `stats.replace_own_rows` (prefix `S6-`) or an explicit-ID helper, so that every notebook stays rerunnable alone.

## Points to check when reviewing Stage 6

- **No same-day execution.** A signal at the close of day $d$ trades at $d+1$; the position earns from $d+1$ onward; check with a perturbation test.
- **Daily dating** of returns, scales and trades; monthly rows still follow D1.12.
- **Costs of every intra-month trade** under both cost models, with turnover next to every variant.
- **Comparisons on identical months**, matched-volatility tails, both baselines.
- **Asynchronous EM snapshots** handled as decided.
- **Logging:** every variant and grid cell in `variant_log.csv`; the whole grid reported.
- **Evaluation period:** nothing after 2021-06-30 is loaded.

## Later-stage reminders (already in the decision log, repeated for convenience)

- **Stage 7:**
  - rerun every data-quality screen, including the CIP gap screen with SOFR or OIS and the pre-committed thresholds (D0.12), and the D2.4 zero-spread diagnosis with the same categories and 80% rule, before any evaluation-period computation;
  - check whether the DB benchmark freeze and the 2016 composite pattern continue;
  - Theo approves the episode classes first;
  - report the excluded and the not-excluded (diagnostic) versions;
  - freeze the primary set before any evaluation-period run (D4.14, D4.17): R1 Combined at most as a weak-prior candidate, with skewness and matched-vol ES next to its Sharpe ratio; Stage 5 adds no primary candidate;
  - secondary set includes REV12 (S5-013 to S5-015, D5.15), specification frozen;
  - DSR for the whole candidate list on a common start date (D4.17, D5.11).
- **End of project (D1.16):** gate quizzes and Theo's notebook explanations, stage by stage, in each stage's chat.
- **Hedging overlay (D4.6):** optional extension after Stage 6.
