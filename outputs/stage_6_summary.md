# Stage 6 summary: intra-month risk management with daily signals (H7, Question C)

Stage 6 asks Question C (D6.1): every rule of Stages 1 to 5 that helps in carry crashes reacts to the previous month. Does the same reaction, decided at the close of day $d$ inside the month and executed at the close of $d+1$ (D6.2), reduce ES95 and drawdown at matched volatility, net of costs, relative to monthly-only rebalancing? Three rules are tested (D6.3 to D6.5), each changing one thing relative to a monthly rule already tested:
- Rule A: weekly vol targeting, `VTW-63` and `VTW-EW`;
- Rule B: the Stage 4 VIX trigger checked daily, `VIX-D`;
- Rule C: an intra-month stop-loss, `SL-1.0`, with `SL-0.5` and `SL-1.5` as sensitivity.

Everything uses data up to 2021-06-30 only.

## 1. What was done

| Commit | Part | Content |
|---|---|---|
| `c8577de` | [P6.1] | Notebook 08: `STAGE_ORDER` gains `S6-` and `S7-` (D6.14). Rerun alone: every output and the three shared files byte-identical; only the code line and execution metadata changed. |
| `83d7d51` | [P6.2] | Notebook 09: its local `replace_own_rows` orders the blocks as earlier stages (`S1-`, `S4-`), its own rows, other `S5-` rows, then later stages (`S6-`, `S7-`). Rerun alone: every output byte-identical. |
| `beab6e4` | [P6.4] to [P6.8] | `src/backtest.py` (append only): `intra_month_scale_paths` (timing engine), `intra_month_strategy_returns` (gross and costs), `trading_realistic_costs_held`, `screen_intra_month_spreads`. `src/signals.py`: `vix_daily_z`, `month_to_date_return`. No existing function changed. |
| `2907804` | [P6.3], [P6.9] to [P6.17] | Notebook `11_daily_risk_management.ipynb` (Steps 1 to 17) with its 11 tables, 5 figures, 2 local panels, the `__v2_20261222` copies of the shared tables, and the `S6-` rows in `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv`. |
| `0bf7b0a` | [P6.18] | Docs: 5 methods-notes entries, data dictionary Section 14, artifact registry, README (status, run command, rerun note). |
| this commit | [P6.19] | This summary. |

## 2. Regression checks

- **Housekeeping.** Notebooks 08 and 09 rerun alone after [P6.1] and [P6.2]: `git diff --stat outputs/` empty for both; only the notebooks changed.
- **The engine reproduces the monthly rules** (check 3):
  - with every target NaN it reproduces the 6 baselines in all four scenarios (largest gap 0.0);
  - with the Stage 4 start scales it reproduces S4-025 to S4-027 (largest gap $1.0\times10^{-16}$);
  - `trading_realistic_costs_held` with `previous = weights.shift(1)` equals `trading_realistic_costs` (gap 0.0);
  - the VTW month-start scales equal `vol_forecasts.csv` (largest gap $4.4\times10^{-16}$);
  - `VTM-EW` reproduces S1-037 to S1-039 (discovery; see Section 6).
- **Baselines** (check 2): `strategy_net_returns` reproduces `net_returns_monthly.csv` (largest gap $1.0\times10^{-16}$).
- **Shared tables** (check 13):
  - rows of other stages are byte-identical to the `__v2_20261222` copies: `strategy_tests` 4,257 rows (1,269 `S6-`), `strategy_verdicts` 104 (12), `variant_log` 287 (30);
  - after notebook 11 has written, notebooks 08 and 09 rerun alone (executed copies discarded) leave all 178 tables and figures byte-identical.
- **Determinism.** The notebook run and a script run of the same code produce byte-identical tables and figures.
- **All 13 sanity checks pass.**

## 3. Key numbers

### 3.1 Verdicts (D6.12): H7 is not supported for any variant

ES95 difference at matched volatility (variant minus baseline, monthly log units; positive = better tail), discovery, with BH $q$ in `H7-ES-U` and `H7-ES-V`, and the Sharpe point difference. D2.1 0.5x / D2.2 1x.

| Variant | Universe | dES95 vs unscaled (q) | dES95 vs vol-targeted (q) | dSharpe vs unscaled | Verdict |
|---|---|---|---|---|---|
| VTW-63 | G10 | −0.000 (0.99) / −0.000 (1.00) | +0.004 (0.12) / +0.004 (0.11) | −0.04 / −0.04 | not supported |
| VTW-63 | EM | −0.002 (0.78) / −0.002 (0.80) | +0.000 (0.91) / −0.000 (0.94) | −0.19 / −0.23 | not supported |
| VTW-63 | Combined | +0.003 (0.78) / +0.002 (0.80) | +0.000 (0.91) / +0.000 (0.94) | −0.01 / −0.04 | not supported |
| VTW-EW | G10 | +0.007 (0.46) / +0.007 (0.50) | +0.010 (0.10) / +0.010 (0.11) | +0.04 / +0.03 | not supported |
| VTW-EW | EM | +0.000 (0.98) / −0.000 (1.00) | +0.002 (0.24) / +0.002 (0.35) | −0.15 / −0.22 | not supported |
| VTW-EW | Combined | +0.007 (0.46) / +0.006 (0.50) | +0.004 (0.22) / +0.004 (0.28) | −0.01 / −0.06 | not supported |
| VIX-D | G10 | −0.002 (0.64) / −0.003 (0.50) | +0.004 (0.38) / +0.003 (0.46) | −0.21 / −0.24 | not supported |
| VIX-D | EM | −0.002 (0.18) / −0.003 (0.17) | +0.001 (0.78) / +0.001 (0.92) | −0.15 / −0.20 | not supported |
| VIX-D | Combined | **−0.006 (0.034) / −0.007 (0.012)** | −0.007 (0.12) / −0.008 (0.11) | −0.20 / −0.25 | not supported (worse tail) |
| SL-1.0 | G10 | +0.003 (0.78) / +0.002 (0.80) | +0.006 (0.38) / +0.006 (0.46) | −0.08 / −0.10 | not supported |
| SL-1.0 | EM | **+0.005 (0.005) / +0.004 (0.020)** | +0.007 (0.10) / +0.006 (0.11) | +0.00 / −0.04 | not supported |
| SL-1.0 | Combined | +0.005 (0.090) / +0.004 (0.17) | +0.003 (0.37) / +0.002 (0.46) | −0.01 / −0.04 | not supported |

**Family summaries.**
- `H7-ES-U`: 2 tests at $q \le 0.05$ under both cost models: SL-1.0 EM, positive, and VIX-D Combined, negative.
- `H7-ES-V`: none at $q \le 0.10$ (minimum $q$ 0.104 / 0.105), although 11 and 10 of 12 estimates are positive.
- `H7-SR-U`, `H7-SR-V`: no test at $q \le 0.05$. Against the unscaled baseline 10 and 11 of 12 Sharpe differences are negative (median −0.06 and −0.08). Three are at $q \le 0.10$ under D2.2, all negative (VTW-63 EM, VTW-EW EM, VIX-D Combined).
- `H7-SL-ES` (9 tests): 3 / 2 at $q \le 0.05$, all positive (SL-0.5 EM, SL-1.0 EM, SL-0.5 Combined under D2.1 0.5x).
- `H7-SL-SR`: none below $p$ = 0.05.

**The closest case is SL-1.0 EM.** It passes against the unscaled baseline under both cost models, and its validation ES95 point estimates agree (+0.008, +0.007). It fails against the vol-targeted baseline ($q$ = 0.104 and 0.105), and its D2.2 Sharpe point estimate is below the unscaled baseline's (−0.042).

**Validation (36 months, point estimates).**
- ES95 improves against the unscaled baseline for 10 of 12 variants, and against the vol-targeted baseline for all 12, by at most +0.015.
- SL-1.0 is ahead of the unscaled baseline in Sharpe in every universe (D2.1 0.5x: G10 0.09 vs −0.06, EM 0.09 vs −0.01, Combined 0.21 vs 0.09), mostly from 2020-03.

### 3.2 Sharpe ratios (native, own months, discovery)

Order: unscaled / vol-targeted / VTW-63 / VTW-EW / VIX-D / SL-1.0.

| Universe | D2.1 0.5x | D2.2 1x |
|---|---|---|
| G10 | −0.01 / −0.11 / −0.08 / −0.01 / 0.08 / −0.12 | 0.13 / 0.02 / 0.05 / 0.13 / 0.23 / −0.00 |
| EM | 0.11 / −0.06 / −0.10 / −0.07 / −0.21 / 0.09 | 0.25 / 0.05 / −0.01 / 0.01 / −0.08 / 0.19 |
| Combined | 0.18 / 0.18 / 0.14 / 0.14 / 0.02 / 0.15 | 0.31 / 0.30 / 0.25 / 0.23 / 0.13 / 0.25 |

VIX-D starts with the return dated 2009-01-30 (z24 exists from 2008-12-31), so its own months skip the GFC. On identical months it is below the unscaled baseline in every universe (−0.15 to −0.21).

### 3.3 The 2×2 table (D6.3; discovery, 134 common months, D2.1 0.5x)

| Universe | Sharpe: monthly 63d / monthly EWMA / weekly 63d / weekly EWMA | Matched ES95: same order | Turnover a year: same order |
|---|---|---|---|
| G10 | −0.11 / −0.01 / −0.08 / −0.01 | −0.065 / −0.062 / −0.061 / −0.054 | 5.7 / 7.1 / 7.2 / 12.3 |
| EM | −0.06 / −0.07 / −0.10 / −0.07 | −0.045 / −0.046 / −0.045 / −0.042 | 10.5 / 11.4 / 13.0 / 17.2 |
| Combined | 0.18 / 0.19 / 0.14 / 0.14 | −0.041 / −0.038 / −0.041 / −0.036 | 8.0 / 9.4 / 10.1 / 14.9 |

**Reading.**
- Weekly re-estimation does not raise the Sharpe ratio.
- (corrected in Stage 6b, D6.18) Only the corner where both the estimator and the frequency are fast (weekly EWMA) improves matched ES95 consistently: it has the least negative value in all 6 universe × period cells, under both cost models. Neither speed-up alone is consistent. Improvements against the monthly 63-day cell, discovery, D2.1 0.5x (G10 / EM / Combined): estimator only +0.33 / −0.12 / +0.33 pp, frequency only +0.37 / +0.02 / +0.04 pp, both +1.05 / +0.24 / +0.47 pp (D6.15 quotes +0.38 and +1.06 for G10, from the base cell rounded to −0.065). The effect is small and not significant against the vol-targeted baseline.
- The frequency reference test (VTW-EW against VTM-EW) is significant only in G10: ES95 +0.007, $p$ = 0.012 and 0.010; Sharpe unchanged ($p$ > 0.8). (corrected in Stage 6b, D6.18) This is the one significant reference test, and it is a frequency effect given EWMA.
- Weekly EWMA roughly doubles turnover; its intra-month D2.2 cost is 0.25% (G10), 0.56% (EM) and 0.43% (Combined) a year.

### 3.4 The value of one day of lag (Step 8; `-SC` minus tradable, diagnostic, not tradable)

- **Discovery:** Sharpe differences between −0.04 and +0.05; matched ES95 differences within ±0.003. For the vol-targeting rules, same-close execution is slightly *worse* in discovery.
- **Validation:** from −0.09 (VIX-D Combined, D2.2) to +0.12 (SL-1.0 Combined, D2.2).
- **Tests:** against their tradable versions, only six reference rows have $p < 0.05$, each at most 0.002 in ES95 or 0.03 in Sharpe.

**Reading:** the $d+1$ lag is not why the rules fail.

### 3.5 Trigger and trading statistics (Step 13, discovery)

| Rule | Decisions a year | Days at reduced scale | False cuts | Baseline daily return on reduced days vs other days |
|---|---|---|---|---|
| VTW-63, VTW-EW | about 44 (266 to 713 currency trades a year) | n/a | n/a | n/a |
| VIX-D | 5.3 (25 cuts) | 7.5% to 7.7% | 75% | +16.7 / +15.1 / +20.9 bp vs +0.3 to +0.9 bp (G10 / EM / Combined) |
| SL-1.0 | 1.9 to 2.7 (21 to 30 cuts) | 8.8% to 10.7% | 53% to 62% | +5.7 / −0.1 / +0.6 bp vs −0.1 / +1.3 / +1.2 bp |

- **VIX-D's half-size days are the baseline's best days.** A VIX close more than one 5-year standard deviation above its mean is, on average, followed within days by a carry rebound.
- **In validation** the pattern weakens for VIX-D (32% of days reduced, 56% false; −4.0 to +3.7 bp on reduced days). For SL-1.0 it reverses: −7.7 to −9.5 bp on reduced days against +1.6 to +2.0 bp otherwise, which is 2020-03.
- **Delays.** Delayed currency trades (local holidays) are 99 to 117 per Rule A variant in EM and Combined, with a median delay of one weekday.
- **D6.9 screen.** It replaces 218 of 92,803 executed trade spreads (0.24%) at 101 currency-days. The effect on tradable variants is at most 2.0 bp a year at 1x (SL-1.0 EM, one COP spot quote of 224 bp on 2016-11-11). It is 28 to 29 bp a year only for the two non-tradable same-close vol-targeting variants in G10 in validation, mostly from 2020-03-13 quotes (NZD spot 241 bp, NOK 192 bp).

### 3.6 Crash months (D6.13; descriptive, discovery, 14 per universe)

| Rule | Mean net difference to its comparison baseline, D2.2 1x (hit rate) | After a negative month | Note |
|---|---|---|---|
| VTW-63 | G10 +0.35% (93%), EM −0.05% (50%), Combined −0.04% (50%) | G10 +0.48% | acts on the first Friday; small scale changes |
| VTW-EW | G10 +0.76% (71%), EM +0.01% (43%), Combined +0.00% (43%) | G10 +1.09% | |
| VIX-D | G10 −0.03% (20%), EM −0.10% (0%), Combined −0.39% (0%) | | changes the scale in only 3 / 1 / 3 of 10 / 11 / 9 crash months |
| SL-1.0 | G10 +0.15% (43%), EM +0.41% (71%), Combined +0.29% (43%) | +0.33% / +0.46% / +0.31% | 64% to 89% of the mean loss of the months in which it acts comes before its cut |

**Episodes (net D2.1 0.5x, matched to the unscaled baseline with the discovery $\lambda$):**
- **GFC:** SL-1.0 G10 −19.4% vs −23.4% unscaled, EM −4.2% vs −6.0%, Combined −9.7% vs −11.9%. VTW-EW is best in G10 (−14.1%) and Combined (−7.8%).
- **COVID 2020-03:** VIX-D −3.7 / −3.9 / −3.3% and SL-1.0 −5.7 / −5.3 / −4.8%, against −7.1 / −7.7 / −6.5% unscaled. The Stage 4 month-end trigger does as well as VIX-D (−3.9 / −4.0 / −3.4%).
- **2011-08 and 2015-08:** VIX-D loses more than the baseline in all three universes (whipsaw). SL-1.0 loses more in 2011-08 in all three and in 2015-08 in G10 and EM.
- **SNB 2015-01:** no rule moves before the jump (the known limit). The SL-1.0 G10 cut was executed on 2015-01-16.

## 4. The gate statement (outline Stage 6)

- **"Trigger timing verified (no same-day execution)": done** (sanity check 4).
  - Synthetic test: a decision at $d^*$ = 2016-06-13 changes the in-force scale from $d^*+2$ under the tradable convention and from $d^*+1$ under same close.
  - Real-data test: VIX raised to $z$ = 2 on one day leaves every scale and daily return unchanged through the next day.
  - All 46,564 tradable currency trades execute strictly after their signal day and before their month-end.
- **"Theo can explain whether the improvement, if any, survives costs and why": deferred to the end-of-project review (D1.16).** The material is in notebook 11:
  - Steps 10 and 11: native and matched metrics, and the tests under both cost models;
  - Step 5: the 2×2 table with intra-month cost and turnover;
  - Step 8: the lag diagnostic;
  - Step 13: false triggers and the screen;
  - Step 14: crash months and episodes;
  - methods notes: "The intra-month cost extension of D2.1 and D2.2, and why D2.2 decides for H7".

**Answer to Question C. Not supported.** Of the two causes recorded in advance (D6.1):
- **Mainly (a), the signals are late or mistimed even within the month:**
  - the stop-loss acts only after most of a crash month's loss;
  - the fastest crashes (2015-01, 2015-08) are one- or two-day jumps;
  - the VIX trigger cuts just before rebounds;
  - Rule A acts early but changes the scale by only a few percent.
- **Not mainly (b), costs:**
  - D2.1 at 0.5x and D2.2 at 1x agree on every verdict;
  - the rules are not ahead before costs either (gross discovery Sharpe at or below the unscaled baseline's, except VTW-EW G10 and VIX-D G10 on fewer months);
  - D2.2 widens the gap for the high-turnover rules by 0.02 to 0.07 in Sharpe.
- **Low power** (D6.1 prior) adds to this: the largest tail effects are 0.5 to 1 percentage point of monthly ES95.

**How this fits the earlier stages.**
- Carry's premium is weak net of costs (Stages 1 and 2), and its returns are not predictable (Stage 3).
- Volatility is predictable, but crashes are not, and monthly scaling, ranking and triggers do not help (Stage 4).
- Momentum blends do not diversify the crashes, and LASSO does not rescue the forecasts (Stage 5).
- Reacting inside the month does not change that (Stage 6). The one hint is the stop-loss in EM, which is significant against the unscaled baseline only.

## 5. Status of [P6.1] to [P6.19]

| Item | Status |
|---|---|
| [P6.1] notebook 08 `STAGE_ORDER` | applied; byte-identical rerun (`c8577de`) |
| [P6.2] notebook 09 row order | applied; byte-identical rerun (`83d7d51`). Its check 10 also had to be made stage-aware (it assumed `S5-` rows are last), beyond the literal text; flagged in Section 6 |
| [P6.3] `__v2_20261222` copies | applied before the first write; registered. `variant_log.csv` had no earlier copy, so its `__v2` is its first |
| [P6.4], [P6.5] timing engine | applied as written; exit-day trades interpreted (Section 6) |
| [P6.6] returns and costs | applied as written; reproduces every monthly rule exactly (check 3) |
| [P6.7] spread screen | applied as written; 101 hits reported |
| [P6.8] daily VIX z, month-to-date return | applied; reproduces `vix_z24` exactly (check 5) |
| [P6.9] weekly decisions | applied; Fridays of the weekday grid with $t < w < t+1$ |
| [P6.10] variant IDs | applied as written; mechanism notes verbatim |
| [P6.11] metrics | applied; common sample from 2009-01-30 |
| [P6.12] tests and families | applied; family sizes 12 and 9 |
| [P6.13] verdicts | applied; 12 rows, no Sharpe verdict rows |
| [P6.14] trigger statistics | applied |
| [P6.15] crash months and episodes | applied; summaries on discovery crash months (Section 6) |
| [P6.16] outputs | applied |
| [P6.17] sanity checks | 13 of 13 pass |
| [P6.18] docs | applied (`0bf7b0a`) |
| [P6.19] this summary | this commit |

## 6. Issues, interpretations and conflicts (each the most conservative option I could find)

1. **`VTM-EW` reproduction is discovery-only.** S1-037 to S1-039 were a Stage 1 discovery exploration: `vol_forecasts.csv` (`ewma094_cap2`) stops at formation 2018-05-31, and `stage1_variant_metrics.csv` covers discovery. Check 3 therefore reproduces them on 134 discovery months. Their validation months, and the validation month-start scales of `VTW-EW`, are computed for the first time here, with the same code (`B.vol_forecasts(..., method="ewma")`).
2. **Notebook 09's check 10 changed with [P6.2].** The check assumed that the `S5-` rows end the shared files. Once Stage 6 rows exist this would fail, so it now checks the Stage 5 rows in their stage block. The outputs are unchanged.
3. **Exit-day trades.** [P6.5] says a currency closed by a D1.7 exit "makes no trade after its exit day". I allowed a trade *on* the exit day (literal reading). No such trade affects any month materially: exits are 9 currency-months in the whole sample.
4. **Turnover** ignores the D1.7 exit zeroing, as `backtest.turnover` does in Stages 1 to 5, so the numbers are comparable across stages.
5. **Crash-month summaries** (`daily_rm_crash_summary.csv`) use the discovery crash months only. The month table also lists the episode months, including 2020-03 in validation.
6. **SL-1.0 rows in `H7-SL-SR` and `H7-SL-ES`** carry `sample` = `own (grid cell)`, so that `claim_verdict`, which reads `sample` = `own`, does not see them twice. Their numbers are identical to the `H7-*-U` rows.
7. **Weekly signal days.** D6.3 says "the last weekday of each calendar week"; [P6.9] says Fridays. In a Monday-to-Friday calendar these coincide. On a Friday that is a market holiday, the forecast uses rows up to that Friday, and trades follow the observed-price rule.
8. **Trades on market holidays.** A currency trades on any weekday on which its price is observed, including some market holidays (for example 2016-01-01), where composite spreads can be extreme. The D6.9 screen catches the extreme cases. They matter only for the same-close diagnostics.
9. **D3.2 for the stop-loss signal.** Rule C uses the clean daily returns (D6.7). The D1.6 forecast $\hat\sigma_t$ in its threshold uses the uncorrected returns, exactly as in Stage 1.
10. **DSR** not computed (D6.12).
11. **No conflict** with `CLAUDE.md` or a LOCKED decision was found.

## 7. Variant and test counts

- **Variants:** 30 new (S6-001 to S6-030). By origin and mechanism: 12 pre-registered ex-ante, 6 grid ex-ante, 12 pre-registered `none` (`-SC` diagnostics).
  - Running total 287: S1 50, S4 192, S5 15, S6 30.
  - By origin and mechanism over all stages: pre-registered ex-ante 84, pre-registered `none` 36, grid ex-ante 150, grid `none` 14, grid ex-post 3.
- **Tests:** 1,269 new rows in `strategy_tests.csv` (675 bootstrapped). Per scenario (`d21_0.5x`, `d22_1x`; `d21_1x` as information):

  | Family | Tests per scenario |
  |---|---|
  | H7-SR-U | 12 |
  | H7-SR-V | 12 |
  | H7-ES-U | 12 |
  | H7-ES-V | 12 |
  | H7-SL-SR | 9 |
  | H7-SL-ES | 9 |
  | `none` | 159 |
  | `validation (descriptive)` | 198 |

  `none` holds the matched-vol MDD rows and the reference rows.

## 8. Proposed decision-log text (PROPOSED, for Theo to edit)

Superseded by D6.15 to D6.18 as committed in `docs/decision_log.md`.

#### D6.15 Stage 6 results (PROPOSED)
- **H7 is not supported:** 0 of 12 verdicts (`strategy_verdicts.csv`, S6-001 to S6-012).
- **Only two ES tests pass BH $q \le 0.05$ under both cost models**, both against the unscaled baseline:
  - SL-1.0 EM: ES95 +0.0050 / +0.0043, $q$ = 0.005 / 0.020; validation agrees. It fails against the vol-targeted baseline ($q$ = 0.104 / 0.105) and on the D2.2 Sharpe point estimate (−0.04).
  - VIX-D Combined, in the wrong direction: −0.0058 / −0.0067, $q$ = 0.034 / 0.012.
- **No Sharpe test passes.** Most Sharpe differences are negative.
- **Rule A (2×2):** weekly re-estimation lowers matched ES95 slightly, but only when the estimator and the frequency are both fast: the weekly EWMA corner improves in all 6 universe × period cells, neither speed-up alone is consistent, and the one significant reference test (VTW-EW against VTM-EW, G10) is a frequency effect given EWMA (corrected in Stage 6b, D6.18). It does not raise Sharpe and roughly doubles turnover.
- **Rule B is worse daily than at month-ends:** against S4-027, Sharpe −0.12 ($p$ = 0.032) and ES95 −0.004 ($p$ = 0.022). 75% of its discovery cuts are false, and the baseline earns +15 to +21 bp a day on its half-size days.
- **One day of lag** changes discovery Sharpe by −0.04 to +0.05 and ES95 by at most ±0.003.

#### D6.16 Reading of Question C (PROPOSED)
- The null is mainly cause (a) of D6.1: the signals are late or mistimed within the month.
  - The stop-loss acts after 64% to 89% of the crash-month loss.
  - The fastest crashes are one- or two-day jumps.
  - VIX spikes are followed by rebounds.
  - Weekly vol targeting acts early but changes exposure by only a few percent.
- It is not mainly cause (b): the two decision cost models agree on every verdict, and the rules are not ahead before costs either.
- Low power adds to this (effects of 0.5 to 1 percentage point of monthly ES95).
- Intra-month risk control is not shown to be a channel distinct from monthly scaling.

#### D6.17 Interpretations applied in Stage 6 (PROPOSED)
- The VTM-EW reproduction is discovery-only, and its validation is computed fresh (Section 6, item 1).
- Exit-day trades are allowed; turnover ignores exit zeroing; crash summaries use discovery crash months; the SL-1.0 grid-family rows carry `own (grid cell)`.
- Notebook 09's check 10 was made stage-aware as part of D6.14.

#### D6.18 Possible Stage 7 candidates (PROPOSED; not a freeze, D4.14)
- **SL-1.0 EM (S6-011):** pre-registered, ex-ante mechanism, the only Stage 6 tail result significant against one baseline under both cost models, and validation agrees. Specification frozen as is.
- **VTW-EW (S6-004 to S6-006)**, if Stage 7 wants one vol-targeting variant beyond D1.6: the best matched ES95 in the 2×2 table in every universe and period, but no significant test against the vol-targeted baseline.
- **Not candidates:**
  - VIX-D, which is worse than its monthly version;
  - the `-SC` diagnostics, which are not tradable;
  - the SL grid cells, which are discovery-only grid.

## 9. Items for Theo's judgment

1. **SL-1.0 EM as a Stage 7 candidate.** Recommendation: include it in the Stage 7 primary or secondary set as a pre-registered, single-variant test (EM only, $c = 1$, scale 0.5). Stage 7 should state in advance that it passed against only one of the two baselines in discovery.
2. **The VIX-rebound pattern** (Step 13: half-size days earn +15 to +21 bp a day in discovery). It is a descriptive finding about carry and VIX at daily frequency, found after the fact. Recommendation: record it as a finding, not as a new rule. A "buy after a VIX spike" rule would be ex post (D5.15) and would need a mechanism written in advance.
3. **The VTM-EW validation months** are computed for the first time in Stage 6 (Section 6, item 1). Recommendation: accept them as the reference; the code is the Stage 1 code.
4. **Trades on market holidays** with observed prices (Section 6, item 8). Recommendation: keep the observed-price rule, since the D6.9 screen handles the extreme quotes and the effect on tradable variants is at most 2 bp a year. Alternatively, Stage 7 could skip trading on the `holidays`-package holidays of each currency, which would be a new rule.
5. **The G10 composite quote break** (D2.9) still applies to every G10 result, and the caveat column is kept in `strategy_verdicts.csv`.

Stage 7 has not been started.
