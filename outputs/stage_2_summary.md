# Stage 2 summary: Transaction costs (run stopped at D2.4)

**Status: stopped at D2.4, waiting for Theo.** The LOCKED zero-spread rule (D2.4) fails for one currency-component, **ILS forward points**. As the stop rule [P2.4] requires, notebook 04 finished Steps 1 to 3, saved the diagnosis and stopped. **No effective spread, cost or net return has been computed.** Part H (housekeeping) is complete.

Run by Claude Code on 2026-12-19. All value-based work uses data up to 2021-06-30. Nothing was loaded after that date, and `data/raw/` and `data/interim/` were not read.

---

## Stopped at D2.4

### The failing currency-component: ILS forward points

| | ILS forward points |
|---|---|
| Zero points spreads (pre-evaluation weekdays) | 131 (2007: 51, 2008: 55, 2011: 25) |
| Share in at least one category | **53%** (rule: at least 80%) |
| Holiday | 9% |
| Repeated quote | 10% |
| Stale run (≥ 5 identical PX_LAST) | 8% |
| Bid = ask = PX_LAST | 47% |
| Isolated single day | 14% |
| Caught by one category alone | holiday 2, bid = ask = last 29, isolated 6 |
| Days in no category | 61, all in 2007 (33) and 2008 (28) |

Source: `outputs/tables/zero_spread_diagnosis.csv`, `zero_spread_diagnosis_days.csv`; notebook 04, Step 3.

**The pattern.**
- In 2007 and 2008 about 20% of ILS days have a zero points spread. From 2009 on there are none, apart from a 2011 episode, which the categories do catch.
- The zero-spread days come in blocks of consecutive days: 18 single days, 14 pairs, 9 triples, and blocks of up to 12 days. They are spread evenly across weekdays (21 to 29 per weekday), so the Israeli Friday is not the cause.
- Within a block, bid = ask moves every day, and PX_LAST differs from that value. So the day is not repeated, not stale, not bid = ask = last, and (inside a block) not isolated. The pattern looks like one contributor's price filled into both sides of the composite, but none of the five LOCKED categories describes it.

**Sample of zero-spread days with neighbouring quotes** (raw points in pips, scale 10,000; spot in ILS per USD):

| Date | Points bid | Points ask | Points last | Spot bid | Spot ask | Zero points spread | In a category |
|---|---|---|---|---|---|---|---|
| 2007-08-17 | −55.61 | −48.50 | −52.05 | 4.2330 | 4.2385 | no | |
| 2007-08-20 | −47.00 | −47.00 | −47.50 | 4.1962 | 4.2002 | yes | none |
| 2007-08-21 | −43.00 | −43.00 | −43.00 | 4.1890 | 4.1955 | yes | bid = ask = last |
| 2007-08-22 | −44.00 | −44.00 | −46.50 | 4.1690 | 4.1750 | yes | none |
| 2007-08-23 | −41.00 | −41.00 | −49.50 | 4.1581 | 4.1621 | yes | none |
| 2008-02-28 | 27.00 | 27.00 | 19.00 | 3.6164 | 3.6223 | yes | none |
| 2008-02-29 | 31.00 | 31.00 | 29.50 | 3.6393 | 3.6433 | yes | none |
| 2008-03-03 | 33.00 | 33.00 | 26.50 | 3.6530 | 3.6590 | yes | none |
| 2008-03-04 | 37.00 | 37.00 | 27.50 | 3.5930 | 3.6000 | yes | none |
| 2008-03-05 | 31.00 | 31.00 | 27.50 | 3.5895 | 3.5970 | yes | none |

On ordinary days the ILS points spread is about 5 pips (median 5.3).

**Materiality.**
- 8 ILS month-end source dates have a zero points spread: 2007-08-31, 2007-10-31, 2007-12-31, 2008-01-31, 2008-02-29, 2008-03-31, 2008-04-30 and 2008-05-30.
- ILS is held (short) on 7 of them in the unscaled baselines: EM 4 months (weight −0.20), Combined 1 (−0.125), Options 2 (−0.167).
- In 2007 and 2008 the ILS points half-spread on days with a positive spread is about 0.96 bp, against 8.15 bp for spot.
- So either treatment changes a portfolio's monthly cost by about 0.2 bp in a handful of months. This is economically negligible.

### Recommendation

**Treat the ILS zero points spreads as missing quotes** and replace them with the backward-looking typical spread, like the 41 passing currency-components. Reasons:
1. The pattern is an artifact pattern: bid = ask moving every day, a different PX_LAST, confined to two early years of one quote source, and absent from 2009 on.
2. Treating a zero spread as missing **raises** the cost, so it is the conservative choice (Theo's framing: report costs honestly; D2.1 is deliberately an upper bound). Keeping the zeros would understate ILS costs.
3. The effect is negligible either way (about 0.2 bp per month in 7 portfolio-months), so the choice cannot change any conclusion.

**How to record it (Theo's choice):**
- **(a) Currency-specific (recommended):** "ILS forward-point zero spreads (2007-2011) are treated as missing quotes; diagnosis share 53%; pattern described in the Stage 2 summary."
- **(b) General:** add a sixth artifact category to D2.4, "zero spread inside a multi-day block in which PX_LAST differs from bid = ask", and rerun the diagnosis for all currencies. This is more general, but it changes a LOCKED rule after seeing the data. It would not change any verdict (all others already pass).
- **(c) Keep the ILS zeros as real.** This is not recommended, because it is the non-conservative direction.

### Two more facts from the diagnosis Theo may want before deciding

- **HUF forward points pass at exactly 80%** (8 of 10 days, all isolated). It is borderline but passes under the literal rule.
- **Most passing verdicts rest on category 4 (bid = ask = PX_LAST) and category 5 (isolated).**
  - Category 4 is the only category for 245 of 689 zero spot days and 135 of 508 zero points days.
  - On ordinary days with a positive spread, PX_LAST already equals the mid on 58% of spot days (40% to 82% by currency) and 75% of points days, so category 4 is a weak discriminator. On zero-spread days the share is 99% to 100%, well above that base rate, so it does carry some information.
  - For information only, without category 4: 14 currency-components would fall below 80%, including PHP spot (57%), COP spot (49%) and IDR spot (46%).
  - **This does not call the treatment into question.** Errors in the "artifact" direction replace a zero with a positive typical spread, which only raises costs (the conservative side). I do not recommend changing the rule.

---

## 1. What was done

- **Part H (housekeeping), complete:**
  - Notebook 03 has a new Step 6b, a variance-ratio diagnostic of daily versus monthly volatility. Its statistics are in `src/stats.py`.
  - The Step 6 and closing-summary text of notebook 03 is corrected.
  - Small doc fixes: the methods note on daily carry accrual, and the registry rows for `decision_log.md`, `handoff_notes.md` and `discussion_log.md`.
- **Part A (shared code), partial.** Added to `src/backtest.py`: `half_spreads_from_quotes`, `holiday_dates_by_currency`, `zero_spread_diagnosis` and `diagnosis_summary`. No existing function was changed (the diff only appends, 205 lines). The remaining cost functions (`effective_half_spreads`, `trade_day_half_spreads`, `full_round_trip_costs`, `trading_realistic_costs`, `net_returns`, `breakeven_multiplier`) are written after Theo's decision, together with Steps 4 to 13.
- **Part B (notebook 04), Steps 1 to 3:**
  - rebuild of the 8 gross baselines;
  - quoted half-spreads with a worked example;
  - the D2.4 diagnosis, the ILS investigation and the stop section;
  - the 6 sanity checks that apply so far, all of which pass.
- **Part C (docs), for what exists:**
  - `requirements.txt` (`holidays==0.111`);
  - README;
  - data dictionary Section 10, plus a note on asynchronous closes under "Close times";
  - methods notes: variance ratio, asynchronous trading, log half-spreads, composite quotes and zero spreads;
  - artifact registry.

**Commits** (all on `main`):

| Commit | Content |
|---|---|
| `3f6e730` | Part H: notebook 03 Step 6b, `src/stats.py`, diagnostic tables and figure, text fixes, methods notes, registry rows |
| `4872faf` | `src/backtest.py`: quote and zero-spread diagnosis functions |
| `691ad14` | notebook 04 Steps 1 to 3 and outputs (stopped at D2.4) |
| `86ea6ff` | docs: requirements, README, data dictionary Section 10, methods notes, registry |
| (this commit) | this summary, and the data-dictionary note on asynchronous closes |

## 2. Key numbers

### 2.1 Quoted spreads (notebook 04, Step 2; pre-evaluation weekdays)

- **Coverage.** 99,478 currency-days with a spot or 1M forward row. Spot bid/ask are observed on 99,267, and the points component on 97,992.
- **Zero spot spreads: 689.** PHP 237, COP 164, IDR 67, PEN 65, KRW 39; G10 0 to 8 each. These reproduce `zero_spread_counts.csv` exactly.
- **Zero points spreads: 508.** ILS 131, INR 79, PHP 51, CLP 37, IDR 30. Only 11 days have a zero **outright** forward spread: most zero points spreads are hidden inside a positive outright spread, which is why D2.4 works on components.
- **Negative (impossible) points spreads: 57**, of which BRL has 33. They are treated as missing points quotes.
- **Missing quotes.** Spot: 211, of which 112 are Stage 0 crossed quotes. Points: 1,486, mostly KRW 353, ZAR 227, MYR 181, PEN 110 and CLP 100.
- **Median quoted half-spreads** (all pre-evaluation days, bp, spot / points / 1M forward), before any D2.4 treatment:
  - EUR 0.8 / 0.1 / 0.9; JPY 1.2 / 0.2 / 1.4; AUD 2.1 / 0.1 / 2.3;
  - MXN 4.3 / 0.6 / 5.1; KRW 1.4 / 4.5 / 6.1; ZAR 12.2 / 0.4 / 12.6; HUF 13.1 / 1.2 / 14.8.
  - These are diagnostic only. The Step 5 comparison of G10 and EM costs comes after the decision.

### 2.2 D2.4 diagnosis (notebook 04, Step 3)

- 42 currency-components have zero spreads. **41 pass the 80% rule; ILS points fail (53%).** HUF points pass at exactly 80%.
- Days per category, all currencies (spot / points):

| | holiday | repeated quote | stale run | bid = ask = last | isolated |
|---|---|---|---|---|---|
| Days in the category | 67 / 32 | 8 / 56 | 0 / 50 | 687 / 414 | 417 / 227 |
| Caught by it alone | 0 / 2 | 0 / 0 | 0 / 0 | 245 / 135 | 0 / 19 |

### 2.3 Variance-ratio diagnostic (notebook 03, Step 6b; Part H)

Variance ratios $VR(21)$ with the heteroskedasticity-robust Lo-MacKinlay $z^*$:

| Series | 2007-02 to 2009-06 | 2009-07 to 2018-06 | Validation | Discovery |
|---|---|---|---|---|
| G10 portfolio | 0.84 (−0.46) | 0.76 (−1.81) | 1.12 (0.31) | **0.78 (−1.23)** |
| EM portfolio | 0.60 (−1.09) | 0.73 (−2.10) | 1.67 (2.46) | **0.69 (−1.84)** |
| Combined portfolio | 0.79 (−0.63) | 0.87 (−1.02) | 1.42 (1.66) | **0.83 (−1.10)** |
| Options portfolio | 0.60 (−1.16) | 0.84 (−1.31) | 1.36 (1.42) | **0.72 (−1.65)** |
| EUR | 1.36 (1.34) | 0.96 (−0.35) | 0.81 (−0.81) | 1.06 (0.55) |
| All 27 currencies: mean $VR(21)$; number significantly below / above 1 | 1.15; 0 / 2 | 0.91; 1 / 2 | 1.08; 0 / 3 | 0.97; 0 / 1 |

Under iid returns the standard deviation of $VR(21)$ is about 0.20 for the GFC subperiod, 0.18 for validation, 0.10 for 2009 to 2018 and 0.09 for discovery.

**Findings.**
1. **Liquid single pairs show no data or timing problem.** EUR, GBP, AUD and JPY are close to 1. Across the 27 currencies, none is significantly below 1 on discovery.
2. **The long-short portfolios are below 1 on discovery (0.69 to 0.83), but none is significantly so.** Only 1 of 12 portfolio-subperiod cells is significant (EM 2009 to 2018, $z^*$ = −2.10, p = 0.04). In validation all four are **above** 1. The four portfolios share currencies, so they are not independent evidence.
3. **Asynchronous snapshots are real for eight currencies.**
   - Lag +1 correlation with EUR: MYR 0.31, KRW 0.26, THB 0.23, IDR 0.21, INR 0.15, PHP 0.14, ILS 0.12, CLP 0.11, with lag −1 near 0.
   - All G10, MXN, BRL, ZAR, TRY, PLN and HUF are between −0.07 and +0.03. AUD and JPY are synchronous with EUR.
   - These eight currencies take 42% of EM's gross weight, 24% of Combined's, 16% of Options' and 0% of G10's.
   - One-day effects explain about a third of EM's shortfall from 1 ($VR(2)$ = 0.90), and little of G10's ($VR(2)$ = 0.96).
4. **G10's gap builds up slowly.** $VR$ = 0.96, 0.90, 0.83 and 0.78 for $q$ = 2, 5, 10, 21. Many small, mostly negative autocorrelations add up to −0.15 over lags 1 to 21. This is mild one-to-four-week reversal, mainly in 2009 to 2018. It is not significant, and it reverses in validation.
5. **Bad prints.** Four one-day spikes in daily spot reverse fully the next day: PEN 2011-01-14 (−7.9%), 2011-01-24 (−15.8%) and 2012-02-01 (−18.8%), and PHP 2010-10-04 (−11.0%).
   - None is on a month-end source date, so no monthly return is affected.
   - Removing them moves EM's discovery $VR(21)$ only from 0.69 to 0.72.

**Reading.** The evidence is mixed and weak. Sampling noise is a sufficient explanation for the portfolio gap. Asynchronous EM snapshots contribute measurably to the EM, Combined and Options gap. Mild intramonth reversal in 2009 to 2018 cannot be ruled out, but it is not stable. There is no evidence of a persistent property that makes daily volatility systematically too high.

**Regression check (Part H).**
- Notebook 03 was rerun in full. `git diff --stat` showed changes only in notebook 03 and `src/stats.py`, plus the four new files (`variance_ratios.csv`, `daily_autocorrelations.csv`, `lead_lag_correlations.csv`, `03_variance_ratios.png`).
- **No Stage 1 table or figure changed, not even byte-wise.** All 15 notebook-03 sanity checks pass.

## 3. Gate checklist (outline Section 6, Stage 2)

- **"Net performance of both baselines reported":** **not yet.** The run stopped at D2.4 before any net return, as [P2.4] requires.
- **"Theo can explain how costs differ between G10 and EM and why":** deferred to the end-of-project review (D1.16). The material (notebook 04, Step 5: spreads over time and by currency, with the interpretation) has not been produced yet, because Step 5 follows the D2.4 treatment. Step 2 already shows the raw contrast: median quoted spot half-spreads of 0.8 to 2 bp for EUR, JPY and AUD against 4 to 13 bp for MXN, ZAR and HUF.

## 4. Review points (handoff notes)

| Review point | Status |
|---|---|
| Formulas and signs (D2.1 uses the post-inversion bid/ask) | Not yet: costs not computed. The inversion with the bid/ask swap is verified: raw and converted spot half-spreads agree to $10^{-12}$ on every day (sanity check), and the worked example shows it for JPY. |
| Exposure, not turnover | Not yet. |
| Zero spreads: diagnosis before any net return | **Done:** the diagnosis ran first, and no net return exists. |
| Zero spreads: backward-only replacement; effect on PHP, COP, IDR, PEN, KRW | Not yet (Step 4). |
| Missing bid/ask (ZAR 1M 2007-09 to 2008-06; crossed quotes) | Counted (ZAR 227 missing points days; 112 crossed spot and 78 crossed forward quotes); the replacement comes in Step 4. |
| D1.7 early exits close at the exit-day spot bid or ask | Not yet. |
| Gate item: G10 versus EM costs with 2008 and 2020-03 | Not yet (Step 5). |
| Break-even multipliers for all 8 baselines | Not yet. |
| Evaluation period: nothing after 2021-06-30 loaded | **Done:** every panel's latest date is 2021-06-30 (sanity check 2). |
| Variance ratio: notebook 03 claims no more than the evidence; no Stage 1 result changed | **Done:** see Section 2.3. |

## 5. Prompt-level specifications [P2.n]

| Item | Status |
|---|---|
| [P2.1] Variance-ratio diagnostic | Applied as specified. **Additions:** $q$ = 2 as a supplementary horizon (one-day effects show up fully there); a scan of EUR against every currency at lag +1; a one-day-reversal (bad print) screen with a sensitivity check. The Lo-MacKinlay small-sample correction ($m = q(T-q+1)(1-q/T)$) is used in the numerator; the robust $z^*$ is exactly the prompt's formula. A Monte Carlo check with fat-tailed iid data gave mean $VR(21)$ = 1.01 and a 5.7% rejection rate at 5%. |
| [P2.2] Half-spread definitions | Applied. **Hard point:** on 76 days the raw points spread is positive but $h^P = h^F - h^S$ is zero or negative in logs (down to −4.23 bp; TRY 33, ZAR 24, MXN 9, BRL 6, CLP 2, ILS 2). This is log geometry when the forward is far from spot. Planned: floor $h^P$ at 0 and exclude these days from the "positive observed" pool (conservative). See Section 9. |
| [P2.3] Artifact categories | Applied. Choices: holiday calendars from `holidays` 0.111 (home country plus US; EUR = TARGET; CNH = mainland China plus Hong Kong); "previous / next available weekday" = the currency's previous / next row with a quote; reconstructed raw points rounded to 6 decimals so that exact comparisons are not broken by floating-point noise. An extra day-level output, `zero_spread_diagnosis_days.csv`, holds flags only. |
| [P2.4] Stop rule | **Applied:** ILS points fail, and the run stopped after Step 3. |
| [P2.5] to [P2.12] | Not reached. |

## 6. Issues, interpretations and conflicts

- **Asynchronous closes.** The data dictionary assumed that all FX PX_LAST values are the New York close. Step 6b shows that this does not hold for eight currencies. I added a factual note under "Close times" in the data dictionary. Month-end returns are not affected; daily covariances and daily signals are.
- **Bad prints in daily spot** (PEN 2011-01-14, 2011-01-24, 2012-02-01; PHP 2010-10-04).
  - Stage 0 had no daily spike screen for spot. None of the four is on a month-end, so no monthly return changes.
  - They do enter the 63-day covariances of the vol-targeted EM and Combined baselines for about three months after each print. Stage 1 results were left unchanged, as instructed.
- **Implausible quoted spreads off trade days.** PHP 1M forward on 2010-02-11 has a half-spread of 11,649 bp, and THB 1M forward on 2019-04-25 774 bp.
  - None falls on a month-end source date.
  - The largest trade-day half-spreads are THB 2008-03-31 (173 to 176 bp, before THB enters any universe), ZAR 2017-12-29 (159 bp), PEN 2017-06-30 (139 to 141 bp), HUF 2008-12-31 and KRW 2008-11-28. D2.4 does not treat wide spreads; they are used as quoted.
- **Interpretation of "bid-ask bounce" removal.** The notebook 03 text now says explicitly that bounce does not apply to mid prices, rather than dropping the word silently, so that a reader of the old version sees the correction.
- **No conflict with `CLAUDE.md` or a LOCKED decision** in the work done. The stop itself is the LOCKED rule working as designed.

## 7. Variant count

0 new variants (cost scenarios are not variants, D2.6, and none was computed). Running total: **50**.

## 8. Proposed Stage 2 decision-log text (for Theo to edit; PROPOSED)

> **What was done (first run, 2026-12-19):** Part H housekeeping (variance-ratio diagnostic, notebook 03 Step 6b; doc fixes). Notebook 04 Steps 1 to 3: rebuild of the gross baselines (exact), quoted half-spreads, and the D2.4 zero-spread diagnosis. The run stopped at D2.4 because ILS forward points failed the 80% rule (53%); no net return was computed.
>
> **D2.7 ILS forward-point zero spreads (PROPOSED).** The 131 ILS zero points spreads (2007-2008 and 2011) are treated as missing quotes and replaced under D2.4. Their pattern (multi-day blocks with bid = ask moving daily and PX_LAST different) is an artifact pattern outside the five categories. Treating them as missing is the conservative direction, and the cost effect is about 0.2 bp per month in 7 held portfolio-months.
>
> **D2.8 Log points component floored at zero (PROPOSED).** On the 76 days where the raw points spread is positive but $h^F - h^S \le 0$ in logs, $h^P$ is set to 0 (so $h^F_{\text{eff}} = h^S_{\text{eff}}$) and the day is not used as a positive observation for replacement.
>
> **Variance-ratio result (Stage 2 housekeeping).** Daily-based volatility exceeds monthly volatility on discovery (portfolio $VR(21)$ 0.69 to 0.83), but no portfolio ratio is significant on discovery, single currencies are close to 1, and validation ratios are above 1. Eight EM currencies are recorded before the New York close (lag +1 correlation with EUR 0.11 to 0.31). Sampling noise is a sufficient explanation; asynchronous snapshots explain part of the EM gap.

## 9. Items that need Theo's judgment

1. **ILS forward-point zero spreads (blocking).** Recommendation: treat them as missing, recorded as a currency-specific decision (option (a) above).
2. **Flooring $h^P$ at zero on 76 days** ([P2.2] hard point). Recommendation: accept. It is conservative, at most 4.23 bp on one day, and mostly below 0.01 bp.
3. **Daily realized volatility as a monthly risk target in Stage 3** (variance-ratio evidence, Section 2.3). Recommendation:
   - **Use it for timing, not as an unbiased level.** Daily-based forecasts correlate with realized risk (Stage 1: 0.44 to 0.53), and the gap to monthly volatility is not statistically established. Do not assume, however, that $\sqrt{252}\times$ daily volatility equals monthly volatility in level. Where a level matters, compare forecasts with realized monthly outcomes.
   - **For portfolios or signals that combine currencies across time zones, remove the asynchronous part.** Use two-day (or weekly) returns, or add the lag-1 cross-covariances (a Dimson-style adjustment), at least for the eight currencies listed.
   - **Remove the four PEN and PHP bad prints from any daily input first.**
4. **Bad prints in daily spot.** Recommendation: record them as known data errors; in Stage 3 and later, neutralize them in daily inputs (spot return set to 0 on the print and on the reversal day). Leave Stage 1 as it is, since the effect on vol targeting is small (EM discovery $VR$ 0.69 → 0.72; no monthly return changes).
5. **Category 4 as a weak discriminator.** Information only. Recommendation: no change to D2.4, because its errors go in the conservative direction.
6. **Wide quoted spreads** (PHP forward 2010-02-11 and others). Recommendation: no rule needed for D2.1, since none is on a trade day. Revisit only if a later stage trades daily.
