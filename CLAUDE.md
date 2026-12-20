# CLAUDE.md: Rules for Claude Code

## Project context

This repo builds an FX carry research project end to end. It tests whether options-implied, macro, and price-based signals improve the classic FX carry strategy, either by predicting **returns** (currency selection) or by predicting **risk** (exposure scaling), and whether improvements survive costs and out-of-sample tests. All hypotheses are treated symmetrically: same controls, same standards, no expected outcome. The full plan is in `docs/outline.md`. Decisions and locked parameters (sample split dates, universes) are in `docs/decision_log.md`. Read both before starting any stage.

The owner (Theo) must be able to understand every line and every number. Clarity is more important than cleverness or speed.

## Language

- All code, comments, markdown cells, commit messages, and documentation in English.

## Repo layout

- `data/raw/`, `data/processed/`: local only, gitignored. Never commit data. Check `.gitignore` before every commit.
- `src/`: small shared modules (`data.py`, `signals.py`, `backtest.py`, `metrics.py`, `stats.py`).
- `notebooks/`: sequential, numbered (`00_...`, `01_...`). Each notebook does one thing.
- `outputs/tables/` (CSV), `outputs/figures/` (PNG), `outputs/stage_X_summary.md`.
- `docs/`: `outline.md`, `decision_log.md`, `data_dictionary.md`, `methods_notes.md`, `artifact_registry.md`, `handoff_notes.md`, `discussion_log.md`. The last two are written from the chat side; read them for context but do not edit them.

## Code style

- Simple, explicit logic. Prefer readable pandas operations over compact tricks.
- Shared logic (z-scores, backtests, costs, metrics, regressions) lives in `src/` and is imported. Never copy-paste these into notebooks.
- Each function is short, with a docstring stating inputs, outputs, and any timing convention (what date the result is known).
- Name variables descriptively (`carry_signal`, `fwd_1m_outright`), not `x`, `df2`, `tmp`.
- Notebooks read from `data/processed/` or earlier outputs and save their own outputs, so each can run on its own.
- Pin package versions in `requirements.txt`.
- If a change to `src/` affects earlier notebooks, rerun them, update their interpretation text, and note it in the stage summary.

## Notebook documentation standard (required)

Every notebook must read like a short report. Someone who never sees the code should still understand what was done, why, and what was found.

1. **Header cell:** Purpose; Inputs; Outputs; Key decisions and why; how this notebook connects to the previous and next notebooks.
2. **Before each step (markdown):**
   - What this step does and why it is needed.
   - The formula in LaTeX, with every symbol defined.
   - Conventions and assumptions (quote direction, timing, units).
3. **Worked example:** for every key calculation (carry signal, forward return, z-score, portfolio weight, cost), show the computation for one currency on one date with real numbers, step by step, and confirm it matches the vectorized result.
4. **After each result (markdown):** what the output shows, citing the actual numbers, in plain language. Point out anything surprising or uncertain. Do not claim more than the numbers support.
5. **Sanity checks:** explicit checks (shapes, missing values, ranges, sign conventions, known historical events), each with a note on what a pass or failure means.
6. **Closing summary:** key findings, decisions made, open questions, and what the next notebook uses from this one.

Interpretation text must always match the current outputs. If numbers change on rerun, update the text in the same commit.

The first time a method is used (e.g., Newey-West, Fama-MacBeth, HAR, Clark-West, deflated Sharpe ratio), append a plain-English entry to `docs/methods_notes.md`: what it is, why it is used here, key assumptions, limitations.

## Data conventions

- Spot S and forward F are expressed as **USD per unit of foreign currency**. A positive return means the foreign currency appreciated against USD. Convert series quoted the other way and document each conversion.
- Raw forward tickers are **forward points**, with currency-specific scale. Convert to outright forwards and verify each currency (see `docs/data_dictionary.md`).
- Carry signal at t: c_t = log(S_t) - log(F_t), approximately the interest rate differential i_foreign - i_usd for the forward tenor.
- Monthly excess return of a long foreign-currency forward: r_{t+1} = log(S_{t+1}) - log(F_t), using the 1M forward at month-end t.
- **Dating (decision D1.12):**
  - signals and weights are dated by their formation month-end t;
  - realized returns are dated by their realization month-end t+1 (the February 2015 return is dated 2015-02-27);
  - pair weights dated t with returns dated t+1 in one explicit step, and check it.
  - See `docs/outline.md` Section 5.6.
- Risk reversals are sign-aligned so that a higher value always means more expensive protection against **foreign-currency depreciation**.
- Universes (G10, EM, options universe) are defined in `docs/decision_log.md`. Strategies using option signals are compared with a baseline on the same universe.

## Look-ahead rules (strict)

- A signal dated t uses only information available at the close of t.
- Rolling statistics (means, standard deviations, quantiles, thresholds, regression estimates) use data up to t only.
- Trades triggered by daily signals execute at t+1.
- Low-frequency macro data (CPI, M2, GDP) are lagged by their publication delay before use.
- Full-sample statistics are never used to build signals, thresholds, or trading rules.
- When in doubt about timing, state the assumption in the notebook and flag it in the stage summary.

## Sample split (strict)

- Discovery, validation, and evaluation dates are recorded in `docs/decision_log.md`.
- **Never compute anything on the evaluation period** (no returns, no statistics, no plots) unless the prompt explicitly says Stage 7. Filter it out at load time in every notebook before Stage 7.

## Testing and reporting

- Log every strategy variant tested, including failures, in `outputs/tables/variant_log.csv` with columns: id, stage, description, parameters, sample period, key metrics, `origin` (`pre-registered` or `grid`), `mechanism` (`ex-ante`, `ex-post`, or `none`), and a one-line mechanism note. Never drop a variant for lacking a mechanism.
- Report the full distribution of an exploration grid, not just the best result.
- From Stage 2 onward, report strategy performance net of transaction costs. From Stage 4 on, every strategy and baseline is reported under D2.1 at 0.5x quoted spreads (primary) and D2.2 at 1x, with D2.1 at 1x as the upper bound (decision D2.10). Net metrics in `variant_log.csv` use D2.1 at 0.5x.
- Report standard errors and the method used for every regression.
- Save key tables as CSV and key figures as PNG. Commit notebooks with outputs, but never print large slices of raw Bloomberg data (summary statistics, small samples, tables, and figures are fine).

## Output versioning

- The current version of an output always has the default file name.
- Before a rerun overwrites an output that may be needed for comparison, rename the old file with suffix `__v{N}_{YYYYMMDD}`.
- Keep `docs/artifact_registry.md` up to date: path, producing notebook, consuming notebooks, status (`required`, `reference`, `temporary`), and what changed between versions.
- Never delete an output marked `required` or `reference`.

## End of each stage

- Write `outputs/stage_X_summary.md`: what was done, key numbers, decisions made, issues encountered, anything that needs Theo's judgment.
- Do not start the next stage. Stop and wait for review.

## When uncertain

- Do not guess silently. If data looks wrong, a convention is ambiguous, or the prompt conflicts with this file, state the issue, choose the most conservative option, document it, and flag it in the stage summary.
- Do not change locked decisions (sample split, universes, hypotheses) without explicit instruction.
