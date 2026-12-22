# Stage 5b summary: row ownership, a correction, the MOM1 timing diagnostic, REV12

Stage 5b is a small revision inside Stage 5, decided in D5.15 (items (a) to (d)). It changes no Stage 5 design or result. `outputs/stage_5_summary.md` stays as history, apart from the one correction in [P5.33]. The regression baseline is `HEAD` = `31e50df` at the start of Stage 5b. Nothing after 2021-06-30 was loaded, computed or plotted.

## 1. What was done

| Commit | Part | Content |
|---|---|---|
| `86695ba` | A [P5.27] | `stats.replace_own_rows` (append only). Notebook 08 now replaces only its `S4-` rows in `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv`, in place (earlier stages, then its rows, then later stages). Check 13 is rewritten and the notebook text updated. |
| `0055231` | B [P5.28] to [P5.31] | Notebook 09: Step 10b (MOM1 timing diagnostic, descriptive) and Step 10c (REV12, S5-013 to S5-015, metrics only), new checks 17 and 18, check 10 updated to 257 rows, and the header, Step 11, Step 12 and closing text updated. |
| `8193646` | C [P5.32] | Notebook 10: check 10 now compares the bytes of the three strategy tables before and after the run, instead of fixed row counts. |
| `2190fdf` | D [P5.33] | Docs: the `stage_5_summary.md` H7 correction, README, two methods-notes entries, data dictionary Section 13, artifact registry. |
| this commit | [P5.34] | This summary. |

## 2. Regression checks

- **Part A (notebook 08 rerun alone, with the Stage 5 rows present).**
  - Every notebook 08 output is byte-identical to `31e50df`. So are `strategy_tests.csv` (2,880 own rows replaced in place, 108 rows of other stages kept), `strategy_verdicts.csv` (80 + 12) and `variant_log.csv` (192 + 62). `git status` showed no change under `outputs/`.
  - Check 13 passes: the 50 `S1-` rows are unchanged; the 192 `S4-` IDs are unique and equal S4-001 to S4-192; every row of another stage is unchanged and in its original order. All 16 checks pass.
- **Part B (notebook 09 rerun).**
  - `momentum_returns_monthly.csv` gains 1,932 lines and `momentum_metrics.csv` 144, `variant_log.csv` 3 (directly after S5-012). All are pure appends at the end of the file: `git diff` shows zero deleted lines in each.
  - New file: `momentum_timing_diagnostic.csv`.
  - `strategy_tests.csv`, `strategy_verdicts.csv`, both figures and every other table are byte-identical.
  - 13 of 13 checks pass, including check 10 (Stage 4 rows equal the `__v1` copies; 242 earlier variant-log rows unchanged; S5-001 to S5-015 follow them; 257 rows), check 17 and check 18.
- **Part C (notebook 10 rerun, `OMP_NUM_THREADS=1`, about 22 minutes).** Every output of notebook 10 (tables, figures, its `test_log.csv` rows) is byte-identical to `31e50df`; only the notebook file changed. There was no nondeterminism from the parallel workers. 10 of 10 checks pass, including the new check 10: the three strategy tables are byte-identical before and after the run, and the 2,196 notebook 06 and 07 test-log rows are unchanged.

## 3. MOM1 timing diagnostic (notebook 09, Step 10b; descriptive, ex post)

$c_t$ is the net return (D2.1 at 0.5x) of the unscaled carry baseline realized at $t$. Months $t+1$ are split into `after_carry_up` ($c_t > 0$) and `after_carry_down` ($c_t \le 0$); no carry month has a net return of exactly zero. Correlations are of momentum's net return with carry's net return in the same month $t+1$. Means are in % a month.

**Table 1, discovery** (entries: up / down).

| Momentum | Universe | Months | corr(mom, carry) | Mean mom | Mean carry |
|---|---|---|---|---|---|
| MOM1 | G10 | 70 / 66 | +0.57 / −0.62 | +0.36 / −0.06 | +0.18 / −0.21 |
| MOM1 | EM | 76 / 60 | +0.34 / −0.68 | +0.02 / −0.24 | +0.02 / +0.11 |
| MOM1 | Combined | 69 / 67 | +0.21 / −0.65 | −0.05 / −0.35 | +0.09 / +0.11 |
| MOM12 | G10 | 63 / 62 | +0.04 / −0.14 | −0.39 / −0.20 | +0.13 / −0.15 |
| MOM12 | EM | 68 / 57 | +0.06 / −0.09 | −0.55 / −0.41 | −0.03 / +0.04 |
| MOM12 | Combined | 62 / 63 | +0.10 / −0.13 | −0.53 / −0.15 | +0.04 / +0.09 |

**Table 1, validation** (up / down).

| Momentum | Universe | Months | corr(mom, carry) | Mean mom | Mean carry |
|---|---|---|---|---|---|
| MOM1 | G10 | 18 / 18 | +0.69 / −0.81 | −0.36 / −0.69 | −0.35 / +0.27 |
| MOM1 | EM | 21 / 15 | −0.02 / −0.67 | −1.01 / −0.54 | −0.31 / +0.41 |
| MOM1 | Combined | 18 / 18 | −0.03 / −0.69 | −0.84 / −0.55 | −0.15 / +0.26 |
| MOM12 | G10 | 18 / 18 | −0.26 / −0.75 | −0.34 / −0.53 | −0.35 / +0.27 |
| MOM12 | EM | 21 / 15 | −0.41 / +0.12 | −0.77 / +0.40 | −0.31 / +0.41 |
| MOM12 | Combined | 18 / 18 | −0.42 / −0.26 | −0.28 / −0.29 | −0.15 / +0.26 |

**Table 2**: carry crash months (D3.19 lower 10%, D5.5) split by the previous carry month. Mean net return, % a month (D2.1 at 0.5x).

| Period | Universe | Split | Months | Carry | MOM1 | B1-MOM1 |
|---|---|---|---|---|---|---|
| discovery | G10 | after down | 10 | −5.16 | +3.49 | −0.77 |
| discovery | G10 | after up | 4 | −3.87 | −1.93 | −2.90 |
| discovery | EM | after down | 6 | −4.10 | +2.33 | −0.81 |
| discovery | EM | after up | 8 | −2.93 | −0.46 | −1.68 |
| discovery | Combined | after down | 8 | −3.51 | +2.58 | −0.41 |
| discovery | Combined | after up | 6 | −2.67 | −0.42 | −1.53 |
| validation | G10 | after down / up | 1 / 2 | −7.10 / −4.47 | +3.25 / −2.75 | −1.65 / −3.55 |
| validation | EM | after down / up | 2 / 1 | −5.11 / −8.73 | +2.80 / −0.59 | −1.01 / −4.59 |
| validation | Combined | after down / up | 2 / 3 | −4.74 / −3.83 | +3.41 / −0.84 | −0.52 / −2.27 |

**Expected values (D5.12).** All 12 discovery values are reproduced exactly to the two decimals given: the six correlations with their month counts, and the six Table 2 counts and MOM1 means (check 17). No difference needed explaining.

**Reading** (as written in the notebook):
- MOM1 is long last month's winners. After a bad carry month those are the funding currencies, so MOM1 is effectively short carry for one month.
- Its crash-month gains come from crashes that persist. It loses when a crash starts from a good month, or when carry rebounds.
- It is a one-month timing rule on carry, the same lagged-reaction pattern as vol targeting and the Stage 4 rules.
- In validation, the "after down" pattern repeats in all three universes; the "after up" pattern repeats only in G10.
- The description was chosen after seeing the results.

## 4. REV12 (notebook 09, Step 10c; ex post, metrics only)

$w^{REV12}_{i,t} = -w^{MOM12}_{i,t}$, in G10 (S5-013), EM (S5-014) and Combined (S5-015). It has no test, family, verdict or claim, and it is not in `strategy_tests.csv`, `strategy_verdicts.csv`, the crash and episode tables or the figures.

**Cost identity (check 18).** REV12's gross return equals minus MOM12's, and its cost equals MOM12's, in every month under all three cost scenarios. The maximum absolute difference is 0 (exact, not just about 1e-16).

**Net Sharpe ratio, native, own sample** (discovery 2008-02 to 2018-06, 125 months, s.e. 0.31; validation 36 months, s.e. 0.58):

| Variant | Disc gross | Disc D2.1 0.5x | Disc D2.2 1x | Disc D2.1 1x | Val gross | Val D2.1 0.5x | Val D2.2 1x | Val D2.1 1x |
|---|---|---|---|---|---|---|---|---|
| S5-013 REV12 G10 | 0.28 | **0.13** | **0.21** | −0.01 | 0.45 | 0.03 | 0.21 | −0.37 |
| S5-014 REV12 EM | 0.45 | **0.14** | **0.22** | −0.18 | 0.12 | −0.16 | −0.10 | −0.44 |
| S5-015 REV12 Combined | 0.32 | **0.01** | **0.11** | −0.29 | 0.13 | −0.23 | −0.11 | −0.59 |

The bold values reproduce D5.12 (discovery 0.13 / 0.21, 0.14 / 0.22, 0.01 / 0.11; validation D2.1 at 0.5x 0.03, −0.16, −0.23).

**Turnover and skewness** (D2.1 at 0.5x):

| Variant | Turnover disc / val (times a year) | Skewness disc / val | Annual cost disc / val |
|---|---|---|---|
| REV12 G10 | 9.4 / 12.9 | −0.49 / −1.04 | 1.2% / 2.5% |
| REV12 EM | 10.5 / 10.3 | +0.31 / +0.90 | 2.4% / 2.4% |
| REV12 Combined | 10.1 / 10.3 | +0.34 / +0.38 | 2.0% / 2.5% |

- Costs take half or more of the gross discovery Sharpe ratio under the primary cost level.
- Under D2.1 at 0.5x, no discovery ratio exceeds half its standard error.
- At matched volatility (discovery), $\lambda$ is between 0.90 and 1.05, so the matched metrics barely differ from the native ones.

## 5. Variant count

Variants are 257 in total: 50 (Stage 1) + 192 (Stage 4) + 12 (Stage 5, pre-registered) + 3 (Stage 5b, REV12, `grid`, `ex-post`). Stage 5b adds no test row to `strategy_tests.csv` (still 2,988), `strategy_verdicts.csv` (92) or `test_log.csv` (2,240).

## 6. Status, issues, proposed decision-log text, items for Theo

### Status of [P5.27] to [P5.34]

| Item | Status |
|---|---|
| [P5.27] row ownership in notebook 08 | Applied as specified; regression check passed. |
| [P5.28] MOM1 timing diagnostic | Applied; all D5.12 values reproduced. |
| [P5.29] REV12 definition, returns, identity check, metrics, text | Applied; identities exact; D5.12 Sharpe ratios reproduced. |
| [P5.30] variant log S5-013 to S5-015 | Applied, directly after S5-012. |
| [P5.31] notebook 09 checks and rerun | Applied; only the permitted files changed, and only by appending. |
| [P5.32] notebook 10 check 10 | Applied; rerun byte-identical. |
| [P5.33] docs | Applied. |
| [P5.34] this summary | Done. |

### Issues and interpretations (each the most conservative reading I could find)

1. **Step numbers.** The two new steps are numbered 10b and 10c. They sit after the figures (Step 10) and before the outputs (Step 11) and sanity checks (Step 12), so every existing step number and cross-reference stays valid. The outputs step must come after them, because it writes the REV12 rows and the new table.
2. **Table 2 split.** D5.12's "negative previous month" is implemented as $c_t \le 0$, the same split as Table 1. No carry month has a net return of exactly zero (smallest absolute value 1.8e-5), so the two readings agree.
3. **Crash months in validation.** These are classified with the fixed discovery threshold, as in Step 6 ([P5.7]). There are only 1 to 3 per cell, which the notebook states.
4. **Matched-volatility $\lambda$ for REV12** is computed per period and sample, exactly as for the other momentum variants in `momentum_metrics.csv` (the validation rows use the validation $\lambda$).
5. **Local weights.** The REV12 weights are added to the local `momentum_weights.parquet` (gitignored), so that Stage 7 can rebuild REV12 from the stored panel. This is storage, not a new analysis.
6. **Two text corrections beyond the summary bullet.**
   - The notebook 09 header also described Stage 6 as "H7, monetary policy events". Since that header had to be edited anyway (outputs list), it now reads "H7, intra-month daily de-risking triggers", the same correction as [P5.33].
   - The notebook 10 result text said the variant-log total "stays at 254". It now says that notebook 10 adds nothing, and that the total is 257 after the REV12 rows of notebook 09.
7. **Notebook 09's own row replacement.**
   - Notebook 09 keeps its existing local helper, which replaces rows by its explicit list of IDs (now S5-001 to S5-015). It does not use the new prefix helper, because the `S5-` prefix is shared with notebook 10, which would own any S5 IDs after S5-015 if D5.10 ever passed.
   - Behaviour is unchanged. Earlier stages' rows come first, then notebook 09's rows. In `variant_log.csv` any other S5 rows would follow, and in the two strategy tables only notebook 09 writes S5 rows.
8. **Check numbering.** The two new notebook 09 checks are numbered 17 and 18 (after [P5.24]'s 16), with [P5.28] and [P5.29] in their text.
9. **`docs/decision_log.md`.** The Stage 5 results and review section (D5.12 to D5.15) is in the working tree as an uncommitted local edit. I read it but did not stage or commit it, because the decision log is yours to commit.

### Proposed decision-log text (PROPOSED, for Theo to edit)

> #### D5.16 Stage 5b results (PROPOSED)
> - **Row ownership (D5.15 (a)).** Notebook 08 replaces only its `S4-` rows in `strategy_tests.csv`, `strategy_verdicts.csv` and `variant_log.csv`, in place, through `stats.replace_own_rows`. Rerun alone with the Stage 5 rows present, it leaves every output and all three shared files byte-identical. Notebooks 08, 09 and 10 can each be rerun alone.
> - **Correction (D5.15 (b)).** `stage_5_summary.md`, Section 5: H7 is intra-month daily de-risking triggers. The same correction was made in the notebook 09 header.
> - **MOM1 timing diagnostic (D5.15 (c)).** Notebook 09, Step 10b reproduces every D5.12 discovery value. In validation, the "after a bad carry month" pattern repeats in all three universes (correlation −0.67 to −0.81); the "after a good month" pattern repeats only in G10 (+0.69). Descriptive and ex post.
> - **REV12 (D5.15 (d)).** S5-013 to S5-015 are logged (`grid`, `ex-post`). Cost identities with MOM12 are exact. Net discovery Sharpe ratios are 0.13, 0.14 and 0.01 under D2.1 at 0.5x, and 0.21, 0.22 and 0.11 under D2.2 at 1x (s.e. 0.31). Validation is 0.03, −0.16 and −0.23 under D2.1 at 0.5x. Turnover is 9 to 13 times a year. Metrics only; Stage 7 secondary set, specification frozen.
> - **Counts.** 257 variants; 2,988 strategy-test rows; 92 verdict rows; 2,240 regression tests.

### Items for Theo's judgment

1. **Commit `docs/decision_log.md`** with D5.12 to D5.15, and D5.16 if you accept it. It is still a local uncommitted edit.
2. **Optional:** whether notebook 09 should also switch to `stats.replace_own_rows`. My recommendation is no: its explicit-ID helper already makes it rerunnable alone, and the prefix rule would clash with notebook 10's possible S5 variants.

Stage 6 has not been started.
