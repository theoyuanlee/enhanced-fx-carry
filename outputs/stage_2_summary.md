# Stage 2 summary: Transaction costs

**Status: complete, waiting for Theo's review.**
- The first run stopped at D2.4 because ILS forward points failed the LOCKED 80% artifact rule. Theo decided on 2026-12-19: **"Treat as missing"**.
- Notebook 04 then completed Steps 4 to 13. All 14 of its sanity checks pass.
- Part H (housekeeping) was completed in the first run.

Run by Claude Code on 2026-12-19. All value-based work uses data up to 2021-06-30. Nothing was loaded after that date, and `data/raw/` and `data/interim/` were not read. Stage 3 has not been started.

---

## 1. What was done

- **Part H (housekeeping):**
  - Notebook 03 has a new Step 6b, a variance-ratio diagnostic of daily versus monthly volatility. Its statistics are in `src/stats.py`.
  - The Step 6 and closing-summary text of notebook 03 is corrected.
  - Small doc fixes. No Stage 1 table or figure changed.
- **Part A (`src/backtest.py`, append only; no existing function changed):**
  - quote handling: `half_spreads_from_quotes`, `holiday_dates_by_currency`, `zero_spread_diagnosis`, `diagnosis_summary`;
  - spreads: `effective_half_spreads`, `trade_day_half_spreads`;
  - costs: `full_round_trip_costs` (D2.1), `trading_realistic_costs` (D2.2), `net_returns`, `breakeven_multiplier`.
- **Part B (notebook `04_transaction_costs.ipynb`), Steps 1 to 13:**
  - rebuild of the gross baselines;
  - quoted half-spreads;
  - the D2.4 diagnosis, Theo's ILS decision and the replacement;
  - spreads by group and over time, plus Step 5b, a report-only diagnostic of a spot quote break on 2016-09-21;
  - D2.1 costs, net results, multipliers and break-even, the cost decomposition, D2.2, D2.5 and net stress episodes;
  - 14 sanity checks.
- **Part C (docs):**
  - methods notes: variance ratio, asynchronous trading, log half-spread, composite quotes and zero spreads, full round trip, FX swaps and NDF settlement, backward-looking replacement, multipliers and break-even;
  - data dictionary Section 10 and the "Close times" note;
  - artifact registry, README and `requirements.txt` (`holidays==0.111`).

**Commits** (all on `main`):

| Commit | Content |
|---|---|
| `3f6e730` | Part H: notebook 03 Step 6b, `src/stats.py`, diagnostic tables and figure, text fixes, methods notes, registry rows |
| `4872faf` | `src/backtest.py`: quote and zero-spread diagnosis functions |
| `691ad14` | notebook 04 Steps 1 to 3 (first run, stopped at D2.4) |
| `86ea6ff`, `8699c69` | docs and the "Stopped at D2.4" summary |
| `d89e228` | `src/backtest.py`: effective spreads and the D2.1 and D2.2 cost functions |
| `32d41b6` | notebook 04 Steps 4 to 13 and their outputs |
| `5fa3827` | docs: methods notes, data dictionary Section 10, artifact registry, README |
| (this commit) | this summary |

## 2. Key numbers

Discovery = return months 2007-02 to 2018-06 (T = 137; vol-targeted T = 134 from 2007-05). Validation = 2018-07 to 2021-06 (T = 36). Sharpe standard errors are about 0.30 (discovery) and 0.58 (validation).

### 2.1 Gross against net (D2.1, 1x)

| Baseline | Sharpe disc gross → net | Sharpe val gross → net | Cost per year, disc / val | m* disc / val |
|---|---|---|---|---|
| G10 unscaled | 0.15 → **−0.16** | 0.23 → **−0.34** | 2.69% / 4.65% | 0.48 / 0.40 |
| EM unscaled | 0.45 → **−0.24** | 0.33 → **−0.35** | 4.88% / 6.10% | 0.65 / 0.48 |
| Combined unscaled | 0.47 → **−0.11** | 0.42 → **−0.25** | 3.80% / 5.16% | 0.80 / 0.63 |
| Options unscaled | 0.42 → **−0.11** | 0.24 → **−0.37** | 3.87% / 5.55% | 0.80 / 0.39 |
| G10 vol-targeted | 0.06 → −0.27 | −0.04 → −0.62 | 2.93% / 7.05% | 0.17 / n/a |
| EM vol-targeted | 0.27 → −0.39 | 0.18 → −0.47 | 4.68% / 7.19% | 0.41 / 0.27 |
| Combined vol-targeted | 0.48 → −0.12 | 0.23 → −0.41 | 3.77% / 5.80% | 0.80 / 0.36 |
| Options vol-targeted | 0.38 → −0.14 | 0.06 → −0.53 | 3.60% / 5.89% | 0.73 / 0.10 |

- **Every baseline is unprofitable net of D2.1 at 1x, in both periods.**
  - No Sharpe ratio, gross or net, is more than about 1.6 standard errors from zero.
  - The cost itself is measured precisely, and it exceeds the gross premium (1.3% to 3.2% a year in discovery).
- **Break-even round-trip cost** per unit of gross notional per month (discovery, unscaled), against the actual cost at 1x:
  - G10 5.4 bp against 11.2;
  - EM 13.2 against 20.3;
  - Combined 12.7 against 15.8;
  - Options 12.9 against 16.1.
- **At 0.5x**, Combined (0.18), Options (0.16) and EM (0.11) stay positive in discovery. At 2x every baseline is at −0.46 to −1.13.
- **Under D2.1 the cost depends on exposure.** The vol-targeted cost is exactly $s_t$ times the unscaled cost (maximum deviation $4 \times 10^{-16}$).
- **Drawdowns deepen with costs** through the steady drag: on discovery plus validation G10 reaches 42.7% (31.8% gross) and EM 51.9% (20.6% gross).
- The full table is `net_performance.csv`, the net hurdle for Stage 4 on.

### 2.2 Robustness models

| Baseline (unscaled, discovery) | D2.1 cost | D2.2 cost | D2.2 net Sharpe | D2.5 cost | D2.5 net Sharpe |
|---|---|---|---|---|---|
| G10 | 2.69% | 0.16% | 0.13 | 1.4% | −0.02 |
| EM | 4.88% | 1.46% | 0.25 | 3.3% | −0.01 |
| Combined | 3.80% | 1.04% | 0.31 | 2.4% | 0.10 |
| Options | 3.87% | 0.74% | 0.32 | 2.4% | 0.09 |

- **D2.2** (deliverable forwards rolled through FX swaps; NDFs reopened monthly) costs 6% (G10) to 30% (EM) of D2.1 in discovery, and 12% to 34% for the vol-targeted portfolios.
  - Net Sharpe ratios in validation (unscaled): G10 0.18, EM 0.22, Combined 0.33, Options 0.18.
  - D2.2 break-even multipliers are 2.2 to 7.9.
  - The D2.2 total is below D2.1 in every baseline and period.
- **D2.5** (fixed discovery-median spreads) is cheaper than D2.1 on average, because D2.1 pays the wider month-end spreads. In the GFC, D2.1 costs 3.5x to 4.2x the fixed cost (180 to 396 bp extra over six months). In March 2020 it costs 2.8x to 8.3x (53 to 82 bp in one month).

### 2.3 G10 against EM spreads (gate item; notebook 04, Step 5)

- **Discovery medians across currencies:**
  - spot half-spread G10 1.88 bp, EM 3.94 bp;
  - 1M forward G10 2.04 bp, EM 6.19 bp.
  - Range of the forward: EUR 0.81 bp to NOK 7.05 bp in G10; CNH 3.90 bp to HUF 15.52 bp in EM.
- **NDF currencies:** tight spot (median 3.04 bp; INR 0.97, KRW 1.60) but wide forward points (median 2.24 bp against 0.65 bp for deliverable EM; KRW 5.57, INR 3.39).
- **Crises** (group mean over the episode / discovery median):
  - GFC: EM 2.6x to 2.7x, G10 2.0x to 2.2x;
  - COVID 2020-03: G10 6.2x to 6.5x (inflated by the 2016 break), EM 1.7x to 1.8x;
  - taper 2013: no widening.
- **Month-end widening:** month-end spot spreads are 1.41x the all-day mean in G10 and 1.10x in EM.
- **Cost concentration** (unscaled, discovery):
  - G10: NOK 25%, NZD 25%, CHF 15%, SEK 13%, AUD 12%;
  - EM: ZAR 18%, ILS 12%, HUF 12%, TRY 11%.
- **The spot spread is 87% to 99% of the D2.1 cost.** The points part is 1% to 3% in G10 and 5% to 13% in the universes with EM currencies.

### 2.4 The 2016-09-21 spot quote break (new finding; Step 5b)

- **Most liquid spot pairs widen:** the median quoted spot half-spread in the year after 2016-09-21, relative to the year before, is GBP 7.9x (0.36 → 2.81 bp), CAD 4.8x, JPY 3.9x, EUR 3.1x, MXN 1.9x, CHF 1.8x.
- **Several EM spot spreads narrow:** PHP 0.40x, IDR 0.44x, BRL 0.45x, MYR 0.48x, NOK 0.62x.
- **Forward points do not move with them** (median ratio 0.96 in G10, 0.80 in EM).
- **Reading.** This looks like a change in how the spot composite is built, not a market event.
- **Effect on cost.** The G10 D2.1 cost rises from 2.42% a year (2007-02 to 2016-09) to 4.20% (2016-10 to 2018-06) and 4.65% (validation). EM goes from 4.79% to 5.37% to 6.10%. See Section 9, item 2.

### 2.5 D2.4 diagnosis and replacement

- **Diagnosis:**
  - 42 currency-components have zero spreads. 41 pass the 80% rule; ILS points failed (53%) and are treated as missing per Theo.
  - Zero spreads: 689 spot days and 508 points days.
- **Replaced days:**
  - spot 2,583 (1,696 holidays without a quote row, 683 zero artifacts, 111 crossed, 93 missing);
  - points 3,715 (1,696 holidays, 1,349 missing, mostly ZAR 2007-09 to 2008-06; 493 zero artifacts, 120 crossed, 57 negative).
- **Unresolved:** 94 currency-component-days, all at the start of a series (2007-01-01 to 2007-01-16; CNH 2010-08-23 to 2010-09-02). None is a trade day.
- **Effect of the treatment** on the mean trade-day spread (Combined member months):
  - spot: PHP +0.21 bp, COP +0.21, IDR +0.11, PEN +0.01, KRW +0.01;
  - forward: at most +0.25 bp; ILS forward +0.04 bp.
  - Positions that used any replaced spread carry at most 2.6% of the total cost.
- **ZAR 1M:** the 2007-09 and 2007-10 month-ends used the 60-day window, and 2007-11 to 2008-06 the 250-day window.

### 2.6 Quoted spreads (Step 2)

The Step 2 counts are unchanged from the first run. There are 99,478 currency-days with a spot or forward row. Zero spot spreads match `zero_spread_counts.csv` exactly. There are 57 negative points spreads and 1,486 missing points quotes.

### 2.7 Net stress episodes

- **GFC:** costs add 2.5 to 4.9 points to the unscaled losses, and 5.4 for EM.
  - Combined −9.4% → −14.3%, EM −3.3% → −8.7%, G10 −22.1% → −24.6%, Options −10.6% → −15.2%.
- **COVID 2020-03:** costs add 0.8 to 1.5 points.

### 2.8 Variance-ratio diagnostic (notebook 03, Step 6b; Part H)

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

- **"Net performance of both baselines reported": done.**
  - Unscaled and vol-targeted, 4 universes, discovery and validation.
  - Scenarios: D2.1 at 0.5x, 1x and 2x, D2.2 and D2.5, with break-even multipliers.
  - Sources: `net_performance.csv`, `net_returns_monthly.csv`, `cost_breakeven.csv`; notebook 04 Steps 7, 8, 10 and 11.
- **"Theo can explain how costs differ between G10 and EM and why":** deferred to the end-of-project review (D1.16).
  - The material is in notebook 04: Step 5 (spreads by currency, over time with the 2008 and 2020-03 episodes, NDF against deliverable, month-end widening), Step 5b (2016 quote break) and Step 9 (cost by currency and component).

## 4. Review points

| Review point | Result |
|---|---|
| Formulas and signs | D2.1 uses the post-inversion bid/ask (D0.8). Net ≤ gross in every portfolio-month and scenario. The portfolio cost equals $\sum_i \lvert w\rvert(h^F_t + h^S_{t+1})$ rebuilt from the position table to $10^{-15}$. The direct bid/ask formula equals the half-spread formula plus the arithmetic-versus-geometric mid gap to $2 \times 10^{-15}$ (largest gap 1.24 bp, ZAR 2017-11 with a 159 bp spot half-spread). |
| Exposure, not turnover | Under D2.1 the cost is $\lvert w\rvert$-weighted spreads. The vol-targeted cost / unscaled cost = $s_t$ in every common-sample month. Turnover enters only D2.2. |
| Zero spreads | The diagnosis ran before any net return (first run stopped there). The replacement uses only days up to the trade day: the look-ahead check is identical for all 78 currency-components. The effect on PHP, COP, IDR, PEN and KRW is at most +0.25 bp on trade days (Section 2.5). |
| Missing bid/ask | ZAR 1M 2007-09 to 2008-06 and the crossed quotes are replaced by the same backward-looking rule (ZAR: 60- and 250-day windows). |
| D1.7 early exits | All close at the exit-day spot half-spread, in D2.1 and D2.2. **Six exits hit held positions** (9 universe-positions unscaled), not one as stated in D1.14 and the prompt. See Section 6. |
| Gate item: G10 against EM, 2008 and 2020-03 | Step 5, figure `04_half_spreads_over_time.png`, Section 2.3. |
| Break-even multipliers | All 8 baselines, 3 periods, D2.1 (and D2.2) (`cost_breakeven.csv`). |
| Evaluation period | Every loaded and produced date is ≤ 2021-06-30 (sanity check 2). |
| Variance ratio | The notebook 03 text claims no more than the diagnostic supports. No Stage 1 result changed (Section 2.8). |

## 5. Prompt-level specifications [P2.n]

| Item | Status |
|---|---|
| [P2.1] Variance-ratio diagnostic | Applied. Additions: $q$ = 2, an EUR lag-scan over all currencies, a bad-print screen. The small-sample correction is used in the numerator, and the robust $z^*$ is exactly as specified. |
| [P2.2] Half-spread definitions | Applied. **Hard point:** on 76 days $h^P \le 0$ in logs although the raw points spread is positive (TRY 33, ZAR 24, MXN 9, ...; down to −4.23 bp). $h^P_{\text{eff}}$ is floored at 0, and these days are excluded from the positive-observed pool (proposed D2.8). |
| [P2.3] Artifact categories | Applied (`holidays` 0.111; EUR = TARGET; CNH = CN + HK; raw points rounded to 6 dp for exact comparisons). |
| [P2.4] Stop rule | Applied in the first run (ILS points 53%). Resumed after Theo's decision. |
| [P2.5] Replacement rule | Applied as specified. Notes: unresolved days exist only at the start of series, never on trade days, so no stop. Days with a floored points spread are not used as positive observations. |
| [P2.6] Trade days and attribution | Applied. Spot and forward source dates coincide at every month-end. Mid gap reported (1.24 bp maximum; median 0.0016 bp). |
| [P2.7] Storage | Applied. Daily and position-level panels are in `data/processed/` only. The committed CSVs are portfolio-level or summary statistics. |
| [P2.8] Multipliers and break-even | Applied, including "n/a (gross mean ≤ 0)" for G10 vol-targeted validation. |
| [P2.9] D2.2 formulas | Applied. **Hard points:** (i) six held early exits, not one, all treated alike; (ii) in 4 single vol-targeted months the D2.2 cost of a month exceeds its D2.1 cost (a timing difference: D2.2 charges a close at $t$, D2.1 at the previous month). Totals are always lower, so check 11 (per baseline and period) passes. |
| [P2.10] D2.5 levels | Applied as specified (discovery medians from `include_from`). |
| [P2.11] Scenarios and tables | Applied. `net_performance.csv` has a `sample` column (`full` from 2007-02 for unscaled, `common` from 2007-05 for both). Scenario labels: `d21_0.5x`, `d21_1x`, `d21_2x`, `d22_1x`, `d25_1x`. |
| [P2.12] Spreads by group | Applied. The EM group uses EM universe members at each month-end. Step 5b and a month-end versus all-day table were added. |

## 6. Issues, interpretations and conflicts

- **Early-exit count in D1.14 is wrong.** The decision log (D1.14) and the Stage 2 prompt say only one D1.7 early exit hits a held position (KRW, EM, formed 2017-08-31). In fact 6 of the 9 exits do, in at least one universe:
  - HUF 2008-04-30 (EM, Combined, Options);
  - CLP 2012-01-31 (EM, Combined);
  - PEN 2013-10-31 (Combined);
  - IDR 2017-05-31 (Combined);
  - KRW 2017-08-31 and KRW 2021-05-31 (EM).

  The Stage 1 count appears to have come from the KRW thin-month window only. Stage 1 returns are correct; only the statement about materiality is affected. Costs treat all six alike.
- **The 2016-09-21 spot quote break** (Section 2.4). It is not corrected, since D2.1 uses quoted spreads as LOCKED. It inflates the measured G10 cost after 2016, and therefore the G10 validation cost, the G10 vol-targeted validation net Sharpe and the COVID crisis-widening ratio for G10.
- **The arithmetic mid** (D1.4, (bid+ask)/2) differs from the geometric mid by about $h^2/2$. That reaches 1 to 3 bp on days with very wide quotes (CLP 2008, ZAR 2017-12). The half-spread formula is exact around the geometric mid, so the two net-return formulas differ by this amount. It is reported, not corrected.
- **Bug caught before commit.** The first version of `trading_realistic_costs` charged every currency as an NDF (a pandas alignment error in `DataFrame.where`). The D2.2 worked example in Step 10 showed the mismatch, and it was fixed before any D2.2 result was committed.
- **Interpretations:**
  - $h^P$ floored at 0 (proposed D2.8);
  - the D2.4 verdicts are a data-quality classification over the whole pre-evaluation sample, while the replacement is backward-only;
  - Step 5b and the month-end versus all-day comparison are added as report-only diagnostics.
- **Carried over from the first run:**
  - eight EM currencies are recorded before the New York close (lag +1 correlation with EUR 0.11 to 0.31);
  - four bad prints in daily spot (PEN 2011-01-14, 2011-01-24, 2012-02-01; PHP 2010-10-04), none on a month-end;
  - extreme quoted spreads off trade days (PHP forward 11,649 bp on 2010-02-11).
- **No conflict with `CLAUDE.md` or a LOCKED decision.**

## 7. Variant count

0 new variants. Cost scenarios are reporting conditions (D2.6). Running total: **50**.

## 8. Proposed Stage 2 decision-log text (for Theo to edit; PROPOSED)

> **What was done (2026-12-19):**
> - Part H housekeeping: variance-ratio diagnostic in notebook 03 Step 6b; doc fixes.
> - Notebook 04: rebuild of the 8 gross baselines; quoted half-spreads; the D2.4 diagnosis (first run stopped on ILS forward points, 53%) and replacement; G10 against EM spreads; D2.1, D2.2 and D2.5 costs with multipliers and break-even; net stress episodes.
> - Shared cost code in `src/backtest.py`. Full report: `outputs/stage_2_summary.md`.
>
> **Key results** (unscaled, discovery / validation, net D2.1 1x Sharpe):
> - G10 −0.16 / −0.34, EM −0.24 / −0.35, Combined −0.11 / −0.25, Options −0.11 / −0.37 (gross 0.15–0.47). Vol-targeted −0.39 to −0.12 in discovery.
> - D2.1 costs 2.7% (G10) to 4.9% (EM) a year in discovery. Break-even multipliers are 0.48 to 0.80.
> - D2.2 costs 6% to 30% of D2.1. Net Sharpe 0.13 to 0.32 in discovery.
>
> **D2.7 ILS forward-point zero spreads (DECIDED by Theo, 2026-12-19).** The 131 ILS zero points spreads (2007-2008 and 2011) are treated as missing quotes and replaced under D2.4. Their pattern (multi-day blocks with bid = ask moving daily and a different PX_LAST) is an artifact pattern outside the five categories (diagnosis share 53%). The cost effect is about 0.2 bp per month in 7 held portfolio-months.
>
> **D2.8 Log points component floored at zero (PROPOSED).** On the 76 days where the raw points spread is positive but $h^F - h^S \le 0$ in logs, $h^P$ is set to 0 (so $h^F_{\text{eff}} = h^S_{\text{eff}}$). The day is not used as a positive observation for replacement.
>
> **D2.9 Spot quote break on 2016-09-21 (PROPOSED: record, no correction).** Quoted spot half-spreads of the most liquid pairs widen 3x to 8x from 2016-09-21, while several EM spot spreads narrow and forward points do not change. This is treated as a change in the composite quote source. D2.1 keeps the quoted spreads; the break is reported alongside every cost comparison across periods.
>
> **D1.14 correction (PROPOSED).** Six of the nine D1.7 early exits hit a held position (9 universe-positions in the unscaled baselines), not one.
>
> **Variance-ratio result.** Daily-based volatility exceeds monthly volatility on discovery (portfolio $VR(21)$ 0.69 to 0.83), but no portfolio ratio is significant on discovery and validation ratios are above 1. Eight EM currencies are recorded before the New York close. Sampling noise is a sufficient explanation; asynchronous snapshots explain part of the EM gap.

## 9. Items that need Theo's judgment

1. **The D2.1 against D2.2 gap (most important for later stages).**
   - Under the LOCKED primary model every baseline is unprofitable net. Under D2.2 the unscaled Combined and Options baselines keep two thirds to three quarters of their gross Sharpe ratio.
   - Stage 4 on will report every strategy net under D2.1 at 1x (D2.6), so the hurdle is a negative Sharpe ratio. Signal-based strategies will be compared against baselines that lose money net.
   - *Recommendation:* keep D2.1 as the primary model, as LOCKED. Report D2.2 next to it for every strategy from Stage 4 on (cheap, since the functions exist). Otherwise the conclusions will be driven by a cost convention known to be an upper bound.
2. **The 2016-09-21 spot quote break.**
   - *Recommendation:* record it (proposed D2.9) and make no correction to D2.1.
   - Possible diagnostic for later stages: rerun the G10 costs with each currency's pre-break median spot spread applied after 2016-09-21, to show how much of the G10 validation cost is the break. Not done here, because it would be a new cost scenario not in D2.1 to D2.6.
   - A Bloomberg check of the pricing source (BGN contributors) around that date would settle it.
3. **D1.14 early-exit statement.**
   - *Recommendation:* correct the count in the decision log.
   - The literal exit rule credits the full month's carry. For the six held cases the overstatement is at most one month of carry on a 0.125 to 0.2 weight, so it should still be small. Theo may want it quantified before keeping the "negligible" wording.
4. **Flooring $h^P$ at zero on 76 days** (proposed D2.8). *Recommendation:* accept. It is conservative and at most 4.23 bp on one day.
5. **Daily realized volatility as a monthly risk target in Stage 3** (Section 2.8). *Recommendation:*
   - use it for timing, not as an unbiased level;
   - remove the asynchronous part for portfolios that mix time zones (two-day returns or lag-1 cross-covariances);
   - remove the four PEN and PHP bad prints from daily inputs first.
6. **Bad prints in daily spot.** *Recommendation:* record them as known data errors and neutralize them in daily inputs from Stage 3 on. Leave Stage 1 unchanged.
7. **Category 4 as a weak discriminator.** Information only. No change to D2.4, because its errors go in the conservative direction.

---

## Appendix A. The D2.4 stop (first run) and Theo's decision

### A.1 The failing currency-component: ILS forward points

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

### A.2 Recommendation and decision

- **Recommendation (first run):** treat the ILS zero points spreads as missing quotes, recorded as a currency-specific decision. Reasons:
  - it is an artifact pattern;
  - treating zeros as missing raises the cost (the conservative direction);
  - the effect is negligible either way.
- **Theo's decision (2026-12-19):** "Treat as missing". Notebook 04 records it explicitly (`THEO_DECISIONS`) before Step 4 and leaves the diagnosis itself unchanged.
