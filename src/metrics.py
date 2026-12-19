"""Performance metrics for the FX carry project (conventions P1.3).

All inputs are monthly excess returns (log), dated by realization month-end.
No risk-free rate is subtracted: forward returns are already excess returns.
Cumulative returns and drawdowns are additive (sums of log returns), not
compounded.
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
