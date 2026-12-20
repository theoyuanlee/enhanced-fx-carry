"""Statistical tests and diagnostics for the FX carry project.

Stage 2 adds the time-series diagnostics used to compare daily and monthly
volatility (notebook 03, Step 6b): the Lo-MacKinlay (1988) variance ratio with
its heteroskedasticity-robust statistic, sample autocorrelations, lead-lag
cross-correlations and the monthly-to-daily variance ratio.

Regressions and their standard errors are added from Stage 3 onward.

Every function takes a return series that is already restricted to one
contiguous subperiod: the caller splits the sample, so that no overlapping sum
or lag ever crosses a subperiod boundary.
"""

import math

import numpy as np
import pandas as pd


def normal_two_sided_p(z):
    """Two-sided p-value of a standard normal statistic: P(|Z| > |z|) = erfc(|z| / sqrt(2))."""
    if z is None or not np.isfinite(z):
        return np.nan
    return math.erfc(abs(z) / math.sqrt(2.0))


def variance_ratio(returns, q):
    """Lo-MacKinlay (1988) variance ratio VR(q) and its robust z*(q).

    VR(q) = Var(sum of q consecutive daily returns) / (q * Var(daily return)).
    Under a random walk (uncorrelated returns) VR(q) = 1. VR(q) < 1 means daily
    moves partly reverse within q days (negative autocorrelation in total).

    Estimator (overlapping q-day sums, Lo and MacKinlay 1988, with their
    small-sample correction):
      mu   = mean of r_d, T = number of daily returns
      s2_a = sum (r_d - mu)^2 / (T - 1)
      s2_c = sum_{d=q..T} (r_d + ... + r_{d-q+1} - q mu)^2 / m,  m = q (T - q + 1)(1 - q / T)
      VR   = s2_c / s2_a
    Heteroskedasticity-robust statistic:
      delta(j) = sum_{d>j} (r_d - mu)^2 (r_{d-j} - mu)^2 / [sum_d (r_d - mu)^2]^2
      theta(q) = sum_{j=1}^{q-1} [2 (q - j) / q]^2 delta(j)
      z*       = (VR - 1) / sqrt(theta),  approximately N(0, 1) under the null.

    Input: returns, a Series of daily returns from ONE contiguous subperiod
    (missing values are dropped first); q, the horizon in days.
    Output: dict with n_days, vr, z_star, p_value (two-sided).
    Timing: a descriptive statistic of past returns; not used in any signal.
    """
    r = pd.Series(returns).dropna().to_numpy(dtype=float)
    n = len(r)
    if n <= 2 * q:
        return {"n_days": n, "vr": np.nan, "z_star": np.nan, "p_value": np.nan}
    mu = r.mean()
    dev = r - mu
    s2_a = (dev**2).sum() / (n - 1)
    q_sums = np.convolve(r, np.ones(q), mode="valid")  # n - q + 1 overlapping sums
    m = q * (n - q + 1) * (1.0 - q / n)
    s2_c = ((q_sums - q * mu) ** 2).sum() / m
    vr = s2_c / s2_a
    sq = dev**2
    denominator = sq.sum() ** 2
    theta = 0.0
    for j in range(1, q):
        delta_j = (sq[j:] * sq[:-j]).sum() / denominator
        theta += (2.0 * (q - j) / q) ** 2 * delta_j
    z_star = (vr - 1.0) / math.sqrt(theta) if theta > 0 else np.nan
    return {"n_days": n, "vr": vr, "z_star": z_star, "p_value": normal_two_sided_p(z_star)}


def autocorrelations(returns, max_lag=21):
    """Sample autocorrelations rho(1..max_lag) with the approximate +-2/sqrt(T) band.

    rho(j) = sum_{d>j} (r_d - mu)(r_{d-j} - mu) / sum_d (r_d - mu)^2 (the
    standard estimator, one common mean and variance).
    Input: daily returns of ONE contiguous subperiod (missing values dropped).
    Output: DataFrame with columns lag, autocorrelation, band (2 / sqrt(T)), n_days.
    The band is the iid approximation; it is too narrow when volatility clusters.
    """
    r = pd.Series(returns).dropna().to_numpy(dtype=float)
    n = len(r)
    dev = r - r.mean()
    denominator = (dev**2).sum()
    rows = []
    for lag in range(1, max_lag + 1):
        rho = (dev[lag:] * dev[:-lag]).sum() / denominator if n > lag else np.nan
        rows.append({"lag": lag, "autocorrelation": rho, "band": 2.0 / math.sqrt(n) if n else np.nan, "n_days": n})
    return pd.DataFrame(rows)


def lead_lag_correlations(first, second, lags=(-2, -1, 0, 1, 2)):
    """Cross-correlations corr(first_d, second_{d+lag}) for each lag.

    Inputs: two daily return Series on the same date index, from ONE contiguous
    subperiod. lag = +1 pairs day d of `first` with day d+1 of `second`.
    Under asynchronous closing snapshots, where `second` is snapped earlier in
    the day than `first`, part of first's day-d move appears in second's day-d+1
    return, which gives a positive correlation at lag +1.
    Output: DataFrame with columns lag, correlation, n_days, band (2 / sqrt(n)).
    """
    aligned = pd.concat([pd.Series(first), pd.Series(second)], axis=1, keys=["first", "second"])
    rows = []
    for lag in lags:
        pair = pd.concat([aligned["first"], aligned["second"].shift(-lag)], axis=1).dropna()
        n = len(pair)
        corr = pair.iloc[:, 0].corr(pair.iloc[:, 1]) if n > 2 else np.nan
        rows.append({"lag": lag, "correlation": corr, "n_days": n, "band": 2.0 / math.sqrt(n) if n else np.nan})
    return pd.DataFrame(rows)


def monthly_to_daily_variance_ratio(monthly_returns, daily_returns):
    """Ratio of monthly to daily-implied variance: 12 Var(monthly) / (252 Var(daily)).

    Inputs: monthly returns and the daily returns of the same holdings over the
    same months (sample variances, ddof = 1).
    Output: float. Comparable with VR(21): a value below 1 means sqrt(252) x
    daily volatility overstates the volatility of monthly returns.
    """
    monthly = pd.Series(monthly_returns).dropna()
    daily = pd.Series(daily_returns).dropna()
    return 12.0 * monthly.var(ddof=1) / (252.0 * daily.var(ddof=1))
