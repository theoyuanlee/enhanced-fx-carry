# Handoff notes between chats

These notes carry working context from one chat to the next. Decisions themselves live in `docs/decision_log.md`; this file holds the context around them: housekeeping items, review points, and how Theo prefers to work. Update it at the end of each stage.

---

## State at the end of the Stage 0 chat (2026-12-18)

- **Stage 0** is complete through Revision 2 (`outputs/stage_0_summary.md`, sections "Revision 1" and "Revision 2"). The processed panels are unchanged since the first run: the regression check gave 0 differing cells.
- **Gate:** two of the three items are satisfied; the memory item is deferred by Theo (decision log, Stage 0 gate status). Before reviewing Stage 1:
  - run a short quiz in chat on the Stage 0 gate facts (`outputs/stage_0_summary.md`, Section 2);
  - let Theo explain both Stage 0 notebooks in his own words (workflow step 3).
- **Stage 1** design choices are agreed and LOCKED in the decision log (D1.1 to D1.11). The next chat writes the Stage 1 prompt from them. Theo asked for the Stage 1 prompt to be written in a new chat.

## Working preferences (Theo)

- **Language:** discussion in chat is in Chinese. Prompts, code, notebooks and docs are in English (outline principle 7).
- **Guiding principle, stated by Theo:** *everything is judged from the standpoint of actual trading* (一切为了实际交易出发). Data that cannot represent a real trade is not used, and every such exclusion is reported together with a diagnostic version without it (D0.12).
- **Explain new labels in chat first.** Any new label or code (for example the A/B/C episode classes) should be explained in Chinese in chat **before** it appears in a doc. Theo did not see the A/B/C labels in chat and was confused when they appeared in the decision log.
- **Decisions are discussed first, then written up.** Theo prefers to settle a decision in chat, then receive the prompt or the doc change.
- **Clean decision log.** Changes to LOCKED rules must say openly what changed, why, and what information was looked at (for example "revised after seeing gap data; no returns examined").
- **Use the gate terms precisely.**
  - The **gate checklist** is the list under each stage in outline Section 6.
  - Theo's self-review, explaining the notebooks (workflow step 3), is a separate step.
  - Do not merge the two when describing what is pending.

## Housekeeping for the start of the Stage 1 prompt

These are small fixes left over from Stage 0. Include them as a first section of the Stage 1 prompt.

1. **THB episode text.** In `outputs/tables/cip_gap_episodes.csv`, the `class_reason` of THB 2008-09 to 2009-04 still reads "proposed class A for Theo's decision". It is approved; the approval is only recorded in `theo_decision`. Update the text.
2. **NDF ratio test.** Notebook 01, Step F, result markdown says a wrong NDF mapping "would give ratios far from 1". That overstates the F/S ratio test. Since $F/S = 1 + p/(\text{scale}\cdot S)$, pairing a family with the wrong spot often still gives a ratio near 1, so the test is only weak evidence. That is why the three discriminating tests exist. Correct the wording; the result does not change.
3. **KRW thin months.** `KWO1M` is thin in 2016-11 to 2017-12 and 2020-05 to 2020-09. Report how many KRW month-ends in those windows use a fallback or are missing. Do not substitute a 3M-based carry unless Theo decides to.

## Points to check when reviewing Stage 1

- **The daily-to-monthly identity of D1.5** must hold. Mismatches must be counted and explained, not hidden.
- **No look-ahead in membership:**
  - currencies are never dropped at $t$ because data is missing at $t+1$ (D1.7);
  - THB enters at 2009-07-31 and CNH at 2010-08-31, with CNH options from 2011-02-28;
  - nothing is used after 2021-06-30; the last return is June 2021, formed at the end of May 2021 (D0.2).
- **Late-2008 carry spikes.** Funding currencies (EUR, CHF, DKK, JPY, CAD) show large negative 1M implied-differential spikes in late 2008 (CIP basis blowout). 1M forwards that span year-end can carry turn-of-year effects. These prices are real and kept, but check that the notebook comments on how they move rankings in those months.
- **Combined universe.** It will mostly be long EM, short low-yield G10. Expect it to look like an EM-versus-funding-currency trade, and check that the notebook says so.
- **Benchmarks** (D1.9). Differences from the DB and Bloomberg indices must be explained with the methodology differences, and stated with caution where index details are not certain.
- **Vol targeting.** $\sigma^*$ comes from the discovery period. Without the 2x cap it does not change the Sharpe ratio, only the level. Check that the notebook does not present the scaled Sharpe as an improvement caused by $\sigma^*$.
- **Zero spreads.** Bid = ask on some days (e.g. PHP spot on 238 days). This matters for Stage 2 costs, not Stage 1, but note it.

## Later-stage reminders (already in the decision log, repeated for convenience)

- **Stage 3:** option signals at month-end use the same `source_date` as the FX month-end of that currency. Delta conventions differ across pairs, so compare RR and BF levels across currencies with care. A 24-month minimum window leaves 2008 as warm-up only.
- **Stage 2 and 6:** the daily return method (mark-to-market of the held forward) is still open.
- **Stage 6:** FOMC dates must be collected externally.
- **Stage 7:**
  - rerun every data-quality screen, including the CIP gap screen with SOFR or OIS and the pre-committed thresholds (D0.12), before any evaluation-period computation;
  - Theo approves the episode classes first;
  - report the excluded and the not-excluded (diagnostic) versions.

## Theo's Stage 0 questions and the answers given (for consistency)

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
