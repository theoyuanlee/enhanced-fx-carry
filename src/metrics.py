"""Performance metrics for the FX carry project (conventions P1.3).

All inputs are monthly excess returns (log), dated by realization month-end.
No risk-free rate is subtracted: forward returns are already excess returns.
Cumulative returns and drawdowns are additive (sums of log returns), not
compounded.

Stage 3 adds realized risk measures from daily returns (decision D3.1): plain
realized volatility, the two-day subsampled realized volatility and the
downside semi-volatility.

Stage 4 adds the matched-volatility factor and the worst month (D4.9).
"""

import math

import numpy as np
import pandas as pd

# Stress episodes (D1.10, LOCKED), identified by REALIZATION months (P1.12).
STRESS_EPISODES = {
    "GFC 2008-09 to 2009-02": ("2008-09", "2009-02"),
    "US downgrade / euro crisis 2011-08": ("2011-08", "2011-08"),
    "Taper tantrum 2013-05 to 2013-08": ("2013-05", "2013-08"),
    "SNB floor removal 2015-01": ("2015-01", "2015-01"),
    "CNY devaluation 2015-08": ("2015-08", "2015-08"),
    "COVID 2020-03": ("2020-03", "2020-03"),
}

PERIODS = ("discovery", "validation", "discovery+validation")


def cumulative_return(returns):
    """Cumulative sum of monthly returns (non-compounded). Same index as input."""
    return returns.cumsum()


def drawdown(returns):
    """Drawdown of the cumulative sum, with the running peak starting at 0.

    drawdown_t = cum_t - max(0, max_{s<=t} cum_s), always <= 0, in return units
    (-0.12 = 12 percentage points of notional below the previous peak).
    """
    cumulative = returns.cumsum()
    peak = cumulative.cummax().clip(lower=0.0)
    return cumulative - peak


def max_drawdown(returns):
    """Largest peak-to-trough fall of the cumulative sum, as a positive number."""
    if len(returns) == 0:
        return np.nan
    return float(-drawdown(returns).min())


def expected_shortfall(returns, level=0.95):
    """95% monthly expected shortfall: mean of the lowest ceil(0.05 T) returns.

    Output: (es, n_tail). es is negative for a loss; n_tail is the number of
    months averaged.
    """
    clean = returns.dropna()
    n_tail = math.ceil((1.0 - level) * len(clean))
    if n_tail == 0:
        return np.nan, 0
    return float(clean.sort_values().iloc[:n_tail].mean()), n_tail


def sharpe_standard_error(monthly_sharpe, n_months):
    """Approximate s.e. of the annualized Sharpe ratio (iid approximation).

    se = sqrt(12) * sqrt((1 + 0.5 * SR_m^2) / T), SR_m = monthly Sharpe.
    Information only; no test is done in Stage 1.
    """
    return math.sqrt(12.0) * math.sqrt((1.0 + 0.5 * monthly_sharpe**2) / n_months)


def performance_summary(returns):
    """Standard performance metrics of a monthly return series (P1.3).

    Output: dict with n_months, ann_return (12 x mean), ann_vol (sqrt(12) x std,
    ddof=1), sharpe, sharpe_se, max_drawdown (positive), es95 (negative),
    es95_n_tail, skew (pandas, bias-corrected), first and last realization date.
    """
    clean = returns.dropna()
    n_months = len(clean)
    mean, std = clean.mean(), clean.std(ddof=1)
    monthly_sharpe = mean / std if std > 0 else np.nan
    es, n_tail = expected_shortfall(clean)
    return {
        "n_months": n_months,
        "first": clean.index.min(),
        "last": clean.index.max(),
        "ann_return": 12.0 * mean,
        "ann_vol": math.sqrt(12.0) * std,
        "sharpe": math.sqrt(12.0) * monthly_sharpe,
        "sharpe_se": sharpe_standard_error(monthly_sharpe, n_months),
        "max_drawdown": max_drawdown(clean),
        "es95": es,
        "es95_n_tail": n_tail,
        "skew": clean.skew(),
    }


def rolling_sharpe(returns, window=36):
    """Rolling annualized Sharpe ratio over `window` months (figure only, P1.13).

    The value at month t uses the returns of months t-window+1 .. t.
    """
    rolling_mean = returns.rolling(window).mean()
    rolling_std = returns.rolling(window).std(ddof=1)
    return math.sqrt(12.0) * rolling_mean / rolling_std


def episode_performance(returns, start, end):
    """Performance in a stress episode identified by REALIZATION months (P1.12).

    Inputs: monthly returns (realization-dated), start and end as "YYYY-MM".
    Output: dict with n_months, cumulative (sum), worst_month (value),
    worst_month_date, and max_drawdown within the episode (peak starting at 0
    at the start of the episode).
    """
    months = returns.index.to_period("M")
    window = returns[(months >= pd.Period(start, "M")) & (months <= pd.Period(end, "M"))].dropna()
    if window.empty:
        return {"n_months": 0, "cumulative": np.nan, "worst_month": np.nan,
                "worst_month_date": pd.NaT, "max_drawdown": np.nan}
    return {
        "n_months": len(window),
        "cumulative": float(window.sum()),
        "worst_month": float(window.min()),
        "worst_month_date": window.idxmin(),
        "max_drawdown": max_drawdown(window),
    }


def period_metrics_table(returns, periods):
    """performance_summary for discovery, validation and both (D1.11).

    Inputs: realization-dated monthly returns and the matching array of period
    labels (from data.assign_period). Output: DataFrame, one row per period.
    """
    rows = []
    for period in PERIODS:
        mask = np.ones(len(returns), dtype=bool) if period == "discovery+validation" else periods == period
        if mask.sum() == 0:
            continue
        row = performance_summary(returns[mask])
        row["period"] = period
        rows.append(row)
    return pd.DataFrame(rows).set_index("period")


def key_metrics_string(table):
    """Compact one-line summary of a period_metrics_table for variant_log.csv."""
    short = {"discovery": "disc", "validation": "val", "discovery+validation": "all"}
    parts = []
    for period, row in table.iterrows():
        parts.append(
            f"{short[period]}: SR {row['sharpe']:.2f}, ret {100 * row['ann_return']:.1f}%, "
            f"vol {100 * row['ann_vol']:.1f}%, MDD {100 * row['max_drawdown']:.1f}%, "
            f"ES95 {100 * row['es95']:.1f}%, skew {row['skew']:.2f}, T={int(row['n_months'])}"
        )
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Stage 3: realized risk measures from daily returns (decision D3.1)
# ---------------------------------------------------------------------------
# All three take the daily returns of ONE month (or one window), already
# restricted to the days that count (observed days, P3.2). They are not
# demeaned: over one month the mean daily return is negligible against its
# volatility, and demeaning would add estimation noise.

def realized_vol(returns, annualization=252):
    """Annualized realized volatility sqrt((252 / N) * sum r_d^2), not demeaned.

    Input: daily returns of one month or window (missing values dropped).
    Output: float; NaN if there are no returns.
    """
    r = pd.Series(returns).dropna().to_numpy(dtype=float)
    if len(r) == 0:
        return np.nan
    return float(np.sqrt(annualization / len(r) * np.sum(r**2)))


def two_day_block_sums(returns, offset):
    """Sums of non-overlapping two-day blocks of the daily returns of one month.

    offset 0: blocks (1, 2), (3, 4), ...; offset 1: blocks (1), (2, 3), (4, 5), ...
    A day left over at either end forms a one-day block. Output: numpy array.
    """
    r = pd.Series(returns).dropna().to_numpy(dtype=float)
    head = r[:1] if offset == 1 else r[:0]
    rest = r[1:] if offset == 1 else r
    pairs = [rest[i:i + 2].sum() for i in range(0, len(rest), 2)]
    return np.concatenate([head, np.array(pairs, dtype=float)])


def two_day_sum_of_squares(returns):
    """The two-day subsampled sum of squares (1/2) [sum_offset0 b^2 + sum_offset1 b^2].

    Identity: it equals sum_d r_d^2 + sum_{d>=2} r_d r_{d-1}, because every
    adjacent pair of days falls inside a block of exactly one of the two
    offsets. It is never negative (an average of sums of squares).
    """
    return 0.5 * (np.sum(two_day_block_sums(returns, 0) ** 2) + np.sum(two_day_block_sums(returns, 1) ** 2))


def two_day_realized_vol(returns, annualization=252):
    """Two-day subsampled realized volatility (D3.1, P3.2), annualized.

    RV2 = sqrt((252 / N) * (1/2) [sum_offset0 b^2 + sum_offset1 b^2]), with N
    the number of daily returns and b the two-day block sums. Compared with
    plain RV it adds the lag-1 autocovariance terms, so a move that is split
    across two days by asynchronous closing snapshots is counted once, as one
    two-day move.
    Input: daily returns of one month or window. Output: float; NaN if empty.
    """
    r = pd.Series(returns).dropna().to_numpy(dtype=float)
    if len(r) == 0:
        return np.nan
    return float(np.sqrt(annualization / len(r) * two_day_sum_of_squares(r)))


def downside_semivol(returns, annualization=252):
    """Annualized downside semi-volatility sqrt((252 / N) * sum r_d^2 1{r_d < 0}).

    N counts all days (not only the negative ones), so RV^2 = RS-^2 + RS+^2.
    Input: daily returns of one month or window. Output: float; NaN if empty.
    """
    r = pd.Series(returns).dropna().to_numpy(dtype=float)
    if len(r) == 0:
        return np.nan
    return float(np.sqrt(annualization / len(r) * np.sum(r[r < 0] ** 2)))


# ---------------------------------------------------------------------------
# Stage 4: comparison helpers (D4.9)
# ---------------------------------------------------------------------------
def matched_vol_factor(strategy, baseline):
    """Matched-volatility factor lambda = sd(baseline) / sd(strategy) on their common months (P4.16).

    Inputs: two realization-dated monthly return Series. Standard deviations
    use ddof = 1 over the dates where both are present. Multiplying the
    strategy's returns (and costs) by lambda gives it the baseline's realized
    volatility over those months. A reporting device, not a trading rule: it
    uses the realized volatility of the comparison window.
    """
    both = pd.concat([strategy, baseline], axis=1).dropna()
    return float(both.iloc[:, 1].std(ddof=1) / both.iloc[:, 0].std(ddof=1))


def worst_month(returns):
    """The lowest monthly return and its realization date: (value, date)."""
    clean = returns.dropna()
    if clean.empty:
        return np.nan, pd.NaT
    return float(clean.min()), clean.idxmin()


# ---------------------------------------------------------------------------
# Stage 7: one metric row of any series (notebooks 08, 09 and 11 `metric_row`,
# unchanged in definition), for notebook 13 (P7.23)
# ---------------------------------------------------------------------------
def strategy_metric_row(result, months, scenario, turnover_exposure, calendar, lam=1.0):
    """Performance of lam x one series on `months` under one cost scenario (layout of strategy_metrics.csv).

    Inputs: result (realization-dated DataFrame with gross_return and, per
    scenario s, cost_s and net_s; cost_intra_s for Stage 6 series); months
    (realization months); scenario ("gross" or a cost scenario); turnover_exposure
    (backtest.series_turnover_exposure: formation-dated turnover,
    gross_exposure, mean_scale); calendar; lam (matched-volatility factor, 1 for
    native rows).
    Output: dict with performance_summary of lam x net returns, worst_month and
    its date, mean_cost_annual (12 lam mean cost), mean_cost_intra_annual,
    turnover_annual (12 lam mean turnover of the formation months),
    mean_gross_exposure (lam x mean) and mean_scale, and es90 (expected
    shortfall at 90%, information, D7.6).
    """
    calendar = pd.DatetimeIndex(calendar)
    prev_date = pd.Series(calendar[:-1], index=calendar[1:])
    part = result.reindex(months)
    net = part["gross_return"] if scenario == "gross" else part[f"net_{scenario}"]
    cost = pd.Series(0.0, index=part.index) if scenario == "gross" else part[f"cost_{scenario}"]
    intra_column = f"cost_intra_{scenario}"
    cost_intra = part[intra_column] if (scenario != "gross" and intra_column in part) else pd.Series(0.0, index=part.index)
    returns = lam * net
    row = {"lambda": lam, **performance_summary(returns)}
    row["worst_month"], row["worst_month_date"] = worst_month(returns)
    row["es90"], row["es90_n_tail"] = expected_shortfall(returns, level=0.90)
    row["mean_cost_annual"] = 12 * lam * cost.mean()
    row["mean_cost_intra_annual"] = 12 * lam * cost_intra.mean()
    formations = prev_date.reindex(pd.DatetimeIndex(months)).to_numpy()
    frame = turnover_exposure.reindex(formations)
    row["turnover_annual"] = 12 * lam * frame["turnover"].mean()
    row["mean_gross_exposure"] = lam * frame["gross_exposure"].mean()
    row["mean_scale"] = frame["mean_scale"].mean()
    return row
