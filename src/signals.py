"""Signals for the FX carry project.

Every signal is dated by its formation date t: it uses only information
available at the close of t (decision D1.12).

Stage 1: the carry signal. Stage 3 adds the predictors of the regressions:
rolling and cross-sectional standardization, option signals aligned to the FX
source date, the variance risk premium, the average forward discount, portfolio
option aggregates and the HAR regressors (current-weight pseudo-portfolios for
portfolios). Stage 3b adds the lower-tail indicator and its thresholds (D3.19).
Stage 4 adds the fixed HAR-style volatility forecast and the macro-trigger
scale (D4.3, D4.5). Stage 5 adds the cross-sectional momentum score (D5.2).

Daily inputs to the Stage 3 functions are wide tables on a complete weekday
grid (date x currency): `daily` holds daily returns (NaN where a currency has
no return at all), `observed` is True where the price of that day was observed
(not forward-filled, D1.5 / D3.2). Rolling windows count weekday rows.
"""

import math

import numpy as np
import pandas as pd


def carry_signal(spot, fwd_1m):
    """Carry signal c_{i,t} = log(S_{i,t}) - log(F_{i,t}).

    Inputs: spot and 1M outright forward, both USD per unit of foreign
    currency, as DataFrames (month-end date x currency) on the same dates.
    Output: DataFrame of the same shape. c > 0 means the foreign currency
    trades at a forward discount, i.e. its interest rate is above the USD rate
    (c is roughly (i_foreign - i_usd) / 12 for a 1M forward).
    Timing: dated by the formation month-end t; known at the close of t.
    Missing if either price is missing.
    """
    return np.log(spot) - np.log(fwd_1m)


# ---------------------------------------------------------------------------
# Stage 3: standardization
# ---------------------------------------------------------------------------
def rolling_zscore(series, window=60, min_obs=24):
    """Rolling z-score z_t = (x_t - mean) / std over the window ending at and including t.

    Mean and standard deviation (ddof = 1) use the last `window` rows up to and
    including t, with at least `min_obs` non-missing values; otherwise NaN.
    Input: Series or DataFrame with ONE ROW PER CALENDAR MONTH-END (missing
    values allowed), so that the window counts months.
    Output: same shape. Timing: z_t uses only values dated t or earlier, so it
    is known at the close of t; no extra lag is applied (D3.4).
    """
    rolling = series.rolling(window, min_periods=min_obs)
    return (series - rolling.mean()) / rolling.std(ddof=1)


def cross_sectional_zscore(panel, classes, clip=3.0):
    """Within-month, within-class z-score, clipped at +-clip (D3.6).

    Inputs
    - panel: DataFrame (month-end x currency); NaN = not available or not a
      member that month (mask before calling).
    - classes: Series currency -> class label (e.g. "G10", "EM").
    For each month and class: z = (x - mean) / std (ddof = 1) over the
    currencies of that class with a value, then clipped to [-clip, clip].
    Output: DataFrame of the same shape. Timing: uses values of month t only.
    """
    result = pd.DataFrame(np.nan, index=panel.index, columns=panel.columns)
    for label in classes.unique():
        columns = [c for c in panel.columns if classes.get(c) == label]
        block = panel[columns]
        z = block.sub(block.mean(axis=1), axis=0).div(block.std(axis=1, ddof=1), axis=0)
        result[columns] = z.clip(-clip, clip)
    return result


def cross_sectional_rank(panel, classes):
    """Within-month, within-class rank scaled to [-1, 1] (robustness to z-scores, D3.6).

    For each month and class: rank among the currencies with a value (average
    ranks for ties), then 2 (rank - 1) / (n - 1) - 1, so the lowest value is
    -1 and the highest +1. Output: DataFrame of the same shape as `panel`.
    """
    result = pd.DataFrame(np.nan, index=panel.index, columns=panel.columns)
    for label in classes.unique():
        columns = [c for c in panel.columns if classes.get(c) == label]
        block = panel[columns]
        ranks = block.rank(axis=1, method="average")
        n = block.notna().sum(axis=1)
        result[columns] = 2.0 * (ranks - 1.0).div(n - 1.0, axis=0) - 1.0
    return result


# ---------------------------------------------------------------------------
# Stage 3: option signals (decision D3.5, P3.6, P3.7)
# ---------------------------------------------------------------------------
def options_at_source_date(options_daily, source_dates, tenor, max_fallback=3,
                           signals=("atm_vol", "rr25_aligned", "bf25")):
    """Option signals of each currency on its FX source date (P3.6).

    Inputs
    - options_daily: processed panel (date, currency, tenor, atm_vol,
      rr25_aligned, bf25, ...).
    - source_dates: DataFrame (month-end t x currency) of the D0.6 FX
      `source_date` (the day the month-end FX price came from).
    - tenor: "1M" or "3M".
    For each signal separately: the value on the source date; if it is missing,
    the value of the latest earlier weekday within `max_fallback` weekdays;
    otherwise NaN. Never a day after the source date.
    Output: long DataFrame date (= t), currency, source_date, and per signal
    the value and `<signal>_lag` (weekdays before the source date: 0 to 3; NaN
    if missing). Timing: known at the close of t.
    """
    rows = options_daily[options_daily["tenor"] == tenor]
    out = source_dates.stack().rename("source_date").reset_index()
    out.columns = ["date", "currency", "source_date"]
    out = out.dropna(subset=["source_date"]).reset_index(drop=True)  # pandas 3 stack keeps NaN
    for signal in signals:
        stacked = rows.set_index(["date", "currency"])[signal].dropna()
        value = np.full(len(out), np.nan)
        lag_used = np.full(len(out), np.nan)
        for lag in range(max_fallback + 1):
            lookup = pd.MultiIndex.from_arrays([out["source_date"] - pd.offsets.BDay(lag), out["currency"]])
            candidate = stacked.reindex(lookup).to_numpy()
            take = np.isnan(value) & ~np.isnan(candidate)
            value[take] = candidate[take]
            lag_used[take] = lag
        out[signal] = value
        out[f"{signal}_lag"] = lag_used
    return out


def trailing_realized_vol(daily, observed, end_dates, window, min_obs):
    """Plain realized vol over the `window` weekdays ending at each end date.

    RV = sqrt((252 / N) sum r_d^2) over the observed days of the window
    (forward-filled days excluded), N = number of observed days >= min_obs,
    otherwise NaN.
    Inputs: daily, observed (wide, complete weekday grid); end_dates: DataFrame
    (month-end t x currency) of the last day of each window (e.g. the FX source
    date, or t itself). Output: DataFrame (month-end t x currency).
    Timing: uses daily returns up to and including the end date only.
    """
    squared = (daily.where(observed) ** 2).rolling(window, min_periods=1).sum()
    n_observed = observed.astype(float).rolling(window, min_periods=1).sum()
    rv = np.sqrt(252.0 * squared / n_observed).where(n_observed >= min_obs)
    keys = end_dates.stack().dropna()  # pandas 3 stack keeps NaN
    lookup = pd.MultiIndex.from_arrays([pd.DatetimeIndex(keys.to_numpy()), keys.index.get_level_values(1)])
    values = rv.stack().reindex(lookup).to_numpy()
    return pd.Series(values, index=keys.index).unstack().reindex(index=end_dates.index, columns=end_dates.columns)


def variance_risk_premium(atm_vol, trailing_rv):
    """VRP = ATM implied vol - 100 x trailing realized vol, in vol points (D3.5).

    atm_vol is in vol points (10.5 = 10.5%); trailing_rv is an annualized
    decimal (0.105). Positive VRP: options price more volatility than was
    recently realized. Timing: both inputs known at the source date <= t.
    """
    return atm_vol - 100.0 * trailing_rv


def average_forward_discount(carry, membership):
    """Average forward discount AFD_t = mean of c_{i,t} over the universe's members (D3.4).

    Inputs: carry (month-end x currency); membership (boolean, same shape).
    Members without a valid carry at t are skipped. Output: Series by month-end
    t. This is the dollar-carry signal of Lustig, Roussanov and Verdelhan (2014).
    """
    return carry.where(membership.reindex_like(carry).fillna(False).astype(bool)).mean(axis=1)


def portfolio_option_aggregates(weights, signal_panel, min_leg_coverage=0.5):
    """Long-minus-short spread and level of an option signal over a held portfolio (P3.7).

    Inputs
    - weights: DataFrame (formation month-end t x currency) of one baseline;
      0 = not held.
    - signal_panel: DataFrame (month-end t x currency) of one signal.
    For each t: covered = held currencies with a signal value;
    spread = mean over covered longs - mean over covered shorts (equal weights
    within a leg); level = mean over all covered held positions; coverage of a
    leg = covered positions / positions in the leg. If either leg's coverage is
    below `min_leg_coverage`, spread and level are both NaN.
    Output: DataFrame indexed by t with spread, level, n_long, n_short,
    covered_long, covered_short, coverage_long, coverage_short, below_coverage.
    Timing: dated t, known at the close of t.
    """
    signal = signal_panel.reindex(index=weights.index, columns=weights.columns)
    is_long, is_short = weights > 0, weights < 0
    has_value = signal.notna()
    out = pd.DataFrame(index=weights.index)
    out["n_long"], out["n_short"] = is_long.sum(axis=1), is_short.sum(axis=1)
    out["covered_long"] = (is_long & has_value).sum(axis=1)
    out["covered_short"] = (is_short & has_value).sum(axis=1)
    out["coverage_long"] = out["covered_long"] / out["n_long"]
    out["coverage_short"] = out["covered_short"] / out["n_short"]
    long_mean = signal.where(is_long).mean(axis=1)
    short_mean = signal.where(is_short).mean(axis=1)
    out["spread"] = long_mean - short_mean
    out["level"] = signal.where(is_long | is_short).mean(axis=1)
    out["below_coverage"] = (out["coverage_long"] < min_leg_coverage) | (out["coverage_short"] < min_leg_coverage)
    out.loc[out["below_coverage"], ["spread", "level"]] = np.nan
    return out


# ---------------------------------------------------------------------------
# Stage 3: portfolio daily returns on observed days, and HAR regressors (D3.1, D3.3, P3.2, P3.3)
# ---------------------------------------------------------------------------
def observed_portfolio_returns(held, daily, observed, days):
    """Daily returns r_{p,d} = sum_i w_i r_{i,d} of fixed weights over the given days (P3.2).

    Inputs: held (Series currency -> weight, non-zero only); daily, observed
    (wide); days (DatetimeIndex). A currency whose price is not observed on a
    day (filled, or no data) contributes 0 that day. Days on which no held
    currency is observed are dropped.
    Output: Series of portfolio returns indexed by day.
    """
    block = daily.loc[days, held.index]
    seen = observed.loc[days, held.index]
    contribution = block.where(seen, 0.0)
    keep = seen.any(axis=1)
    return contribution[keep] @ held


def har_regressors(daily, observed, formation_dates, windows=(5, 21, 63), min_obs=(4, 15, 42)):
    """Currency HAR regressors log RV^w, log RV^m, log RV^q at each month-end t (D3.3).

    Plain RV over the 5, 21 and 63 weekdays ending at t (including t), from the
    currency's own observed daily returns, with at least 4 / 15 / 42 observed
    days; otherwise NaN. An RV of exactly 0 is treated as missing.
    Inputs: daily, observed (wide, complete weekday grid); formation_dates.
    Output: long DataFrame date (= t), currency, log_rv_w, log_rv_m, log_rv_q.
    Timing: uses daily returns up to and including t only.
    """
    formation_dates = pd.DatetimeIndex(formation_dates)
    end_dates = pd.DataFrame({c: formation_dates for c in daily.columns}, index=formation_dates)
    terms = {}
    for name, window, minimum in zip(("log_rv_w", "log_rv_m", "log_rv_q"), windows, min_obs):
        rv = trailing_realized_vol(daily, observed, end_dates, window, minimum)
        terms[name] = np.log(rv.where(rv > 0)).stack()
    out = pd.DataFrame(terms).reset_index()
    out.columns = ["date", "currency", *terms]
    return out.dropna(subset=list(terms), how="all").reset_index(drop=True)


def portfolio_har_regressors(weights, daily, observed, estimator, windows=(5, 21, 63), max_missing_share=1 / 3):
    """HAR regressors of the current-weight pseudo-portfolio at each month-end t (P3.3).

    For formation date t: the weights w_t of the portfolio about to be held are
    applied to the past daily currency returns of the 5, 21 and 63 weekdays
    ending at t (as in D1.6), r_{p,d} = sum_i w_{i,t} r_{i,d} on observed days
    (`observed_portfolio_returns`). The term is log(estimator(r_p)), with the
    same estimator as the target (two-day RV primary, plain RV robustness). It
    is NaN if a held currency has no daily return at all (not merely a filled
    day) on more than one third of the window's days, or if RV = 0.
    Inputs: weights (formation month-end x currency); daily, observed (wide);
    estimator (function of a return Series). Output: DataFrame indexed by t
    with log_rv_w, log_rv_m, log_rv_q. Timing: uses data up to t only.
    """
    grid = daily.index
    rows = {}
    for t in weights.index:
        held = weights.loc[t]
        held = held[held != 0]
        end = grid.get_loc(t)
        row = {}
        for name, window in zip(("log_rv_w", "log_rv_m", "log_rv_q"), windows):
            days = grid[max(0, end - window + 1): end + 1]
            no_return_share = daily.loc[days, held.index].isna().mean()
            if len(days) < window or (no_return_share > max_missing_share).any():
                row[name] = np.nan
                continue
            rv = estimator(observed_portfolio_returns(held, daily, observed, days))
            row[name] = np.log(rv) if rv > 0 else np.nan
        rows[t] = row
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("date")


# ---------------------------------------------------------------------------
# Stage 3b: lower-tail targets (decision D3.19, P3.14, P3.17)
# ---------------------------------------------------------------------------
def tail_threshold(returns, method, discovery_end=None, quantile=0.10, min_obs=24):
    """10th percentile of each series' own monthly returns, used as the tail threshold (D3.19).

    Input: DataFrame of monthly returns, ONE ROW PER CALENDAR MONTH-END
    (realization dates t+1), one column per series; NaN where a return is
    missing or the month does not count (mask non-member months first).
    - method "discovery": one fixed number per series, the `quantile` of its
      returns realized up to `discovery_end`. Output: a Series (one value per
      column). It uses discovery data only; it is a target definition, never a
      trading rule.
    - method "expanding": real time. The threshold for the target dated t+1 is
      the `quantile` of the series' returns realized up to and including t,
      with at least `min_obs` of them; otherwise NaN. Output: DataFrame of the
      same shape as `returns`, dated by the realization date t+1 it applies to.
    Percentiles use the linear interpolation of pandas.
    """
    if method == "discovery":
        return returns.loc[:discovery_end].quantile(quantile)
    if method == "expanding":
        known_at_t = returns.expanding(min_periods=min_obs).quantile(quantile)
        return known_at_t.shift(1)
    raise ValueError("method must be 'discovery' or 'expanding'")


def tail_indicator(returns, threshold):
    """Lower-tail indicator 1{r <= threshold} (P3.14).

    Inputs: `returns` (Series or DataFrame) and `threshold` (a scalar, a Series
    aligned with the columns, or a DataFrame of the same shape). Output: 1.0
    where the return is at or below its threshold, 0.0 where it is above, and
    NaN where the return or the threshold is missing. Dated like `returns`.
    """
    if isinstance(returns, pd.DataFrame) and isinstance(threshold, pd.Series):
        below = returns.le(threshold, axis=1)
        missing = returns.isna() | threshold.reindex(returns.columns).isna().to_numpy()[None, :]
    else:
        below = returns <= threshold
        missing = returns.isna() | pd.isna(threshold)
    return below.astype(float).mask(missing)


# ---------------------------------------------------------------------------
# Stage 4: forecasts and trigger rules for strategies (D4.3, D4.5)
# ---------------------------------------------------------------------------
def fixed_har_vol(har_terms):
    """Fixed HAR-style volatility forecast (S2, D4.3, P4.8): no estimation.

    sigma_hat_t = exp((log RV^w_t + log RV^m_t + log RV^q_t) / 3), the geometric
    mean of the weekly, monthly and quarterly realized vols.
    Input: DataFrame with columns log_rv_w, log_rv_m, log_rv_q (indexed by
    formation month-end t). Output: Series of annualized vols, NaN where any
    term is missing. Timing: dated t.
    """
    terms = har_terms[["log_rv_w", "log_rv_m", "log_rv_q"]]
    return np.exp(terms.mean(axis=1, skipna=False))


def trigger_scale(z, direction, threshold, reduced_scale):
    """Macro-trigger exposure scale (D4.5, P4.11).

    s_t = reduced_scale if z_t > threshold (direction "high") or
    z_t < -threshold (direction "low"); otherwise 1; NaN where z_t is missing.
    Input: Series of rolling z-scores dated t (z24, D3.4). Output: Series of
    scales dated t, held for the month that follows.
    """
    if direction == "high":
        triggered = z > threshold
    elif direction == "low":
        triggered = z < -threshold
    else:
        raise ValueError("direction must be 'high' or 'low'")
    return pd.Series(np.where(triggered, reduced_scale, 1.0), index=z.index).where(z.notna())


# ---------------------------------------------------------------------------
# Stage 5: currency momentum (D5.2, P5.2)
# ---------------------------------------------------------------------------
def momentum_score(currency_returns, valid_membership, window, calendar):
    """Cross-sectional momentum score: mean of the last `window` monthly excess returns (D5.2, P5.2).

    Inputs
    - currency_returns: wide table of monthly log excess returns
      r_{i,s} = log S_{i,s} - log F_{i,s-1}, indexed by REALIZATION month-end s
      (D1.7 early-exit returns included, as observed returns);
    - valid_membership: boolean table indexed by FORMATION month-end (from
      backtest.universe_membership(calendar, "Combined", metadata)); a return
      dated s is usable only if the currency was a member at that return's
      formation date (the calendar month-end before s);
    - window: f, the number of calendar month-ends in the formation window;
    - calendar: the month-end calendar.
    Score at formation month-end t: the mean of the usable returns dated
    t-f+1, ..., t (the f CALENDAR month-ends ending at t, never "the last f
    available rows"). Valid only if at least ceil(2f/3) of the f months are
    usable. No partial windows at the start: the first score is at the first t
    whose window starts on or after the first return month (calendar[1]).
    Output: DataFrame (formation month-end t x currency), NaN where invalid.
    Timing: the score at t uses only returns realized at or before t (known at
    the close of t, D1.12).
    """
    calendar = pd.DatetimeIndex(calendar)
    realization = calendar[1:]
    returns = currency_returns.reindex(index=realization)
    formation_of = calendar[:-1]                       # formation date of each realization month
    member = valid_membership.reindex(index=formation_of, columns=returns.columns)
    member = member.fillna(False).astype(bool)
    member.index = realization
    usable = returns.where(member)
    min_obs = math.ceil(2 * window / 3)
    score = usable.rolling(window, min_periods=min_obs).mean()
    score.iloc[: window - 1] = np.nan                  # the window must lie inside the return history
    score = score.reindex(calendar)                    # row t: returns dated up to t, i.e. formation date t
    score.index.name = "formation_date"
    return score


# ---------------------------------------------------------------------------
# Stage 6: daily signals for intra-month risk management (D6.4, D6.5, P6.8)
# ---------------------------------------------------------------------------
def vix_daily_z(vix_daily, vix_month_end, calendar, window=60, min_obs=24):
    """Daily VIX z-score against the month-end window of the last formation date (Rule B, D6.4, P6.8).

    z_d = (VIX_d - m_t) / sd_t for every weekday d with t < d < t+1, where m_t
    and sd_t (ddof = 1) are the mean and standard deviation of the month-end VIX
    values in the `window`-month window ending at t (at least `min_obs`), exactly
    the moments of the monthly z24 (D3.4, rolling_zscore). So the daily check
    asks the D4.5 question ("is VIX more than one window sd above its window
    mean?") every day, with the window frozen at the last month-end.

    Inputs: vix_daily (Series by weekday, close-of-day VIX); vix_month_end
    (Series by month-end, the D0.6 month-end VIX used for vix_z24); calendar.
    Output: DataFrame indexed by weekday d with formation_date (t), vix,
    window_mean (m_t), window_sd (sd_t) and z. A missing VIX_d (US holiday)
    gives z = NaN: no new decision that day.
    The function applies to any daily level feature with a month-end z24 (pass
    the feature's daily levels and its month-end raw values); it is used this
    way for the D6.19 triggers (FX vol, EMBI, FCI, MSCI World drawdown).
    Timing: z_d is known at the close of d. VIX closes at 16:15 New York, before
    the 17:00 FX snapshot (data dictionary, close times); the trade is done at
    the close of d+1 (D6.2).
    """
    calendar = pd.DatetimeIndex(calendar)
    monthly = vix_month_end.reindex(calendar)
    window_mean = monthly.rolling(window, min_periods=min_obs).mean()
    window_sd = monthly.rolling(window, min_periods=min_obs).std(ddof=1)
    rows = []
    for t, t1 in zip(calendar[:-1], calendar[1:]):
        for d in pd.bdate_range(t, t1)[1:-1]:
            rows.append((d, t))
    frame = pd.DataFrame(rows, columns=["date", "formation_date"]).set_index("date")
    frame["vix"] = vix_daily.reindex(frame.index).to_numpy()
    frame["window_mean"] = window_mean.reindex(frame["formation_date"]).to_numpy()
    frame["window_sd"] = window_sd.reindex(frame["formation_date"]).to_numpy()
    frame["z"] = (frame["vix"] - frame["window_mean"]) / frame["window_sd"]
    return frame


def month_to_date_return(weights, daily_returns_clean, calendar, exits=None):
    """Month-to-date return of the full-size held portfolio (Rule C signal, D6.5, P6.8).

    R_{t,d} = sum_{tau in (t,d]} sum_i w_{i,t} r^clean_{i,tau} for every weekday d
    with t < d < t+1, with the unscaled weights w_t and the D1.5 daily returns
    after D3.2. A currency closed through a D1.7 early exit (optional `exits`:
    formation_date, currency, exit_date) contributes no return after its exit day.
    Inputs: weights (formation month-end x currency), daily_returns_clean
    (weekday x currency), calendar, exits.
    Output: DataFrame indexed by weekday d with formation_date and mtd_return.
    Timing: R_{t,d} uses daily returns dated <= d, known at the close of d.
    """
    calendar = pd.DatetimeIndex(calendar)
    exit_of = {} if exits is None else {(r.formation_date, r.currency): r.exit_date for r in exits.itertuples()}
    frames = []
    for t, t1 in zip(calendar[:-1], calendar[1:]):
        if t not in weights.index:
            continue
        held = weights.loc[t]
        held = held[held != 0]
        days = pd.bdate_range(t, t1)[1:-1]
        if held.empty or len(days) == 0:
            continue
        r = daily_returns_clean.reindex(index=days, columns=held.index)
        for currency in held.index:
            exit_day = exit_of.get((t, currency))
            if exit_day is not None and not pd.isna(exit_day):
                r.loc[r.index > exit_day, currency] = 0.0
        if r.isna().to_numpy().any():
            raise ValueError(f"missing clean daily return of a held currency in the month formed at {t.date()}")
        daily = (r * held).sum(axis=1)
        frames.append(pd.DataFrame({"formation_date": t, "mtd_return": daily.cumsum()}, index=days))
    out = pd.concat(frames)
    out.index.name = "date"
    return out


def daily_drawdown(series, window=252, min_obs=200):
    """Daily drawdown of a price level from its rolling high (D6.19, P6.22; MDD-D trigger).

    x_d = log X_d - log max(X over the `window` rows ending at d), with at least
    `min_obs` non-missing values in the window; 0 or negative. This is the daily
    form of the notebook 05 month-end drawdown feature (msci_world_dd): on a
    month-end whose value comes from that same day the two are equal.

    Inputs: series (Series by weekday, close-of-day level, e.g. msci_world from
    macro_daily; one row per weekday, so that `window` rows = 252 weekdays).
    Output: Series by weekday. A missing X_d gives NaN (no new decision that day).
    Timing: x_d is known at the close of d (it uses levels dated <= d only).
    """
    rolling_max = series.rolling(window, min_periods=min_obs).max()
    return np.log(series) - np.log(rolling_max)


# ---------------------------------------------------------------------------
# Stage 7: the Rule C target moved from notebook 11 (unchanged), for notebook 13
# ---------------------------------------------------------------------------
def stop_loss_target(mtd, forecasts, c):
    """Rule C target (D6.5; notebook 11 Step 7 `stop_loss_target`, unchanged).

    Inputs: mtd (month_to_date_return output: weekday index, formation_date,
    mtd_return); forecasts (backtest.vol_forecasts of the unscaled weights,
    method "sample": formation-dated sigma_hat and status); c (the threshold
    multiple; 1.0 for SL-1.0).
    Rule: threshold_t = -c sigma_hat_t / sqrt(12); from the first weekday d with
    R_{t,d} <= threshold_t (and D1.6 status ok at t) to the month-end the target
    is 0.5; NaN (no decision) before.
    Output: (target Series indexed by weekday, frame with the signal columns).
    Timing: R_{t,d} and sigma_hat_t are known at the close of d; the engine
    executes at d+1 (D6.2).
    """
    frame = mtd.copy()
    d16 = forecasts.reindex(frame["formation_date"])
    frame["sigma_hat_t"] = d16["sigma_hat"].to_numpy()
    frame["status_t"] = d16["status"].to_numpy()
    frame["threshold"] = -c * frame["sigma_hat_t"] / np.sqrt(12)
    frame["breach"] = (frame["status_t"] == "ok") & (frame["mtd_return"] <= frame["threshold"])
    frame["after_first_breach"] = frame.groupby("formation_date")["breach"].cummax()
    return pd.Series(np.where(frame["after_first_breach"], 0.5, np.nan), index=frame.index), frame
