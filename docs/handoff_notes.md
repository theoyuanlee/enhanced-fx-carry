# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. It describes the **current state** and is rewritten at the end of each stage (last: end of Stage 7, when the research was completed). The history of each stage's discussion (questions, answers, alternatives) lives in `docs/discussion_log.md`, which is append-only.

---

## State at the end of the Stage 7 chat (2026-12-30): the research is complete

- **Stages 0 to 7 are complete** (Stage 3 with 3b, Stage 5 with 5b, Stage 6 with 6b; Stage 7 in two steps, 7a and 7b, plus a text-only wording fix). No further stage is planned.
- **Stage 7 (final hold-out evaluation, 2021-07 to 2026-06, 60 months):**
  - **Design and freeze:** D7.1 to D7.13, committed in `d89066a` before any evaluation-period computation. Two questions: A, do the weak candidates of Stages 4 to 6 beat their baselines; B, does "volatility is predictable" replicate.
  - **Stage 7a** (notebook 12; `2e3399c` to `aa37564`; `outputs/stage_7a_summary.md`): freeze record, DSR on pre-evaluation data, evaluation-period data checks, no return computed. Review and Theo's decisions: D7.14 (all 10 CIP episodes class B; no class-B robustness check, option (a); check 4 accepted as an explained failure; the COP year-end 2025 forward dislocation is information only).
  - **Stage 7b** (notebooks 13 and 14; `157a79d` to `f1350ff`; `outputs/stage_7b_summary.md`): blind development with inputs cut at 2021-06-30, pre-unblinding commit `a997718`, single run `1a9d1a6` (only the switch differs), one documented post-run fix (`28c2dff`, a text column). Review and corrections: D7.15.
  - **Wording fix** (`1e6cf26`, text only, D7.15): logic-chain step 3 split into its volatility and crash halves; R1 described as approximately zero; conclusion "no alpha and no reliable risk control".
- **What Stage 7 found (details in D7.15):**
  - **Question A: 0 of 10 candidates confirmed** (the outcome recorded in advance as most likely). R1 Combined: Sharpe difference −0.001 (discovery +0.11), approximately zero. SL-1.0 EM: matched ES95 +1.07 / +2.02 pp, same sign as discovery and larger, $q$ 0.15 (raw $p$ 0.050 / 0.043), no claim. SL-1.0 G10 and Combined, VTW-EW: no effect. REV12 (ex post): reversed and negative.
  - **Question B: 9 of 10 `EVAL-H3` tests confirmed, all 10 with the Stage 3 sign.** HAR beats the historical mean in all four portfolios (Clark-West $t$ 2.8 to 4.9; $R^2_{OOS}$ 0.19 to 0.54); ATM and VRP predict next-month currency volatility in G10 and EM-options; Pooled ATM not confirmed ($t$ 0.49). The crash half of step 3 was not retested.
  - **Baselines:** a strong five years for carry outside G10 (net Sharpe under D2.1 0.5x: EM 1.16, Combined 1.11, Options 0.96, G10 0.21). Whole sample 2007-02 to 2026-06: Combined 0.36, EM 0.33, Options 0.27, G10 0.02 (s.e. about 0.23; descriptive, computed in chat).
  - **DSR at the freeze:** every candidate below 0.14 against $SR_0$ = 0.53 a year for 299 trials.
- **Counts:** 299 variants; 4,905 strategy-test rows; 116 verdict rows (0 supported); 2,240 regression tests; Stage 7: 165 evaluation test rows, 10 evaluation verdicts (0 confirmed), 10 `EVAL-H3` tests (9 confirmed).

## The final logic chain (for the write-up and interviews)

1. **The carry premium is uncertain in size.** Net Sharpe at most 0.18 in discovery (2007–2018), 0.96 to 1.16 outside G10 in the evaluation (2021–2026); about 0.3 outside G10 over the whole sample (G10 0.02), with a standard error of about 0.23. One period cannot settle it.
2. **Returns are not predictable from the signals** (H1 0 of 24, H2 0 of 148, LASSO 0 of 8), also when combined.
3. **Volatility is predictable; crashes are not.** The volatility half replicates on held-out data (EVAL-H3, 9 of 10). The crash half rests on the pre-evaluation evidence (tail indicator 0 of 27; D4.15) and was not retested.
4. **Turning volatility forecasts into rankings, weights, scaling or triggers does not beat the baselines net of costs** (H4, H5: 0 of 80 supported; R1 approximately zero out of sample); volatility tilts worsen the tail (D4.15).
5. **Momentum does not diversify the crashes**; one-month momentum is itself a one-month lagged reaction (H6, D5.12); REV12, an ex-post idea, lost money out of sample.
6. **Reacting inside the month does not escape the lag** (H7): the stop-loss acts after most of a crash month's loss; daily triggers cut before rebounds. Out of sample the EM stop-loss tail gain had the right sign but did not survive correction.
7. **Overall: no alpha and no reliable risk control.** No signal improves FX carry net of costs out of sample, and no rule reliably reduces its tail losses. The one robust result is that volatility is predictable, and volatility is not carry's crash risk. **Do not use "risk control rather than alpha"** (D7.15).

## Remaining work (in chat; agreed order, 2026-12-30)

1. ~~Update `handoff_notes.md` and `discussion_log.md`~~ (this update).
2. **Final project summary**, written for interviews: the question, the design (pre-registration, three-period split, multiple testing, blind single run), each stage's question and answer, the logic chain above, and the whole-sample numbers.
3. **Resume update and memorization sheet.**
   - The resume states only what survived: the pre-registered null on strategies, the out-of-sample replication of volatility predictability, and the research process. It never quotes unadjusted statistics as findings (for example SL-1.0 EM's raw $p$ 0.043 is not a result; its $q$ is 0.15).
   - The memorization sheet: the numbers above, the methods (Fama-MacBeth, HAR, Clark-West, Ledoit-Wolf, block bootstrap, BH/Holm, DSR), why each was chosen, and likely interview questions (Why no result? Is the null a failure? Why trust the evaluation? Why did carry do well in 2021–2026? Why did the FXCTEM8 correlation fall?).
4. **End-of-project review (D1.16):** the deferred gate quiz on the Stage 0 facts and Theo's own explanations of the notebooks; the memorization sheet can serve as the quiz source.

## Points for the write-up

- Claims match exactly what was tested: the step 3 split; "approximately zero" for R1 in prose while the mechanical label `reversed` stays in the tables; the Pooled ATM post-run diagnostic is not used as an explanation (D7.15).
- Secondary results (REV12, VTW-EW) are labelled exploratory; conclusions rest on the primary set.
- The G10 quote-break caveat (D2.9) stays next to every G10 cost statement.
- Null results are findings (outline principle); the number of trials (299) and the DSR statement are part of the story.
- Known limitations to state: one five-year evaluation window (Sharpe s.e. about 0.45); quoted Bloomberg spreads without market impact; TRY's offshore segmentation from 2022 (D7.14) kept as tradable carry; the FXCTEM8 correlation drop in 2021–2026 is not attributed.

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
- **Partial answers (new, Stage 7).** When Theo answers only some items of a list ("我选2a"), Claude confirms the remaining items explicitly before writing anything. "根据你的建议给prompt" means accepting every recommendation; Claude says so in chat.
- **Claims must match what was tested (new, Stage 7).** In reviews, Claude checks the wording of summaries and READMEs against the tests actually run (for example "step 3 strengthened" when only its volatility half was tested; "reversed" for an estimate of −0.001), and fixes overstatements in a text-only commit.
- **Single runs are protected (new, Stage 7).** A one-shot evaluation is developed blind (inputs cut at the boundary), committed before the run, and run once; any later fix is reported with both versions (D7.11, methods note "Blind development before a single run").
