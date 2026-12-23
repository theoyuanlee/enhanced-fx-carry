# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage. The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 6 chat (2026-12-22)

- **Stages 0 to 6 are complete** (Stage 3 with 3b, Stage 5 with 5b, Stage 6 with 6b).
- **Stage 6 (intra-month risk management, H7):**
  - **Design:** D6.1 to D6.14. Claude listed the handoff choices; Theo set two principles (mainstream, logically supported choices; only necessary research, with the resume and interviews as the main purpose); Claude rebuilt the stage as "speed up the rules that failed at monthly frequency, plus a standard stop-loss"; Theo accepted, with the stop-loss cut set to 0.5.
  - **Run:** prompt [P6.1] to [P6.19]; commits `c8577de` to `31e73e8`; `outputs/stage_6_summary.md`; review D6.15 to D6.18.
  - **Stage 6b:** prompt [P6.20] to [P6.29]; commits `6b9f0db` to `eb8f521`; `outputs/stage_6b_summary.md`; D6.19 (design), D6.20 (results), D6.21 (review decisions, end of Stage 6).
- **What Stage 6 found (short version; details in D6.15, D6.16, D6.20):**
  - **H7: not supported** (0 of 12 pre-registered verdicts, both cost models). Reacting inside the month does not reduce ES95 at matched volatility against both monthly baselines.
  - **Why: timing, not costs.** The stop-loss acts after 64% to 89% of a crash month's loss; the fastest crashes (2015-01, 2015-08) are one- or two-day jumps; daily macro triggers (VIX and, in 6b, the other four) cut before rebounds and are worse than their month-end versions (Sharpe lower in every discovery cell). One day of execution lag costs little (−0.04 to +0.05 Sharpe).
  - **Two weak hints:** weekly EWMA vol targeting (the only 2×2 corner that improves the tail in all six universe × period cells, by 0.2 to 1.2 pp, not significant against the vol-targeted baseline); the stop-loss in EM (ES95 significant against the unscaled baseline only, $q$ 0.005 / 0.020; skewness −0.15 → +0.08).
  - **Copper** was discussed: tested in Stage 3 and Stage 5; no return information; an EM-risk lead that does not survive BH or LASSO; not added (D6.18).
  - **Hedging overlay (D4.6): not pursued** (D6.21).
- **Gate (outline Section 6, Stage 6):** "trigger timing verified (no same-day execution)": satisfied (notebook 11, checks 4 and 17). The explanation item is deferred (D1.16).
- **Counts:** 299 variants; 4,905 strategy-test rows; 116 verdict rows; 2,240 regression tests.
- **The logic chain (for the write-up and interviews):**
  1. The carry premium is weak in this sample (gross Sharpe s.e. about 0.30; net discovery Sharpe at most 0.18 under D2.1 at 0.5x).
  2. Returns are not predictable from the signals (H1, H2), also when the features are combined (LASSO, Stage 5).
  3. Volatility is predictable (HAR; ATM and VRP across currencies), but crashes are not (H3 tails; D4.15).
  4. Turning volatility forecasts into rankings, weights, scaling or triggers does not beat the baselines net of costs (H4, H5); volatility tilts even worsen the tail (D4.15).
  5. Momentum does not diversify the crashes; one-month momentum is itself a one-month lagged reaction (H6, D5.12).
  6. Reacting inside the month does not escape the lag: the signals are late or mistimed even at daily frequency (H7, Stage 6).
  7. **Overall:** carry crashes can be neither predicted nor escaped by faster reaction with these data and methods; what is predictable is volatility, and volatility is not carry's crash risk.
- **Stage 7 has no pre-agreed design decisions yet.** The next chat first lists the open choices below in Chinese, filtered under Theo's two principles, each with a default, a reason and a note on whether it is standard. Theo confirms them, they are recorded (the freeze is committed before any evaluation-period computation), and only then is the Stage 7 prompt written.

## Candidate inventory for the Stage 7 freeze (from the decision log; nothing is frozen yet)

- **Baselines:** the unscaled and vol-targeted carry baselines (outline 5.5: the primary set is about 5 candidates plus both baselines). Which universes carry baselines into Stage 7 is a design choice.
- **Possible primary candidates (weak):**
  - **R1 Combined** (S4-003, carry-to-realized-risk ranking): positive against the unscaled baseline in both periods and both cost models, not significant; at most a weak-prior candidate, reported with skewness and matched-vol ES next to its Sharpe ratio (D4.17).
  - **SL-1.0** (S6-010 to S6-012, stop-loss), all three universes as one block, EM stated in advance as the case with discovery support (D6.18, D5.15 (iii)). Primary or secondary is decided at the freeze.
  - **S3** (ATM portfolio vol targeting) only if Stage 7 is meant to test the risk channel directly (D4.17).
- **Secondary set candidates:** REV12 (S5-013 to S5-015, committed, specification frozen, D5.15); VTW-EW (S6-004 to S6-006, D6.18); W1 Combined (cost-dependent, D4.17).
- **Not candidates:** Stage 4 triggers and R3 (D4.17); the Stage 5 blends (D5.15); VIX-D, the `-SC` diagnostics, the SL grid cells (D6.18); S6-031 to S6-042 (D6.21).
- **DSR at the freeze:** for the whole candidate list on a common start date, or against the reference baseline over the same months (D4.17, D5.11); number of trials = the running total of `variant_log.csv` (299).

## Stage 7 design choices to settle before the prompt

Outline Stage 7 (`12_final_evaluation.ipynb`, `13_summary.ipynb`) and the decisions above leave these open. Filter to what is necessary; propose a default for each with a reason; say whether each is standard.

1. **The primary set** (target about 5 plus both baselines): which candidates, the criterion for including weak candidates, what is stated in advance for each (expected sign, the readings of each outcome). With 60 evaluation months a Sharpe standard error is about 0.45, so the evaluation can detect failure and overfitting, not prove an improvement (planning phase). Record this expectation in advance.
2. **The secondary set:** the rule for "passed validation" (outline 5.5: "every other variant that passed validation"), its multiple-testing correction, and the list (REV12 is committed).
3. **Tests and claims in the evaluation period:** Sharpe-difference tests and bootstrap confidence intervals (outline); whether the tail claim of D4.10 / D6.12 is also tested; BH (primary) and Holm within the primary set and within the secondary set; cost models as D2.10.
4. **Evaluation-period data checks before any return is computed** (D0.12 pre-commitment and later reminders):
   - rerun the stale-run, jump, scale-consistency and crossed-quote screens;
   - the CIP gap screen with SOFR or OIS and the pre-committed thresholds (1.5 pp / 3 months; re-entry 1.0 pp / 3 months); Theo approves the class of every episode before any evaluation-period return; PHIREF stops in 2023-06;
   - the D2.4 zero-spread diagnosis with the same categories and the 80% rule;
   - whether the DB benchmark freeze and the 2016-09-21 composite spot-quote pattern (D2.9) continue;
   - report every class-A exclusion with a diagnostic version without it.
5. **How evaluation data enter the code:** `load_processed(..., include_evaluation=True)` only in notebook 12; whether candidates are rebuilt in notebook 12 from `src/` functions with their frozen specifications (preferred) or by rerunning earlier notebooks; real-time estimators (HAR S1, EWMA, D1.6) keep expanding or rolling windows across the split; $\sigma^*$ stays the D1.6 discovery value.
6. **Stress episodes in the evaluation period:** 2022 and 2024-08 named in the outline (Stage 1); fix their exact windows before looking.
7. **Reporting and write-up:** what `13_summary.ipynb` contains (one table per hypothesis H1 to H7, the logic chain, key figures), the README findings section, and how the secondary set is labelled (exploratory).

## Housekeeping for the start of the Stage 7 prompt

- The shared tables are written with `stats.replace_own_rows`; `STAGE_ORDER` already contains `"S7-"` in notebooks 08 and 11, and notebook 09's helper places later stages after its rows (D6.14). Stage 7 rows use the prefix `S7-`.
- Check that notebooks 08, 09, 10 and 11 still rerun alone with byte-identical outputs before Stage 7 writes anything.

## Points to check when reviewing Stage 7

- The freeze (primary and secondary sets, tests, readings) is committed **before** the first evaluation-period computation; compare the commit order.
- No parameter, threshold, universe or specification changes after evaluation data are seen.
- The data checks of item 4 are run and approved first; both the excluded and the diagnostic versions are reported.
- Every candidate in both sets is reported, including failures; the secondary set is labelled exploratory.
- Results are dated by realization (D1.12); the July 2021 return is the first evaluation return.
- The G10 quote-break caveat (D2.9) is kept next to every G10 cost comparison.

## After Stage 7

- **In chat with Claude:** final project summary, resume update based on this project's results, and a memorization sheet of key numbers, methods and likely interview questions (outline Stage 7).
- **End-of-project review (D1.16):** Theo returns to each stage's chat for the deferred gate quizzes and his own explanation of that stage's notebooks (including the Stage 0 recall items).

## Working preferences (Theo)

- **Language:** discussion in chat is in Chinese. Prompts, code, notebooks and docs are in English (outline principle 7).
- **Guiding principle, stated by Theo:** *everything is judged from the standpoint of actual trading* (一切为了实际交易出发). Data that cannot represent a real trade is not used, and every such exclusion is reported together with a diagnostic version without it (D0.12).
- **Focus and speed.**
  - The main question is *which methods improve the strategy*.
  - Secondary layers (transaction costs, benchmark identities) follow standard academic conventions and should not absorb effort. Theo wants convention choices **backed by literature** (for example the 0.5x level in D2.10) and documented as such.
  - Theo prefers to keep the project moving. Recall quizzes and self-explanations are deferred to the end (D1.16). He declined an optional diagnostic of rebalancing off month-end (Stage 2 chat); do not re-propose it.
- **Two design principles (new, Stage 6; Theo).** (1) Prefer the more mainstream choice with clearer logical support over Claude's own constructions. (2) Do the research that is necessary; the resume and interviews are the main purpose, learning a secondary one. Stage 6 was rebuilt under these two principles (decision log, Stage 6, "Date" paragraph).
- **Plain-language summaries (new, Stage 6).** Theo asks for "用直白的话" explanations of what a stage did and found. Give the question, what was tested, the answer, why, and how it fits the logic chain, with the notebook's numbers and no jargon beyond what is defined.
- **"What if we missed something?" (new, Stage 6).** When Theo questions a narrow design (for example "why only three signals; BH would handle more; copper looked informative before"), answer in two parts: (i) the power cost of adding tests and the hidden trials (thresholds, windows) that BH does not count; (ii) check honestly whether a real gap exists and look up what the repo already tested (copper: Stage 3 and LASSO). If there is a gap, propose the smallest clean test (Stage 6b: the daily versions of the other four Stage 4 triggers, own families, labelled as added after results).
- **Only what is necessary, with a clear logic chain (new, Stage 5).** When listing design choices, Claude filters them: each item must answer the stage's question. Theo uses the project in interviews, so every stage should state the question it answers, how each outcome would be read, and how it connects to the stages before and after.
- **Fix known small problems now (new, Stage 5).** When a review finds a small defect (for example a rerun fragility or a wrong sentence in a summary), fix it in a small revision run of the same stage rather than deferring it to the next stage's housekeeping.
- **Ex-post ideas (new, Stage 5).** Theo may propose ideas after seeing results (REV12). Evaluate them openly: they can enter the Stage 7 secondary set under the D5.15 rule (mechanism written first, specification frozen, every universe), tagged `ex-post`, never as confirmed evidence. Explain why a pattern found in a sample cannot be confirmed on that sample.
- **Evaluate first, then write.** When Theo replies to a review with his views, first evaluate his message point by point (agree, disagree, and why). Write prompts or doc changes only when he asks. If Theo asks for the documents after a review list without answering each item, Claude may take this as acceptance of its recommendations, but says so explicitly in chat (D4.17, D6.18).
- **Open decisions before documents (2026-12-20).** Before generating any prompt or doc update, list every item that still needs Theo's decision (including PROPOSED entries the update would create) and wait for his answers. Only then write the files, so that a new document never ends with "there is something else to decide". Prompt-level details that Claude fills in (labelled [Pn.m]) are flagged in chat when they differ from what was discussed (as for the test-log numbering in Stage 5).
- **Explain new labels in chat first.** Any new label or code (for example A/B/C episode classes, [P2.n] items, new decision numbers, family names) is explained in Chinese in chat **before** it appears in a doc.
- **Decisions are discussed first, then written up.** Details that Claude or Claude Code fills in without discussion are marked **PROPOSED** in the decision log, not LOCKED.
- **Clean decision log.** Changes to LOCKED rules say openly what changed, why, and what information was looked at (as in D2.10).
- **Use the gate terms precisely.** The gate checklist is the list under each stage in outline Section 6. The self-review (workflow step 3) is a separate step.
- **Challenge with evidence.** Theo questions claims that sound too strong. State uncertainty honestly and propose a test rather than assert.
- **Detailed explanations on request.** Theo asks for step-by-step explanations with the notebook's own numbers. Use worked examples from the repo.
- **Say whether a method is standard (Stage 3).** When proposing a method or convention, state whether it is the literature standard or Claude's own choice, and cite the standard alternative.
- **Test the data we have (Stage 3).** Theo prefers that available series be tested rather than pruned by Claude on redundancy grounds. Handle the multiple-testing cost explicitly instead. (This applies to features within a pre-registered test; Stage 5's "only what is necessary" applies to the number of strategy designs.)
- **Check the repo, not only the message (new, Stage 6).** An uploaded Claude Code message can be stale (in Stage 6b the earlier Stage 6 message was uploaded again). Always `git pull` and read the newest stage summary and commits.
- **Decision log before the prompt.** Theo commits the new decision-log entry before sending a prompt that refers to it. When Claude hands over a prompt together with a decision-log entry, it says so explicitly. In Stage 5b the entry was committed after the run (Claude Code used the working-tree text, D5.16 workflow note); remind Theo at hand-over.
- **Reviews end with a numbered list of pending items (Stage 4).** After a run, Claude lists the review decisions in Chinese with a recommendation each, and waits.
