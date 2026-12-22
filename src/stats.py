"""Statistical tests and diagnostics for the FX carry project.

Stage 2 adds the time-series diagnostics used to compare daily and monthly
volatility (notebook 03, Step 6b): the Lo-MacKinlay (1988) variance ratio with
its heteroskedasticity-robust statistic, sample autocorrelations, lead-lag
cross-correlations and the monthly-to-daily variance ratio.

Stage 3 adds the regression tools (decision D3.10: hand-written so that every
line can be followed; statsmodels is used only to verify them in sanity checks):
- OLS, Newey-West standard errors and the lag rule (D3.7);
- Fama-MacBeth regressions with Newey-West standard errors on the coefficient
  series;
- one-way and two-way clustered standard errors (Cameron, Gelbach and Miller
  2011) and the restricted wild cluster bootstrap with Webb weights;
- expanding-window out-of-sample forecasts, R2_OOS, the Clark-West test and
  the QLIKE loss (D3.8);
- Benjamini-Hochberg q-values and Holm-adjusted p-values (D3.9);
- the one function where predictors dated t meet targets dated t+1 (D1.12).
Stage 3b adds the test-log writer used by notebooks 06 and 07 (P3.15).
Stage 4 adds the strategy comparison tests (D4.9, D4.11): the circular block
bootstrap index paths, the Ledoit-Wolf (2008) Sharpe difference test, a paired
bootstrap for any difference statistic (ES95 and drawdown at matched
volatility) and the deflated Sharpe ratio.
Stage 5 moves the notebook 08 comparison and verdict code here (D5.11, P5.1),
unchanged in logic: the per-path ES95, drawdown and matched-volatility helpers,
`compare_strategies` and the D4.10 verdict rule `claim_verdict`; and adds the
LASSO / Elastic Net forecasting tools of notebook 10 (D5.7, D5.8).

The Stage 2 diagnostics take a return series that is already restricted to one
contiguous subperiod: the caller splits the sample, so that no overlapping sum
or lag ever crosses a subperiod boundary.
"""

import math
from pathlib import Path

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


# ---------------------------------------------------------------------------
# Stage 3: OLS and standard errors (decision D3.7)
# ---------------------------------------------------------------------------
def add_constant(X):
    """Return X as a DataFrame with a first column `const` of ones."""
    X = pd.DataFrame(X).copy()
    X.insert(0, "const", 1.0)
    return X


def ols(y, X):
    """Ordinary least squares of y on X: beta = (X'X)^-1 X'y.

    Inputs: y (Series or array, length N); X (DataFrame, N x K). X must already
    contain the constant if one is wanted (`add_constant`).
    Output: dict with params (Series), fitted, residuals (numpy arrays), r2
    (1 - SSR / total sum of squares around the mean of y), n, k, xtx_inv.
    """
    X = pd.DataFrame(X)
    y_values = np.asarray(y, dtype=float)
    X_values = X.to_numpy(dtype=float)
    xtx_inv = np.linalg.inv(X_values.T @ X_values)
    beta = xtx_inv @ (X_values.T @ y_values)
    fitted = X_values @ beta
    residuals = y_values - fitted
    total = np.sum((y_values - y_values.mean()) ** 2)
    r2 = 1.0 - np.sum(residuals**2) / total if total > 0 else np.nan
    return {"params": pd.Series(beta, index=X.columns), "fitted": fitted, "residuals": residuals,
            "r2": r2, "n": len(y_values), "k": X_values.shape[1], "xtx_inv": xtx_inv}


def newey_west_lag(n_obs):
    """Newey-West lag rule L = floor(4 (T / 100)^(2/9)) (D3.7). E.g. T = 137 -> 4, T = 90 -> 3."""
    return int(math.floor(4.0 * (n_obs / 100.0) ** (2.0 / 9.0)))


def newey_west_cov(X, residuals, lag):
    """Newey-West (Bartlett kernel) covariance matrix of OLS coefficients.

    V = (X'X)^-1 S (X'X)^-1, with s_t = x_t u_t and
    S = sum_t s_t s_t' + sum_{l=1..L} (1 - l / (L + 1)) sum_t (s_t s_{t-l}' + s_{t-l} s_t').
    Rows of X must be in time order; consecutive rows are treated as adjacent
    (a gap in the months is not filled). No small-sample correction.
    """
    X_values = np.asarray(X, dtype=float)
    scores = X_values * np.asarray(residuals, dtype=float)[:, None]
    S = scores.T @ scores
    for l in range(1, lag + 1):
        weight = 1.0 - l / (lag + 1.0)
        gamma = scores[l:].T @ scores[:-l]
        S += weight * (gamma + gamma.T)
    xtx_inv = np.linalg.inv(X_values.T @ X_values)
    return xtx_inv @ S @ xtx_inv


def newey_west_se(X, residuals, lag):
    """Newey-West standard errors (square roots of the diagonal of `newey_west_cov`).

    Output: Series indexed like the columns of X (numpy array if X is an array).
    """
    se = np.sqrt(np.diag(newey_west_cov(X, residuals, lag)))
    return pd.Series(se, index=X.columns) if isinstance(X, pd.DataFrame) else se


def regression_table(fit, se, lag_note=""):
    """Coefficient table: estimate, se, t, p (two-sided, standard normal, P3.10)."""
    table = pd.DataFrame({"estimate": fit["params"], "se": np.asarray(se, dtype=float)})
    table["t"] = table["estimate"] / table["se"]
    table["p"] = [normal_two_sided_p(t) for t in table["t"]]
    table["se_method"] = lag_note
    return table


def mean_with_newey_west(series, lag=None):
    """Mean of a series and its Newey-West standard error (regression on a constant).

    Output: dict mean, se, t, p (two-sided normal), n, lag. The lag defaults to
    the D3.7 rule for the series length.
    """
    values = pd.Series(series).dropna().to_numpy(dtype=float)
    n = len(values)
    lag = newey_west_lag(n) if lag is None else lag
    ones = np.ones((n, 1))
    mean = values.mean()
    se = float(np.sqrt(newey_west_cov(ones, values - mean, lag)[0, 0]))
    t = mean / se if se > 0 else np.nan
    return {"mean": mean, "se": se, "t": t, "p": normal_two_sided_p(t), "n": n, "lag": lag}


def fama_macbeth(panel, target, regressors, min_obs=8, date_col="date"):
    """Fama-MacBeth regressions: one cross-sectional OLS per month, then the time-series mean.

    Inputs: panel (long; one row per currency and month, with `date_col`,
    `target` and the `regressors`); min_obs = minimum number of currencies
    with the target and all regressors (otherwise the month is skipped).
    Each month: target on a constant and the regressors (complete cases).
    Output: dict
    - coefficients: DataFrame (month x [const, regressors, n]);
    - summary: DataFrame per coefficient: mean, se (Newey-West on the
      coefficient series, lag by the D3.7 rule for the number of months), t,
      p (two-sided normal), n_months, avg_cross_section, lag.
    Timing: `date_col` is whatever date the caller pairs on; the caller
    documents whether it is the formation or the realization month.
    """
    rows = []
    for date, month in panel.groupby(date_col):
        month = month.dropna(subset=[target, *regressors])
        if len(month) < max(min_obs, len(regressors) + 2):
            continue
        fit = ols(month[target], add_constant(month[regressors]))
        rows.append({date_col: date, **fit["params"].to_dict(), "n": len(month)})
    coefficients = pd.DataFrame(rows).set_index(date_col).sort_index()
    summary = []
    for name in ["const", *regressors]:
        stats = mean_with_newey_west(coefficients[name])
        summary.append({"coefficient": name, "mean": stats["mean"], "se": stats["se"], "t": stats["t"], "p": stats["p"],
                        "n_months": stats["n"], "avg_cross_section": coefficients["n"].mean(), "lag": stats["lag"]})
    return {"coefficients": coefficients, "summary": pd.DataFrame(summary).set_index("coefficient")}


def cluster_cov(X, residuals, groups):
    """One-way cluster-robust covariance of OLS coefficients.

    V = c (X'X)^-1 [sum_g (X_g' u_g)(X_g' u_g)'] (X'X)^-1, with the usual
    small-sample factor c = G / (G - 1) x (N - 1) / (N - K) (G clusters,
    N observations, K coefficients).
    """
    X_values = np.asarray(X, dtype=float)
    scores = X_values * np.asarray(residuals, dtype=float)[:, None]
    codes, uniques = pd.factorize(pd.Series(groups).astype(str).to_numpy())
    cluster_sums = np.zeros((len(uniques), X_values.shape[1]))
    np.add.at(cluster_sums, codes, scores)
    meat = cluster_sums.T @ cluster_sums
    n, k, g = X_values.shape[0], X_values.shape[1], len(uniques)
    factor = g / (g - 1.0) * (n - 1.0) / (n - k)
    xtx_inv = np.linalg.inv(X_values.T @ X_values)
    return factor * xtx_inv @ meat @ xtx_inv


def two_way_cluster_se(X, residuals, g1, g2):
    """Two-way clustered standard errors (Cameron, Gelbach and Miller 2011).

    V = V_g1 + V_g2 - V_(g1 x g2), each a one-way cluster covariance
    (`cluster_cov`); the last term clusters on the intersection (here
    currency x month, i.e. single observations). V can have a negative
    diagonal element in small samples; that standard error is then NaN.
    Output: Series of standard errors (indexed like X's columns).
    """
    intersection = pd.Series(g1).astype(str).to_numpy() + "|" + pd.Series(g2).astype(str).to_numpy()
    V = cluster_cov(X, residuals, g1) + cluster_cov(X, residuals, g2) - cluster_cov(X, residuals, intersection)
    diagonal = np.diag(V)
    se = np.where(diagonal > 0, np.sqrt(np.abs(diagonal)), np.nan)
    return pd.Series(se, index=X.columns) if isinstance(X, pd.DataFrame) else se


WEBB_WEIGHTS = np.array([-math.sqrt(1.5), -1.0, -math.sqrt(0.5), math.sqrt(0.5), 1.0, math.sqrt(1.5)])


def wild_cluster_bootstrap_p(y, X, test_column, clusters, n_boot=999, seed=20261220):
    """Restricted wild cluster bootstrap p-value for H0: coefficient on `test_column` = 0.

    Steps (Cameron, Gelbach and Miller 2008; Webb six-point weights):
    1. Unrestricted OLS: t0 = beta / cluster se (clusters = currency).
    2. Restricted OLS without `test_column` (the null imposed): fitted values
       y_r and residuals u_r.
    3. For b = 1..n_boot: draw one Webb weight v_g per cluster (+-sqrt(1/2),
       +-1, +-sqrt(3/2), each with probability 1/6), build
       y* = y_r + v_g u_r, re-estimate the unrestricted model and its
       cluster t-statistic t*_b.
    4. p = share of b with |t*_b| >= |t0| (two-sided).
    Inputs: y, X (DataFrame with the constant or the fixed effects already
    included), test_column, clusters (array), n_boot, seed (fixed, 20261220).
    Output: dict t_stat, p_value, n_boot, n_clusters.
    """
    X = pd.DataFrame(X)
    y_values = np.asarray(y, dtype=float)
    X_values = X.to_numpy(dtype=float)
    j = list(X.columns).index(test_column)
    full = ols(y_values, X)
    t0 = full["params"].iloc[j] / math.sqrt(cluster_cov(X_values, full["residuals"], clusters)[j, j])
    restricted = ols(y_values, X.drop(columns=[test_column]))
    codes, uniques = pd.factorize(pd.Series(clusters).astype(str).to_numpy())
    rng = np.random.default_rng(seed)
    projector = full["xtx_inv"] @ X_values.T
    t_stars = np.empty(n_boot)
    for b in range(n_boot):
        v = rng.choice(WEBB_WEIGHTS, size=len(uniques))[codes]
        y_star = restricted["fitted"] + v * restricted["residuals"]
        beta_star = projector @ y_star
        u_star = y_star - X_values @ beta_star
        t_stars[b] = beta_star[j] / math.sqrt(cluster_cov(X_values, u_star, clusters)[j, j])
    return {"t_stat": t0, "p_value": float(np.mean(np.abs(t_stars) >= abs(t0))), "n_boot": n_boot, "n_clusters": len(uniques)}


# ---------------------------------------------------------------------------
# Stage 3: out-of-sample forecasts and tests (decision D3.8, P3.8)
# ---------------------------------------------------------------------------
def expanding_window_forecasts(data, target, regressors, min_train=60):
    """Expanding-window OLS forecasts of the target (P3.8).

    Input: data indexed by REALIZATION month-end (target dated t+1, predictors
    dated t, already paired by `pair_predictors_with_targets`), sorted, with
    the target and regressor columns. Rows with any missing value are dropped.
    For each row with realization date R = t+1: fit target on a constant and
    the regressors using all rows with realization date < R (i.e. targets
    realized by t), if there are at least `min_train` of them, and forecast the
    target of R from that row's predictors (known at t).
    Output: DataFrame indexed by realization date with forecast, resid_var
    (training residual variance SSR / (n - k)) and n_train.
    """
    complete = data.dropna(subset=[target, *regressors]).sort_index()
    rows = []
    for realization_date in complete.index:
        train = complete[complete.index < realization_date]
        if len(train) < min_train:
            continue
        fit = ols(train[target], add_constant(train[regressors]))
        x_new = np.concatenate([[1.0], complete.loc[realization_date, regressors].to_numpy(dtype=float)])
        resid_var = np.sum(fit["residuals"] ** 2) / (fit["n"] - fit["k"])
        rows.append({"realization_date": realization_date, "forecast": float(x_new @ fit["params"].to_numpy()),
                     "resid_var": resid_var, "n_train": len(train)})
    return pd.DataFrame(rows).set_index("realization_date")


def oos_r2(y, forecast_model, forecast_benchmark):
    """Out-of-sample R2 = 1 - sum (y - f_model)^2 / sum (y - f_benchmark)^2.

    Positive: the model has a lower mean squared forecast error than the benchmark.
    """
    y, fm, fb = (np.asarray(v, dtype=float) for v in (y, forecast_model, forecast_benchmark))
    return 1.0 - np.sum((y - fm) ** 2) / np.sum((y - fb) ** 2)


def clark_west(y, forecast_benchmark, forecast_model, lag):
    """Clark-West (2007) test of equal accuracy for nested models (one-sided).

    f_{t+1} = (y - f_b)^2 - [(y - f_m)^2 - (f_b - f_m)^2]; regress f on a
    constant with a Newey-West standard error (Bartlett, `lag`). The adjustment
    term (f_b - f_m)^2 removes the noise the larger model adds by estimating
    parameters that are zero under the null. H1: mean f > 0 (the larger model
    is more accurate). p = P(Z > t).
    Output: dict mean, se, t, p_one_sided, n.
    """
    y, fb, fm = (np.asarray(v, dtype=float) for v in (y, forecast_benchmark, forecast_model))
    f = (y - fb) ** 2 - ((y - fm) ** 2 - (fb - fm) ** 2)
    stats = mean_with_newey_west(f, lag=lag)
    p_one_sided = 0.5 * math.erfc(stats["t"] / math.sqrt(2.0)) if np.isfinite(stats["t"]) else np.nan
    return {"mean": stats["mean"], "se": stats["se"], "t": stats["t"], "p_one_sided": p_one_sided, "n": stats["n"]}


def qlike(realized_variance, forecast_variance):
    """QLIKE loss per period: L = RV^2 / h - log(RV^2 / h) - 1 (>= 0, 0 when h = RV^2).

    Inputs: realized variance and forecast variance (same units). Output:
    array of losses; average it over the window. QLIKE is robust to noise in
    the realized-variance proxy (Patton 2011) and penalizes under-prediction
    of variance more than over-prediction.
    """
    ratio = np.asarray(realized_variance, dtype=float) / np.asarray(forecast_variance, dtype=float)
    return ratio - np.log(ratio) - 1.0


# ---------------------------------------------------------------------------
# Stage 3: multiple testing (decision D3.9)
# ---------------------------------------------------------------------------
def benjamini_hochberg_q(p_values):
    """Benjamini-Hochberg (1995) q-values.

    Sort the m p-values, q_(i) = min_{j >= i} p_(j) m / j, capped at 1. A test
    "survives" at false discovery rate alpha if q <= alpha. NaN p-values are
    ignored (their q is NaN, and they do not count in m).
    """
    p = np.asarray(p_values, dtype=float)
    q = np.full(len(p), np.nan)
    valid = np.flatnonzero(np.isfinite(p))
    m = len(valid)
    if m == 0:
        return q
    order = valid[np.argsort(p[valid])]
    scaled = p[order] * m / np.arange(1, m + 1)
    q[order] = np.minimum(np.minimum.accumulate(scaled[::-1])[::-1], 1.0)
    return q


def holm_adjusted_p(p_values):
    """Holm (1979) step-down adjusted p-values (family-wise error rate).

    Sort the m p-values, adj_(i) = max_{j <= i} min(1, (m - j + 1) p_(j)).
    NaN p-values are ignored.
    """
    p = np.asarray(p_values, dtype=float)
    adjusted = np.full(len(p), np.nan)
    valid = np.flatnonzero(np.isfinite(p))
    m = len(valid)
    if m == 0:
        return adjusted
    order = valid[np.argsort(p[valid])]
    scaled = np.minimum(1.0, (m - np.arange(m)) * p[order])
    adjusted[order] = np.maximum.accumulate(scaled)
    return adjusted


# ---------------------------------------------------------------------------
# Stage 3: the pairing of predictors (dated t) with targets (dated t+1), D1.12
# ---------------------------------------------------------------------------
def pair_predictors_with_targets(predictors, targets, calendar, keys=()):
    """Pair predictors dated t with targets dated t+1 (D1.12). The ONLY such pairing in Stage 3.

    Example (outline Section 5.6): a predictor formed at the close of
    2015-01-30 (formation_date 2015-01-30) is paired with the outcome realized
    over February 2015, dated 2015-02-27 (realization_date).
    Inputs
    - predictors: long DataFrame with a `formation_date` column (and the key
      columns, e.g. currency or portfolio);
    - targets: long DataFrame with a `realization_date` column (and the keys);
    - calendar: month-end calendar. t+1 is the NEXT CALENDAR DATE after t,
      never the next available row, so a missing month is never skipped over.
    Predictors whose t+1 lies outside the calendar (the end-June 2021 signals,
    D0.2) or that have no target are dropped (inner join).
    Output: merged DataFrame with formation_date and realization_date.
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    paired = predictors[predictors["formation_date"].isin(next_date.index)].copy()
    paired["realization_date"] = next_date.reindex(paired["formation_date"]).to_numpy()
    paired = paired.merge(targets, on=["realization_date", *keys], how="inner", validate="one_to_one")
    step = calendar.get_indexer(paired["realization_date"]) - calendar.get_indexer(paired["formation_date"])
    if not (step == 1).all():
        raise ValueError("pairing error: a realization date is not the next calendar month-end")
    return paired


# ---------------------------------------------------------------------------
# Stage 3b: the test log (decision D3.9, D3.18, P3.15)
# ---------------------------------------------------------------------------
TEST_LOG_PATH = Path(__file__).resolve().parent.parent / "outputs" / "tables" / "test_log.csv"
TEST_LOG_COLUMNS = ["test_id", "hypothesis", "family", "notebook", "target", "feature", "group_or_portfolio", "spec",
                    "tested_coefficient", "sample_period", "n_months", "avg_cross_section", "estimate", "se", "se_method",
                    "statistic", "p_value", "bh_q", "holm_p", "oos_r2_full", "oos_r2_disc", "oos_r2_val", "origin",
                    "mechanism", "mechanism_note"]
# round_trip keeps every digit of the rows already in the file; only empty cells are missing
TEST_LOG_READ = {"float_precision": "round_trip", "keep_default_na": False, "na_values": [""]}


def read_test_log(path=TEST_LOG_PATH):
    """Read test_log.csv exactly as written (every digit kept; only empty cells are NaN)."""
    if not Path(path).exists():
        return pd.DataFrame(columns=TEST_LOG_COLUMNS)
    return pd.read_csv(path, **TEST_LOG_READ)


def write_test_log_rows(rows, notebook, path=TEST_LOG_PATH):
    """Replace one notebook's rows in test_log.csv and renumber the test IDs (P3.15).

    Inputs: `rows`, a DataFrame or list of dicts with the TEST_LOG_COLUMNS
    except test_id (missing columns are left empty); `notebook`, the producing
    notebook's name. Steps:
    1. read the log and drop every existing row of `notebook`;
    2. append the new rows; columns not in TEST_LOG_COLUMNS (for example the
       Stage 3 `tier` and `bh_q_core_only`, removed by D3.18) are dropped;
    3. sort stably by notebook, then family, then the order in which the rows
       were written, and renumber test_id as S3-0001, S3-0002, ...
    The other notebooks' rows keep every value (their IDs change only if the
    number of rows sorted before them changes). Returns the full log written.
    """
    new_rows = pd.DataFrame(rows).copy()
    new_rows["notebook"] = notebook
    existing = read_test_log(path)
    kept = existing[existing["notebook"] != notebook]
    combined = pd.concat([kept.reindex(columns=TEST_LOG_COLUMNS), new_rows.reindex(columns=TEST_LOG_COLUMNS)], ignore_index=True)
    combined["_row_order"] = np.arange(len(combined))
    combined = combined.sort_values(["notebook", "family", "_row_order"], kind="stable").drop(columns="_row_order")
    combined["test_id"] = [f"S3-{i:04d}" for i in range(1, len(combined) + 1)]
    combined = combined.reset_index(drop=True)[TEST_LOG_COLUMNS]
    combined.to_csv(path, index=False)
    return combined


# ---------------------------------------------------------------------------
# Stage 4: strategy comparison tests (D4.9, D4.11)
# ---------------------------------------------------------------------------
def circular_block_indices(n_obs, block_length, n_boot, seed):
    """Index paths of the circular block bootstrap (Politis and Romano 1992), P4.17.

    Each path joins l = ceil(n_obs / block_length) blocks of block_length
    consecutive indices; each block starts at a uniformly drawn index and wraps
    around the end of the sample. Output: integer array (n_boot, l * block_length).
    The same (n_obs, block_length, n_boot, seed) always gives the same paths,
    so every test on series of the same length uses identical resamples.
    """
    rng = np.random.default_rng(seed)
    n_blocks = math.ceil(n_obs / block_length)
    starts = rng.integers(0, n_obs, size=(n_boot, n_blocks))
    paths = (starts[:, :, None] + np.arange(block_length)[None, None, :]) % n_obs
    return paths.reshape(n_boot, n_blocks * block_length)


def long_run_covariance(u, lag):
    """Newey-West (Bartlett) long-run covariance of the rows of u (T x m), demeaned.

    Psi = Gamma_0 + sum_{j=1..L} (1 - j / (L + 1)) (Gamma_j + Gamma_j'),
    Gamma_j = (1 / T) sum_t (u_t - u_bar)(u_{t-j} - u_bar)'. With lag 0 this is
    the iid covariance (divisor T).
    """
    u = np.asarray(u, dtype=float)
    centered = u - u.mean(axis=0)
    n = len(centered)
    psi = centered.T @ centered / n
    for j in range(1, lag + 1):
        gamma = centered[j:].T @ centered[:-j] / n
        psi += (1.0 - j / (lag + 1.0)) * (gamma + gamma.T)
    return psi


def _sharpe_difference_and_gradient(u_bar):
    """Delta = a / sqrt(c - a^2) - b / sqrt(d - b^2) and its gradient (Ledoit and Wolf 2008).

    u_bar: array (..., 4) of the means of (r1, r2, r1^2, r2^2). Works on the
    last axis, so one call handles every bootstrap path.
    """
    a, b, c, d = (u_bar[..., i] for i in range(4))
    var1, var2 = c - a**2, d - b**2
    delta = a / np.sqrt(var1) - b / np.sqrt(var2)
    gradient = np.stack([c / var1**1.5, -d / var2**1.5, -a / (2.0 * var1**1.5), b / (2.0 * var2**1.5)], axis=-1)
    return delta, gradient


def ledoit_wolf_sharpe_test(r1, r2, block_length=6, n_boot=4999, seed=20261220, lag=None, paths=None):
    """Ledoit-Wolf (2008) studentized circular block bootstrap test of equal Sharpe ratios (P4.17).

    Inputs: r1 (variant) and r2 (baseline), monthly returns on IDENTICAL months
    (arrays or Series of equal length, in time order). lag: Newey-West lag of
    the original-sample covariance (default: D3.7 rule for T). paths: optional
    precomputed circular_block_indices (otherwise drawn from the seed).
    Original sample: u_t = (r1, r2, r1^2, r2^2); Delta = f(u_bar) (monthly
    Sharpe difference); se = sqrt(grad' Psi grad / T), Psi the Bartlett
    long-run covariance (LW use a prewhitened quadratic-spectral kernel; the
    Bartlett kernel keeps one HAC method across the project).
    Bootstrap path j: Delta*, and se* from Psi* = (1/l) sum_blocks zeta zeta',
    zeta = b^(-1/2) sum_{t in block} (u*_t - u_bar*), divided by the path length.
    p = (1 + #{|Delta* - Delta| / se* >= |Delta| / se}) / (B + 1), two-sided.
    Output: dict delta (monthly), delta_annual (x sqrt(12)), se, se_annual,
    p_value, n, lag, block_length, n_boot, seed, sharpe1, sharpe2 (monthly).
    """
    r1, r2 = np.asarray(r1, dtype=float), np.asarray(r2, dtype=float)
    n = len(r1)
    lag = newey_west_lag(n) if lag is None else lag
    u = np.column_stack([r1, r2, r1**2, r2**2])
    delta, gradient = _sharpe_difference_and_gradient(u.mean(axis=0))
    # the quadratic form can be a tiny negative number by rounding when the two series are identical
    se = float(np.sqrt(max(gradient @ long_run_covariance(u, lag) @ gradient / n, 0.0)))
    if paths is None:
        paths = circular_block_indices(n, block_length, n_boot, seed)
    u_star = u[paths]                                     # (B, L, 4)
    n_star = u_star.shape[1]
    u_bar_star = u_star.mean(axis=1)                      # (B, 4)
    delta_star, gradient_star = _sharpe_difference_and_gradient(u_bar_star)
    blocks = (u_star - u_bar_star[:, None, :]).reshape(len(paths), n_star // block_length, block_length, 4)
    zeta = blocks.sum(axis=2) / np.sqrt(block_length)     # (B, l, 4)
    psi_star = np.einsum("bli,blj->bij", zeta, zeta) / zeta.shape[1]
    se_star = np.sqrt(np.maximum(np.einsum("bi,bij,bj->b", gradient_star, psi_star, gradient_star) / n_star, 0.0))
    if se == 0 or delta == 0:
        p_value = 1.0   # identical series: no difference to test
    else:
        exceed = np.abs(delta_star - delta) / se_star >= abs(delta) / se
        p_value = (1.0 + exceed.sum()) / (len(paths) + 1.0)
    sharpe1 = r1.mean() / np.sqrt(np.mean(r1**2) - r1.mean() ** 2)
    sharpe2 = r2.mean() / np.sqrt(np.mean(r2**2) - r2.mean() ** 2)
    return {"delta": float(delta), "delta_annual": float(delta) * math.sqrt(12.0), "se": se, "se_annual": se * math.sqrt(12.0),
            "p_value": float(p_value), "n": n, "lag": lag, "block_length": block_length, "n_boot": len(paths), "seed": seed,
            "sharpe1": float(sharpe1), "sharpe2": float(sharpe2)}


def bootstrap_difference(r1, r2, statistic, block_length=6, n_boot=4999, seed=20261220, paths=None):
    """Paired circular block bootstrap of a difference statistic (P4.18).

    Inputs: r1, r2 monthly data on identical months, each of shape (T,) or
    (T, m) (several columns per month, e.g. gross and net returns, resampled
    together); statistic(x1, x2), a function of two arrays of shape (paths, T)
    or (paths, T, m) returning one value per path (vectorized, so that all
    paths are evaluated at once). The same index paths resample both series
    (paired), so any quantity inside the statistic (e.g. the matched-volatility
    factor) is recomputed in every path.
    Output: dict estimate (statistic on the original sample), p_value
    = (1 + #{|stat* - estimate| >= |estimate|}) / (B + 1) (two-sided, centred),
    ci90_low and ci90_high (5th and 95th percentiles of stat*), n,
    block_length, n_boot, seed.
    """
    r1, r2 = np.asarray(r1, dtype=float), np.asarray(r2, dtype=float)
    estimate = float(statistic(r1[None, :], r2[None, :])[0])
    if paths is None:
        paths = circular_block_indices(len(r1), block_length, n_boot, seed)
    stat_star = np.asarray(statistic(r1[paths], r2[paths]), dtype=float)
    if estimate == 0:
        p_value = 1.0
    else:
        p_value = (1.0 + np.sum(np.abs(stat_star - estimate) >= abs(estimate))) / (len(paths) + 1.0)
    return {"estimate": estimate, "p_value": float(p_value), "ci90_low": float(np.percentile(stat_star, 5)),
            "ci90_high": float(np.percentile(stat_star, 95)), "n": len(r1), "block_length": block_length,
            "n_boot": len(paths), "seed": seed}


def deflated_sharpe_ratio(returns, n_trials, sharpe_variance):
    """Deflated Sharpe ratio (Bailey and Lopez de Prado 2014), P4.21. Information only.

    DSR = Phi( (SR - SR_0) sqrt(T - 1) / sqrt(1 - g3 SR + (g4 - 1) / 4 SR^2) ),
    SR_0 = sqrt(V) [ (1 - gamma) Phi^-1(1 - 1/N) + gamma Phi^-1(1 - 1/(N e)) ].
    Inputs: monthly returns; n_trials N (running total of variant_log.csv);
    sharpe_variance V (cross-sectional variance of the monthly Sharpe ratios of
    the trials). SR is the monthly (not annualized) Sharpe ratio (sample sd,
    ddof = 1); g3 and g4 are the sample skewness and non-excess kurtosis from
    population moments (divisor T); gamma is the Euler-Mascheroni constant.
    Output: dict dsr, sr_monthly, sr0, skew, kurtosis, n.
    """
    from statistics import NormalDist
    values = pd.Series(returns).dropna().to_numpy(dtype=float)
    n = len(values)
    sharpe = values.mean() / values.std(ddof=1)
    centered = values - values.mean()
    m2 = np.mean(centered**2)
    skew = np.mean(centered**3) / m2**1.5
    kurtosis = np.mean(centered**4) / m2**2
    normal = NormalDist()
    euler_gamma = 0.5772156649015329
    sr0 = math.sqrt(sharpe_variance) * ((1 - euler_gamma) * normal.inv_cdf(1 - 1 / n_trials)
                                        + euler_gamma * normal.inv_cdf(1 - 1 / (n_trials * math.e)))
    denominator = math.sqrt(1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2)
    dsr = normal.cdf((sharpe - sr0) * math.sqrt(n - 1) / denominator)
    return {"dsr": dsr, "sr_monthly": sharpe, "sr0": sr0, "skew": skew, "kurtosis": kurtosis, "n": n}


# ---------------------------------------------------------------------------
# Stage 5 housekeeping: strategy comparison and verdict helpers (D5.11, P5.1)
# Moved from notebook 08 without any change in logic.
# ---------------------------------------------------------------------------
BOOT_BLOCK, BOOT_N, BOOT_SEED = 6, 4999, 20261220   # D4.9, P4.17: b = 6, B = 4,999, seed 20261220


def bootstrap_paths_cache(block_length=BOOT_BLOCK, n_boot=BOOT_N, seed=BOOT_SEED):
    """Return a function paths_for(n_obs) that caches circular_block_indices per length (P4.18).

    Every test with the same number of months uses the same index paths, so
    results are comparable across variants. Output: the cached function.
    """
    cache = {}

    def paths_for(n_obs):
        if n_obs not in cache:
            cache[n_obs] = circular_block_indices(n_obs, block_length, n_boot, seed)
        return cache[n_obs]

    return paths_for


def es95_rows(x):
    """ES95 of each row (path) of x (..., T): mean of the worst ceil(0.05 T) values (as metrics.expected_shortfall)."""
    n_tail = math.ceil(0.05 * x.shape[-1])
    return np.sort(x, axis=-1)[..., :n_tail].mean(axis=-1)


def mdd_rows(x):
    """Maximum drawdown of the additive cumulative return of each row of x (..., T), peak starting at 0 (as metrics.max_drawdown)."""
    cumulative = np.cumsum(x, axis=-1)
    peak = np.maximum(np.maximum.accumulate(cumulative, axis=-1), 0.0)
    return -(cumulative - peak).min(axis=-1)


def matched_lambda_rows(x1, x2):
    """Matched-volatility factor per path (D4.9): sd(baseline gross) / sd(variant gross), ddof = 1.

    x1 (variant) and x2 (baseline): arrays (..., T, 2), column 0 = gross return, column 1 = net return.
    """
    return x2[..., 0].std(axis=-1, ddof=1) / x1[..., 0].std(axis=-1, ddof=1)


def es_difference(x1, x2):
    """ES95(lambda r1_net) - ES95(r2_net) per path, lambda from matched_lambda_rows (P4.18). Positive = smaller tail loss."""
    return es95_rows(matched_lambda_rows(x1, x2)[..., None] * x1[..., 1]) - es95_rows(x2[..., 1])


def mdd_difference(x1, x2):
    """MDD(r2_net) - MDD(lambda r1_net) per path (P4.18). Positive = smaller drawdown for the variant."""
    return mdd_rows(x2[..., 1]) - mdd_rows(matched_lambda_rows(x1, x2)[..., None] * x1[..., 1])


def compare_strategies(variant_result, baseline_result, months, scenario, statistics, bootstrap=True, paths=None,
                       block_length=BOOT_BLOCK, n_boot=BOOT_N, seed=BOOT_SEED):
    """Tests (or point estimates) of one strategy against one baseline on identical months (D4.9).

    Inputs:
    - variant_result, baseline_result: DataFrames as returned by
      backtest.strategy_net_returns, indexed by REALIZATION month-end t+1, with
      `gross_return` and `net_<scenario>` columns;
    - months: the realization months to compare (identical for both; the
      caller takes the intersection within a period);
    - scenario: "gross" or a cost scenario such as "d21_0.5x";
    - statistics: any of "sharpe_diff" (Ledoit-Wolf, annualized),
      "es95_diff_matched", "mdd_diff_matched" (paired bootstrap at matched vol);
    - bootstrap: False gives point estimates only (validation, D4.9);
    - paths: the circular block index paths for len(months) (from
      bootstrap_paths_cache); drawn from the seed if None.
    Output: list of dicts, one per statistic, with n_months, first_month,
    last_month, block_length, n_boot, seed, n_identical_paths (paths in which
    the two net series are equal in every drawn month), statistic, estimate,
    and (bootstrap) se, p_value, ci90_low, ci90_high. Identical to the rows of
    notebook 08's `compare`.
    """
    months = pd.DatetimeIndex(months)
    v, b = variant_result.reindex(months), baseline_result.reindex(months)
    net_column = "gross_return" if scenario == "gross" else f"net_{scenario}"
    x1 = np.column_stack([v["gross_return"], v[net_column]])
    x2 = np.column_stack([b["gross_return"], b[net_column]])
    if bootstrap and paths is None:
        paths = circular_block_indices(len(months), block_length, n_boot, seed)
    base = {"n_months": len(months), "first_month": months.min().date(), "last_month": months.max().date(),
            "block_length": block_length if bootstrap else np.nan, "n_boot": n_boot if bootstrap else np.nan,
            "seed": seed if bootstrap else np.nan,
            "n_identical_paths": int((x1[paths, 1] == x2[paths, 1]).all(axis=1).sum()) if bootstrap else np.nan}
    rows = []
    for statistic in statistics:
        if statistic == "sharpe_diff":
            if bootstrap:
                out = ledoit_wolf_sharpe_test(x1[:, 1], x2[:, 1], block_length, n_boot, seed, paths=paths)
                rows.append({**base, "statistic": statistic, "estimate": out["delta_annual"], "se": out["se_annual"], "p_value": out["p_value"],
                             "ci90_low": out["delta_annual"] - 1.645 * out["se_annual"], "ci90_high": out["delta_annual"] + 1.645 * out["se_annual"]})
            else:
                delta = (x1[:, 1].mean() / x1[:, 1].std(ddof=0) - x2[:, 1].mean() / x2[:, 1].std(ddof=0)) * math.sqrt(12)
                rows.append({**base, "statistic": statistic, "estimate": delta})
        else:
            function = es_difference if statistic == "es95_diff_matched" else mdd_difference
            if bootstrap:
                out = bootstrap_difference(x1, x2, function, block_length, n_boot, seed, paths=paths)
                rows.append({**base, "statistic": statistic, "estimate": out["estimate"], "p_value": out["p_value"],
                             "ci90_low": out["ci90_low"], "ci90_high": out["ci90_high"]})
            else:
                rows.append({**base, "statistic": statistic, "estimate": float(function(x1[None], x2[None])[0])})
    return rows


def claim_verdict(variant_tests, claim, baselines, decision_scenarios=("d21_0.5x", "d22_1x")):
    """The D4.10 claim rule applied mechanically to one variant and one claim (P4.20, P5.1).

    Inputs:
    - variant_tests: the strategy-test rows of ONE variant on its own months
      (columns baseline, statistic, scenario, period, estimate, bh_q);
    - claim: "sharpe" (discovery Sharpe difference > 0 with BH q <= 0.05) or
      "tail" / "tail_at_equal_vol" (matched-vol ES95 difference > 0 with
      q <= 0.05 AND Sharpe point estimate >= 0);
    - baselines: dict kind -> baseline label in `variant_tests`, e.g.
      {"unscaled": "unscaled (k=8)"} (H4, H6) or with "vol_targeted" too (H5);
      the condition must hold against every listed baseline;
    - decision_scenarios: the two D2.10 decision cost scenarios.
    Validation agrees if the validation point estimates have the same sign
    (for the tail claim: ES difference > 0 and Sharpe difference >= 0).
    Verdict: "supported" (condition holds under both scenarios and validation
    agrees under both), "discovery only" (holds, validation disagrees),
    "cost-dependent" (holds under one scenario only), "not supported".
    q is never rounded before the comparison.
    Output: dict of columns in the order of strategy_verdicts.csv, ending in `verdict`.
    """
    def value(label, statistic, scenario, period, column):
        row = variant_tests[(variant_tests["baseline"] == label) & (variant_tests["statistic"] == statistic)
                            & (variant_tests["scenario"] == scenario) & (variant_tests["period"] == period)]
        return row[column].iloc[0]

    is_tail = claim in ("tail", "tail_at_equal_vol")
    row, holds, agrees = {}, {}, {}
    for scenario in decision_scenarios:
        cond_all, val_all = True, True
        for kind, label in baselines.items():
            sr_est = value(label, "sharpe_diff", scenario, "discovery", "estimate")
            sr_q = value(label, "sharpe_diff", scenario, "discovery", "bh_q")
            sr_val = value(label, "sharpe_diff", scenario, "validation", "estimate")
            tag = f"{scenario}_{kind}"
            row[f"disc_sharpe_diff_{tag}"], row[f"disc_sharpe_q_{tag}"], row[f"val_sharpe_diff_{tag}"] = sr_est, sr_q, sr_val
            if not is_tail:
                cond, val = (sr_q <= 0.05) and (sr_est > 0), sr_val > 0
            else:
                es_est = value(label, "es95_diff_matched", scenario, "discovery", "estimate")
                es_q = value(label, "es95_diff_matched", scenario, "discovery", "bh_q")
                es_val = value(label, "es95_diff_matched", scenario, "validation", "estimate")
                row[f"disc_es_diff_{tag}"], row[f"disc_es_q_{tag}"], row[f"val_es_diff_{tag}"] = es_est, es_q, es_val
                cond, val = (es_q <= 0.05) and (es_est > 0) and (sr_est >= 0), (es_val > 0) and (sr_val >= 0)
            row[f"condition_{tag}"] = bool(cond)
            cond_all, val_all = cond_all and cond, val_all and val
        holds[scenario], agrees[scenario] = cond_all, val_all
        row[f"condition_{scenario}"], row[f"validation_same_sign_{scenario}"] = bool(cond_all), bool(val_all)
    if all(holds.values()):
        row["verdict"] = "supported" if all(agrees.values()) else "discovery only"
    elif any(holds.values()):
        row["verdict"] = "cost-dependent"
    else:
        row["verdict"] = "not supported"
    return row
