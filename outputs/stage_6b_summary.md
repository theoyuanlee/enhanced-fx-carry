# Stage 6b summary: text corrections and the daily versions of the other four Stage 4 triggers

Stage 6b revises Stage 6 under D6.18 and D6.19 (LOCKED, committed in `d7aa8bf`). It does three things:
- **(a)** corrects the reading of the Rule A 2×2 table and one docstring; no number changes;
- **(b)** adds the four other Stage 4 month-end triggers, checked daily: `FXV-D`, `EMBI-D`, `FCI-D`, `MDD-D` in G10, EM and Combined. These are 12 exploratory variants, S6-031 to S6-042, in their own families `H7X-...`;
- **(c)** adds a descriptive table of trigger cuts by calendar year.

`outputs/stage_6_summary.md` stays as the Stage 6 record. It changed only where [P6.21] asks, and those changes are marked "(corrected in Stage 6b, D6.18)". **The H7 answer of D6.15 does not change.** Nothing after 2021-06-30 was loaded, computed or saved.

## 1. What was done

| Commit | Content |
|---|---|
| `6b9f0db` | Text corrections. [P6.20]: the `signals.vix_daily_z` docstring (timing sentence, use for any daily level feature with a month-end z24; no code change). [P6.21]: the 2×2 reading in `stage_6_summary.md` Section 3.3 and the D6.15 draft; Section 8 marked "Superseded by D6.15 to D6.18 as committed in `docs/decision_log.md`." |
| `7e7c870` | `src/`, append only: `signals.daily_drawdown(series, window=252, min_obs=200)` ([P6.22]) |
| `907b993` | Notebook 11, rerun in full. New Step 6b (the four daily triggers, with a worked example), and Steps 9 to 17 extended to the new variants. Also the [P6.21] markdown corrections (Step 5 result, closing summary), the new table `daily_rm_cuts_by_year.csv`, the new figure `11_daily_triggers_extension.png`, and rows appended to nine Stage 6 tables and the three shared tables. Copies: `__v1_20261222` (nine Stage 6 tables) and `__v3_20261222` (shared tables). |
| `b4f8c22` | Docs: data dictionary Section 14, artifact registry, README |
| this commit | This summary |

`docs/methods_notes.md` and the README were checked for the old 2×2 claim. The methods entry says only that "a faster response can come from the estimator, from the frequency, or from both", which is neutral and was left unchanged. The README did not contain the claim. No new method was used, so no methods entry was added.

## 2. Regression checks

Notebook 11 ran in full: **19 of 19 sanity checks pass** (13 kept from Stage 6, 6 new, [P6.29]).

| Check | Result |
|---|---|
| 1 Evaluation period | no date after 2021-06-30 in any input, return, scale, trade, decision or table, including the Stage 6b rows |
| 2 Baselines | rebuilt baselines reproduce `net_returns_monthly.csv` (≤ 1e-12) |
| 3 Engine reproduces the monthly rules | unchanged from Stage 6 |
| 4 Timing (gate item) | unchanged from Stage 6. Synthetic and real-data cases pass; every executed trade has `execution_date` > `signal_date` |
| 10 Spread screen | extended: 3 Stage 6b hits, 3 of 4,485 Stage 6b currency trades (see Section 6) |
| 12 BH and families | H7 families unchanged: 12 and 9 per decision scenario |
| 13 Shared tables | expected counts updated: `variant_log.csv` 299 rows, S6-001 to S6-042. After notebook 11 wrote, notebooks 08 and 09 were rerun alone: all 192 tables and figures byte-identical |
| **14** Stage 6 content unchanged | every row of S6-001 to S6-030, the baselines and the references is byte-identical in every Stage 6 table, compared with its `__v1` copy (equal to commit 2907804). The five Stage 6 figures, `daily_rm_vt_2x2.csv` and `daily_rm_lag_diagnostic.csv` are byte-identical. The `H7-` rows are byte-identical: 198 in `strategy_tests.csv`, 12 in `strategy_verdicts.csv`. `git diff --numstat` shows 0 deleted lines in every table |
| **15** S4 counterparts | with no intra-month decision, the engine and the S4 start scales reproduce S4-029 to S4-031, S4-033 to S4-035, S4-037 to S4-039 and S4-041 to S4-043 (gross and all three scenarios; maximum gap 1.0e-16; 1,593 months with an identity gap of 0) |
| **16** Window moments | for each of the four features, $m_t$ and $sd_t$ reproduce its `_z24` at every $t$ (all gaps 0). For MDD-D the daily drawdown equals the month-end raw feature at all 165 month-ends; none uses an earlier day |
| **17** Timing of the new variants | all 4,485 executed trades have `execution_date` > `signal_date` and < the month-end; target scales are in {0.5, 1} |
| **18** H7X families | 12 tests per family and decision scenario; one family's $q$ recomputed independently matches; no Stage 6b row is in an H7 family |
| **19** Variant log | 299 rows; other stages' rows byte-identical; notebooks 08 and 09 rerun alone leave the shared files byte-identical |

Check 18 failed once during development: a comparison bug in the check, not in the results. The first version compared all H7-family rows over three scenarios with a set that covers the two decision scenarios only. The check now tests what [P6.29] asks: family sizes, the $q$ recomputation, and that no Stage 6b row is in an H7 family. The substance was verified by hand from the CSV before the fix.

## 3. Results of the four daily triggers (S6-031 to S6-042)

All four start at the month-end scale of their Stage 4 counterpart, so they cover the same months as that counterpart:
- FXV-D, EMBI-D and FCI-D: from the return dated 2009-01-30, 114 discovery months;
- MDD-D: from 2009-10, 105 discovery months.

### 3.1 Verdicts (exploratory, `hypothesis` = `H7X`)

**0 of 12 supported.** No family has a test at $q \le 0.05$ in the favourable direction, under either decision scenario.

| Family (12 tests per scenario) | D2.1 0.5x: favourable / median / min $q$ | D2.2 1x: favourable / median / min $q$ |
|---|---|---|
| H7X-SR-U (ΔSharpe vs unscaled) | 0 of 12 / −0.108 / 0.26 | 0 of 12 / −0.135 / 0.21 |
| H7X-SR-V (ΔSharpe vs vol-targeted) | 4 of 12 / −0.021 / 0.55 | 4 of 12 / −0.020 / 0.44 |
| H7X-ES-U (ΔES95 matched vs unscaled) | 1 of 12 / −0.0021 / 0.079 | 0 of 12 / −0.0022 / 0.055 |
| H7X-ES-V (ΔES95 matched vs vol-targeted) | 8 of 12 / +0.0011 / 0.61 | 8 of 12 / +0.0012 / 0.62 |

ΔES95 > 0 means a smaller loss tail than the baseline at matched volatility.

Against the unscaled baseline the matched tail is **worse** in 11 of 12 (D2.1) and 12 of 12 (D2.2) cells. Two cells come close to significance, both in the unfavourable direction:
- FXV-D EM: −0.0018 / −0.0020, $q$ 0.079 / 0.073;
- EMBI-D EM: −0.0030 / −0.0032, $q$ 0.079 / 0.055.

### 3.2 Native Sharpe ratios (own months), daily against the Stage 4 month-end version

| Variant | Disc. D2.1 0.5x: daily (S4) | Disc. D2.2 1x: daily (S4) | Val. D2.1 0.5x: daily (S4) | Val. D2.2 1x: daily (S4) | Turnover a year, daily |
|---|---|---|---|---|---|
| FXV-D G10 | 0.15 (0.22) | 0.31 (0.38) | −0.06 (−0.14) | 0.17 (0.10) | 4.7 |
| FXV-D EM | −0.20 (−0.13) | −0.05 (0.03) | 0.11 (0.01) | 0.34 (0.23) | 8.8 |
| FXV-D Combined | 0.12 (0.16) | 0.24 (0.30) | 0.18 (0.10) | 0.42 (0.34) | 6.9 |
| EMBI-D G10 | 0.24 (0.29) | 0.38 (0.45) | −0.18 (−0.21) | 0.06 (0.03) | 5.2 |
| EMBI-D EM | −0.17 (−0.09) | −0.02 (0.07) | 0.06 (−0.01) | 0.27 (0.19) | 9.0 |
| EMBI-D Combined | 0.12 (0.21) | 0.25 (0.35) | 0.13 (0.06) | 0.35 (0.27) | 7.3 |
| FCI-D G10 | 0.17 (0.24) | 0.32 (0.41) | 0.01 (−0.12) | 0.25 (0.11) | 4.7 |
| FCI-D EM | −0.17 (−0.09) | −0.02 (0.08) | 0.05 (0.10) | 0.24 (0.31) | 8.8 |
| FCI-D Combined | 0.09 (0.20) | 0.21 (0.33) | 0.18 (0.16) | 0.39 (0.39) | 6.9 |
| MDD-D G10 | −0.02 (0.00) | 0.13 (0.17) | −0.19 (−0.10) | 0.05 (0.14) | 5.3 |
| MDD-D EM | −0.42 (−0.35) | −0.28 (−0.18) | −0.09 (0.05) | 0.09 (0.27) | 9.4 |
| MDD-D Combined | −0.04 (0.02) | 0.08 (0.16) | −0.01 (0.12) | 0.19 (0.34) | 7.4 |

Reading the table:
- **Discovery:** the daily version is below its month-end version in all 12 cells, by 0.02 to 0.11.
- **Validation (descriptive, 36 months):** the daily version is above in 8 of 12 cells. The 4 below are MDD-D in all three universes and FCI-D EM.
- **Turnover** is 4.7 to 9.4 a year, against 2.6 to 7.1 for the Stage 4 versions. The intra-month D2.2 cost is 0.14% to 0.26% a year.

FXV-D and FCI-D have the same turnover by coincidence, not by a bug. Turnover moves in steps of 0.5 per currency leg (FXV: 22 intra-month and 5 month-end steps; FCI: 20 and 7). VIX-D and its `-SC` diagnostic match in Stage 6 for the same reason.

### 3.3 Against the Stage 4 versions (reference rows, family `none`, discovery, bootstrapped)

- **ΔSharpe (daily minus month-end):** negative in all 12 cells, −0.025 to −0.124. $p$ ranges from 0.05 to 0.45; the lowest is FCI-D EM, 0.053 (D2.1) / 0.047 (D2.2).
- **Matched ΔES95:** −0.004 to +0.0001; the lowest $p$ is 0.066 (FCI-D Combined, worse).
- **Matched ΔMDD:** negative (deeper drawdown) in all 12 cells under D2.1 and in 11 of 12 under D2.2; the smallest $p$ is 0.16 (EMBI-D G10).

So checking the four triggers daily does not improve on checking them at month-end. It costs Sharpe in every discovery cell, as it did for VIX (D6.15).

### 3.4 Trigger statistics (Step 13)

| Trigger | Days at half size, disc. / val. | Cuts per universe, disc. / val. | False-trigger share, discovery | False-trigger share, validation |
|---|---|---|---|---|
| FXV-D | 4.9% / 2.4% | 11 / 2 | 64% to 82% | 0% |
| EMBI-D | 16.5% / 11.8% | 13 / 5 | 62% to 69% | 20% to 60% |
| FCI-D | 4.6% / 13.9% | 11 / 10 | 91% to 100% | 30% to 70% |
| MDD-D | 6.0% / 19.8% | 14 / 7 | 64% to 86% | 43% to 71% |

- **The rebound pattern of Rule B repeats** in discovery. The unscaled baseline earns +2.4 to +24.2 bp a day on the half-size days, against −0.3 to +1.3 bp on the other days. The triggers cut ahead of the baseline's best days.
- **Validation is different.** On the half-size days the baseline earns −43.5 to −0.1 bp a day (+2.1 bp for FCI-D EM), and the false-trigger shares are lower. This rests on 2 to 10 cuts per universe, so it is descriptive only.
- **Missing data.** The FX vol series misses 22 discovery days. Those days give no new decision.

**Cuts by calendar year of the signal day** (`daily_rm_cuts_by_year.csv`, non-void cuts, summed over the three universes):

| Year | FXV-D | EMBI-D | FCI-D | MDD-D | VIX-D |
|---|---|---|---|---|---|
| 2009 | 0 | 0 | 6 | 0 | 3 |
| 2010 | 3 | 0 | 0 | 0 | 6 |
| 2011 | 3 | 3 | 0 | 0 | 21 |
| 2014 | 0 | 6 | 0 | 0 | 3 |
| 2015 | 0 | 12 | 3 | 9 | 12 |
| 2016 | 18 | 18 | 15 | 15 | 18 |
| 2017 | 9 | 0 | 0 | 0 | 0 |
| 2018 | 0 | 9 | 18 | 27 | 24 |
| 2019 | 0 | 0 | 9 | 0 | 39 |
| 2020 | 6 | 6 | 12 | 12 | 9 |
| 2021 | 0 | 0 | 0 | 0 | 12 |

The cuts cluster in 2016 (5 to 6 per universe for every trigger) and 2018 (FCI-D 6, MDD-D 9 per universe). VIX-D cuts most often in 2019. Years without a cut for any of these triggers are left out above; the CSV has every year.

### 3.5 Crash months and episodes (descriptive; comparison: the unscaled baseline)

- **Crash months.** In the 9 to 11 discovery crash months they cover, the four triggers change the position in 0 to 2.
- **2015-08.** MDD-D and FCI-D cut at the closes of 2015-08-24 and 2015-08-25, at or after the close of the worst day. That month they lose 1.1 to 1.5 pp more than the baseline. Matched, in Combined: −4.3% / −4.5% against −3.0%.
- **COVID, 2020-02 to 2020-04 (matched, D2.1 0.5x).** FCI-D and MDD-D roughly halve the loss:
  - G10: −3.7% / −3.9% against the baseline's −7.1%;
  - Combined: −3.2% / −3.8% against −6.5%.

  FXV-D and EMBI-D reduce it less. This is the same pattern as VIX-D in Stage 6: daily triggers help in slow, persistent episodes and react too late in fast ones.

### 3.6 Worked example (Step 6b; MDD-D Combined, month formed 2015-07-31)

1. **Signal.** On signal day 2015-08-21, MSCI World closes at $X_d$ = 1650.96. Its 252-weekday high is 1810.84 (2015-05-21), so $x_d = \log(1650.96/1810.84) = -0.09243$.
2. **Score.** The window moments at $t$ = 2015-07-31 are $m_t = -0.04224$ and $sd_t = 0.04973$. So $z_d = (-0.09243 + 0.04224)/0.04973 = -1.009 < -1$: the target becomes 0.5.
3. **Execution.** The cut executes at the close of 2015-08-24 and first affects the return dated 2015-08-25.
4. **Re-entry.** A re-entry decided on 2015-08-28 would execute on 2015-08-31, the month-end, so it is void: the month-end rebalance supersedes it.

The engine's decision list matches this hand calculation.

## 4. Status of [P6.20] to [P6.29]

| Item | Status |
|---|---|
| [P6.20] Docstring | applied as written, plus the sentence on any daily level feature |
| [P6.21] 2×2 reading | applied in notebook 11 (Step 5 result, closing summary) and `stage_6_summary.md` (Section 3.3, the D6.15 draft, the Section 8 header line). Methods notes and README checked; no change needed. See Section 6 on rounding |
| [P6.22] Daily features | applied; `signals.daily_drawdown` appended; `vix_daily_z` reused with each feature's month-end raw series |
| [P6.23] Rules | applied; start scales from `strategy_scales.csv`; `next_close`, D6.9 screen, no same-close diagnostics |
| [P6.24] Variants | applied: IDs, order, tag `[H7X-trigger]`, `rule` = `B2`, `origin` = `grid`, `mechanism` = `ex-ante`, mechanism note as written |
| [P6.25] Metrics, tests, verdicts | applied. The `common` sample keeps its Stage 6 start (2009-01-30). References labelled `s4_trigger (k=…)` |
| [P6.26] Descriptive tables | applied; rows appended after the Stage 6 rows in nine tables and the local panels. See Section 6 on the spread screen |
| [P6.27] Cuts by year | applied; one row per variant × period × calendar year with signal days, zeros included |
| [P6.28] Figure | applied; `11_daily_triggers_extension.png`; the five Stage 6 figures unchanged |
| [P6.29] Checks | checks 14 to 19 added; expected counts updated in checks 13 (299 rows, S6-001 to S6-042), 1 and 10 (new tables and keys), each stated in the check text |

Step 6b sits after Step 7, before the same-close diagnostics (Step 8). The variant registry and all later steps need the new variants, and the existing outputs stay byte-identical with this placement.

## 5. Variant and test counts

**Variants.** 12 new (S6-031 to S6-042), all `grid`, `ex-ante`.
- Running total **299**: S1 50, S4 192, S5 15, S6 42.
- By origin and mechanism over all stages: pre-registered ex-ante 84, pre-registered `none` 36, grid ex-ante 162, grid `none` 14, grid ex-post 3.

**Tests.** 648 new rows in `strategy_tests.csv`, 324 of them bootstrapped (4,905 in total). Per scenario (`d21_0.5x`, `d22_1x`; `d21_1x` as information, without $q$):

| Family | Tests per scenario |
|---|---|
| H7X-SR-U | 12 |
| H7X-SR-V | 12 |
| H7X-ES-U | 12 |
| H7X-ES-V | 12 |
| `none` (matched MDD; references against the Stage 4 counterparts) | 60 |
| `validation (descriptive)` | 108 |

## 6. Issues and interpretations (each the most conservative option I could find)

1. **Rounding in D6.15.** D6.15 quotes the G10 frequency-only and both-fast improvements as +0.38 and +1.06 pp. From `daily_rm_vt_2x2.csv` the exact values are +0.371 and +1.052, which round to +0.37 and +1.05. D6.15 rounded the base cell to −0.065 before subtracting. The corrected texts use the exact values with a short note. The decision log was not edited; Theo may want to align D6.15.
2. **Repeated spread-screen keys.** The 3 Stage 6b screen hits fall on days that are already Stage 6 hits:
   - CNH spot, 2018-03-02;
   - NOK and NZD spot, 2020-03-13. This hit is worth 23.27 bp a year to S6-031 at 1x.

   The existing rows had to stay byte-identical, so the Stage 6 rows' `variant_ids` were not extended. The same keys appear again with the Stage 6b IDs, and `daily_rm_spread_screen.csv` is no longer unique by (currency, component, execution day). This is documented in data dictionary Section 14.2.
3. **Check 18 fixed during development.** The fix is in the check, not the results (Section 2).
4. **Validation start of the four triggers.** Their validation months are computed here for the first time at daily frequency. The Stage 4 versions' validation numbers are unchanged.
5. **The crash-table baseline** for the new variants is the unscaled baseline, as for Rule B ([P6.26]).

## 7. Proposed decision-log text (PROPOSED, for Theo to edit)

> #### D6.20 Stage 6b results (PROPOSED)
>
> - **Text corrections (D6.18).** Applied in notebook 11 and `stage_6_summary.md`: only the weekly EWMA corner of the Rule A 2×2 improves matched ES95 consistently. Neither speed-up alone does. The one significant reference test (VTW-EW against VTM-EW, G10) is a frequency effect given EWMA. The exact G10 values are +0.37 (frequency only) and +1.05 pp (both), against +0.38 and +1.06 in D6.15, from rounding of the base cell. No number changed.
> - **The four daily triggers (D6.19), S6-031 to S6-042, exploratory (`H7X`).**
>   - 0 of 12 supported. Against the unscaled baseline the matched ES95 is worse in 11 of 12 (D2.1 0.5x) and 12 of 12 (D2.2 1x) cells. The median is −0.21 pp, the smallest $q$ 0.055, both unfavourable (EMBI-D EM, FXV-D EM). Against the vol-targeted baseline: 8 of 12 favourable, smallest $q$ 0.61.
>   - The ΔSharpe against the unscaled baseline is negative in all 12 cells (median −0.11 / −0.13).
>   - Against their Stage 4 month-end versions, the daily triggers lose Sharpe in all 12 discovery cells (−0.03 to −0.12; smallest $p$ 0.047, FCI-D EM under D2.2), and they do not improve the matched tail.
>   - Turnover rises from 2.6 to 7.1 a year to 4.7 to 9.4.
>   - The expectation recorded in advance (no improvement) holds.
> - **Descriptive.**
>   - Discovery false-trigger shares are 62% to 100%, and half-size days are the baseline's best days (+2.4 to +24.2 bp, against −0.3 to +1.3 bp), as for VIX-D.
>   - In validation the cuts precede losses more often, but they rest on 2 to 10 cuts per universe.
>   - Cuts cluster in 2016 and 2018.
>   - FCI-D and MDD-D roughly halve the matched COVID loss; in 2015-08 they cut after the worst day and add to the loss.
> - **H7.** The answer of D6.15 is unchanged. Checking the macro triggers daily does not help either. The value of a faster reaction in this project lies only in volatility targeting, and only weakly (weekly EWMA, D6.15).
> - **Stage 7 candidates (not a freeze, D4.14).** None of S6-031 to S6-042: all are worse than their month-end versions in discovery, and they were added after the Stage 6 results.
> - **Counts.** 12 variants (running total 299); 48 family tests per decision scenario in `H7X-SR-U`, `H7X-SR-V`, `H7X-ES-U`, `H7X-ES-V`.

## 8. Items for Theo's judgment

1. **D6.15 rounding** (Section 6, item 1). Recommendation: align D6.15 to +0.37 and +1.05, or add a one-line note, so the decision log matches the CSV.
2. **Spread-screen repeated keys** (Section 6, item 2). Recommendation: keep them as they are. The alternative, merging the IDs into the Stage 6 rows, would break the byte-identity rule for no change in any result.
3. **Stage 7.** Recommendation: carry none of the D6.19 triggers. The Stage 7 candidate list of D6.15 (SL-1.0 as a block; VTW-EW secondary) is unaffected.
4. **The validation pattern** of the daily triggers (cuts before losses, Section 3.4) rests on very few cuts and was seen after registration. Recommendation: record it as descriptive only. Any rule built on it would fall under D5.15.

Stage 6b is complete. Stage 7 has not been started.
