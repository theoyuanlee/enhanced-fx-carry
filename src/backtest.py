"""Portfolio construction and backtesting for the FX carry project.

Dating convention (decision D1.12), used by every function here:
- signals, ranks, weights and volatility scales are dated by their FORMATION
  month-end t (the close at which they are known);
- realized returns are dated by their REALIZATION date: t+1 for monthly
  returns, the day itself for daily returns;
- formation-dated and realization-dated series meet in exactly one place,
  `pair_weights_with_returns`.

"t+1" always means the next date in the month-end calendar (P1.2).
"""

import numpy as np
import pandas as pd

UNIVERSES = ("G10", "EM", "Combined", "Options")

# Main k per universe (D1.2, LOCKED) and the exploration grid (D1.3, LOCKED).
MAIN_K = {"G10": 3, "EM": 5, "Combined": 8, "Options": 6}
K_GRID = {"G10": [2, 3, 4], "EM": [3, 4, 5, 6, 7], "Combined": [6, 7, 8, 9, 10], "Options": [4, 5, 6, 7, 8]}

# Robustness and diagnostic windows (D1.8, LOCKED; details P1.8). All windows
# are defined on the FORMATION month-end t at which a currency may be ranked.
ROBUSTNESS_CHECKS = {
    "drop_MYR_from_2016_11": {
        "kind": "robustness",
        "label": "MYR excluded at every t >= 2016-11-30",
        "universes": ["EM", "Combined"],
        "overrides": {"exclude": [("MYR", "2016-11-30", None)]},
    },
    "drop_PEN": {
        "kind": "robustness",
        "label": "PEN excluded at every t",
        "universes": ["EM", "Combined"],
        "overrides": {"exclude": [("PEN", None, None)]},
    },
    "exclude_CHF_floor": {
        "kind": "robustness",
        "label": "CHF excluded at t = 2011-09-30 .. 2014-12-31 (floor in force at the close of t)",
        "universes": ["G10", "Combined", "Options"],
        "overrides": {"exclude": [("CHF", "2011-09-30", "2014-12-31")]},
    },
    "THB_from_2008_05_diagnostic": {
        "kind": "diagnostic",
        "label": "THB from 2008-05-30 (diagnostic only, includes inconsistent months, not tradable)",
        "universes": ["EM", "Combined", "Options"],
        "overrides": {"start": {"THB": "2008-05-30"}},
    },
}


# ---------------------------------------------------------------------------
# Universe membership
# ---------------------------------------------------------------------------
def universe_membership(month_ends, universe, metadata, overrides=None):
    """Boolean membership table (formation month-end x currency).

    Inputs
    - month_ends: DatetimeIndex of formation month-ends.
    - universe: "G10", "EM", "Combined" (G10 and EM) or "Options".
    - metadata: currency_metadata.csv as a DataFrame (columns currency, group,
      include_from, include_to, options_from, in_options_universe).
    - overrides (optional dict), used for the D1.8 robustness and diagnostic
      windows (P1.8):
        {"start": {"THB": "2008-05-30"},            # replaces include_from and options_from
         "exclude": [("MYR", "2016-11-30", None),     # excluded for start <= t <= end
                     ("PEN", None, None),             # None = open-ended
                     ("CHF", "2011-09-30", "2014-12-31")]}

    Output: DataFrame of booleans, True if the currency may be ranked at t.
    Rule (D1.1): G10/EM/Combined use `group` and include_from <= t <= include_to;
    Options uses in_options_universe and options_from <= t <= include_to.
    Timing: dated by formation month-end t. Only metadata dates are used, never
    prices, so membership cannot depend on data after t.
    """
    if universe not in UNIVERSES:
        raise ValueError(f"unknown universe {universe!r}")
    overrides = overrides or {}
    meta = metadata.set_index("currency")
    if universe == "G10":
        members = meta[meta["group"] == "G10"]
    elif universe == "EM":
        members = meta[meta["group"] == "EM"]
    elif universe == "Combined":
        members = meta[meta["group"].isin(["G10", "EM"])]
    else:
        members = meta[meta["in_options_universe"].astype(bool)]
    start_column = "options_from" if universe == "Options" else "include_from"

    month_ends = pd.DatetimeIndex(month_ends)
    table = pd.DataFrame(False, index=month_ends, columns=sorted(members.index))
    for currency in table.columns:
        start = pd.Timestamp(overrides.get("start", {}).get(currency, members.loc[currency, start_column]))
        end = members.loc[currency, "include_to"]
        end = pd.Timestamp(end) if pd.notna(end) else pd.Timestamp.max
        table[currency] = (month_ends >= start) & (month_ends <= end)
    for currency, ex_start, ex_end in overrides.get("exclude", []):
        if currency not in table.columns:
            continue
        lo = pd.Timestamp(ex_start) if ex_start is not None else pd.Timestamp.min
        hi = pd.Timestamp(ex_end) if ex_end is not None else pd.Timestamp.max
        table.loc[(month_ends >= lo) & (month_ends <= hi), currency] = False
    table.index.name = "formation_date"
    return table


# ---------------------------------------------------------------------------
# Monthly currency returns
# ---------------------------------------------------------------------------
def monthly_currency_returns(spot, fwd_1m, daily_price, calendar):
    """Monthly excess returns of a long 1M forward, with the D1.7 exit rule.

    r_{i,t+1} = log(S_{i,t+1}) - log(F_{i,t})

    Inputs
    - spot, fwd_1m: month-end price tables (month-end x currency, USD per
      foreign), from data.month_end_price_table.
    - daily_price: daily D1.4 price table (date x currency), from
      data.daily_price_table. Used only for the D1.7 exit rule.
    - calendar: month-end calendar (data.month_end_calendar).

    D1.7 exit rule: if F_{i,t} exists but S_{i,t+1} is missing at month-end,
    the position is closed at the latest available daily price within the
    holding month (t, t+1]: r = log(S_exit) - log(F_{i,t}). If there is no
    daily price at all in the holding month, the return stays missing and is
    flagged ("no_exit_price").

    Output: (returns, exits)
    - returns: DataFrame (realization date t+1 x currency). The first row is
      the return dated calendar[1] (formed at calendar[0]).
    - exits: DataFrame with one row per early exit: formation_date,
      realization_date, currency, exit_date, status ("early_exit" or
      "no_exit_price").
    Timing: dated by the realization month-end t+1 (D1.12).
    """
    calendar = pd.DatetimeIndex(calendar)
    spot = spot.reindex(calendar)
    fwd_1m = fwd_1m.reindex(calendar)
    rows, exit_rows = [], []
    for formation_date, realization_date in zip(calendar[:-1], calendar[1:]):
        log_return = np.log(spot.loc[realization_date]) - np.log(fwd_1m.loc[formation_date])
        needs_exit = fwd_1m.loc[formation_date].notna() & spot.loc[realization_date].isna()
        for currency in needs_exit[needs_exit].index:
            holding = daily_price.loc[
                (daily_price.index > formation_date) & (daily_price.index <= realization_date), currency
            ].dropna()
            if holding.empty:
                exit_rows.append((formation_date, realization_date, currency, pd.NaT, "no_exit_price"))
                continue
            exit_date = holding.index.max()
            log_return[currency] = np.log(holding.loc[exit_date]) - np.log(fwd_1m.loc[formation_date, currency])
            exit_rows.append((formation_date, realization_date, currency, exit_date, "early_exit"))
        log_return.name = realization_date
        rows.append(log_return)
    returns = pd.DataFrame(rows)
    returns.index.name = "realization_date"
    exits = pd.DataFrame(exit_rows, columns=["formation_date", "realization_date", "currency", "exit_date", "status"])
    return returns, exits


# ---------------------------------------------------------------------------
# Ranking and weights
# ---------------------------------------------------------------------------
def carry_rank_weights(carry, membership, k):
    """Long the k highest-carry and short the k lowest-carry currencies (D1.2).

    Inputs
    - carry: DataFrame (formation month-end x currency) of carry signals.
    - membership: boolean DataFrame from universe_membership (same index).
    - k: number of currencies per leg.

    Rules
    - A currency is ranked at t only if it is a member at t AND has a valid
      carry at t (D1.7). Prices at t+1 are never looked at (no survivorship).
    - Rank 1 = highest carry. Ties are broken alphabetically by currency code
      (the earlier code gets the better rank) and counted (P1.4).
    - If fewer than 2k currencies are valid, k_t = floor(n_t / 2) and the month
      is flagged (P1.4).
    - Weights are +1/k_t (long) and -1/k_t (short), 0 otherwise.

    Output: (weights, ranks, info)
    - weights: DataFrame (formation month-end x currency), 0 for non-held.
    - ranks: DataFrame of ranks (NaN if not ranked).
    - info: DataFrame per formation month-end with n_valid, n_members,
      n_sitting_out (members without valid carry), k_used, small_cross_section,
      n_tied_pairs.
    Timing: dated by formation month-end t.
    """
    carry = carry.reindex(index=membership.index, columns=membership.columns)
    weights = pd.DataFrame(0.0, index=membership.index, columns=membership.columns)
    ranks = pd.DataFrame(np.nan, index=membership.index, columns=membership.columns)
    info_rows = []
    for t in membership.index:
        members = membership.columns[membership.loc[t].to_numpy()]
        valid = carry.loc[t, members].dropna()
        ordered = pd.DataFrame({"currency": valid.index, "carry": valid.to_numpy()})
        ordered = ordered.sort_values(["carry", "currency"], ascending=[False, True]).reset_index(drop=True)
        n_valid = len(ordered)
        k_used = k if n_valid >= 2 * k else n_valid // 2
        n_tied_pairs = int(ordered["carry"].duplicated(keep=False).sum() // 2) if n_valid else 0
        for position, currency in enumerate(ordered["currency"]):
            ranks.loc[t, currency] = position + 1
        if k_used > 0:
            weights.loc[t, list(ordered["currency"].iloc[:k_used])] = 1.0 / k_used
            weights.loc[t, list(ordered["currency"].iloc[-k_used:])] = -1.0 / k_used
        info_rows.append(
            {
                "formation_date": t,
                "n_members": len(members),
                "n_valid": n_valid,
                "n_sitting_out": len(members) - n_valid,
                "k_used": k_used,
                "small_cross_section": k_used < k,
                "n_tied_pairs": n_tied_pairs,
            }
        )
    info = pd.DataFrame(info_rows).set_index("formation_date")
    return weights, ranks, info


# ---------------------------------------------------------------------------
# The single pairing step (D1.12)
# ---------------------------------------------------------------------------
def pair_weights_with_returns(weights, returns, calendar):
    """Pair weights dated t with currency returns dated t+1 (D1.12).

    This is the ONLY place where formation-dated and realization-dated series
    meet. Example (outline Section 5.6): the weights chosen at the close of
    2015-01-30 (dated 2015-01-30) are paired with the February 2015 returns
    log S_{2015-02-27} - log F_{2015-01-30}, which are dated 2015-02-27. The
    return row dated 2015-01-30 is the January return and belongs to the
    weights dated 2014-12-31.

    Inputs
    - weights: DataFrame (formation month-end x currency); 0 = not held.
    - returns: DataFrame (realization month-end x currency).
    - calendar: month-end calendar. t+1 is the next calendar date after t,
      never "the next available row of a currency": a currency with a missing
      month can never pick up a return from two months later.

    Weights whose t+1 lies outside the calendar or outside the returns index
    are dropped (e.g. the end-June 2021 weights, whose outcome is in the
    evaluation period, D0.2).

    Output: long DataFrame with columns formation_date, realization_date,
    currency, weight, currency_return, one row per held position (weight != 0).
    Raises ValueError if a held position has no return at t+1 (D1.7 should
    have supplied one).
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    rows = []
    for formation_date in weights.index:
        if formation_date not in next_date.index:
            continue
        realization_date = next_date.loc[formation_date]
        if realization_date not in returns.index:
            continue
        held = weights.loc[formation_date]
        held = held[held != 0]
        for currency, weight in held.items():
            rows.append((formation_date, realization_date, currency, weight, returns.loc[realization_date, currency]))
    paired = pd.DataFrame(rows, columns=["formation_date", "realization_date", "currency", "weight", "currency_return"])
    missing = paired[paired["currency_return"].isna()]
    if not missing.empty:
        raise ValueError(f"held positions without a return at t+1:\n{missing}")
    return paired


def portfolio_returns(paired):
    """Portfolio return r_{p,t+1} = sum_i w_{i,t} r_{i,t+1}.

    Input: output of pair_weights_with_returns.
    Output: Series indexed by realization date t+1 (D1.12), named "return".
    """
    paired = paired.assign(contribution=paired["weight"] * paired["currency_return"])
    result = paired.groupby("realization_date")["contribution"].sum()
    result.name = "return"
    return result


def run_carry_baseline(carry, currency_returns, membership, k, calendar):
    """Run the unscaled carry baseline for one universe (convenience wrapper).

    Calls carry_rank_weights, pair_weights_with_returns and portfolio_returns.
    Output: dict with weights, ranks, info (formation-dated), paired, and
    returns (realization-dated Series).
    """
    weights, ranks, info = carry_rank_weights(carry, membership, k)
    paired = pair_weights_with_returns(weights, currency_returns, calendar)
    return {"weights": weights, "ranks": ranks, "info": info, "paired": paired,
            "returns": portfolio_returns(paired)}


def turnover(weights):
    """Two-way turnover per formation month: sum_i |w_{i,t} - w_{i,t-1}| (P1.3).

    Input: DataFrame (formation month-end x currency) of weights, 0 = not held
    (for vol-targeted portfolios pass s_t * w_t, so scale changes count).
    Output: Series indexed by formation date. The first formation month is
    dropped (there is no previous portfolio). Forward rolls are not counted
    (Stage 2). Annualized turnover = mean of this Series x 12.
    """
    filled = weights.fillna(0.0)
    change = (filled - filled.shift(1)).abs().sum(axis=1)
    return change.iloc[1:]


def turnover_by_period(weights, calendar, assign_period):
    """Annualized two-way turnover per sample period (P1.3).

    The trade made at formation date t is assigned to the period of its
    realization date t+1 (D0.2), so the end-June 2021 rebalancing, whose
    outcome lies in the evaluation period, is not counted. The first
    formation month is excluded (no previous portfolio).
    Inputs: weights (formation-dated), calendar, and data.assign_period.
    Output: dict {"discovery": x, "validation": y, "discovery+validation": z}.
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    monthly = turnover(weights)
    monthly = monthly[monthly.index.isin(next_date.index)]
    periods = assign_period(next_date.loc[monthly.index])
    return {
        "discovery": 12.0 * monthly[periods == "discovery"].mean(),
        "validation": 12.0 * monthly[periods == "validation"].mean(),
        "discovery+validation": 12.0 * monthly.mean(),
    }


def index_log_returns(levels):
    """Monthly log returns of index levels: log(I_{t+1} / I_t).

    Input: DataFrame or Series of month-end index levels (indexed by month-end).
    Output: same shape, dated by the realization month-end t+1 (D1.12); the
    first row is dropped.
    """
    return np.log(levels / levels.shift(1)).iloc[1:]


# ---------------------------------------------------------------------------
# Daily returns (D1.5) and ex-ante volatility (D1.6)
# ---------------------------------------------------------------------------
def daily_currency_returns(daily_price, carry, calendar):
    """Daily returns of a long 1M forward: r_{i,d} = dlog S_{i,d} + c_{i,t} / N_{t+1} (D1.5).

    Inputs
    - daily_price: daily D1.4 price table (date x currency), USD per foreign.
    - carry: carry table (formation month-end x currency).
    - calendar: month-end calendar.

    Rules (P1.5)
    - Calendar: every weekday from calendar[0] to calendar[-1]. Prices are
      forward-filled across missing weekdays (backward-looking only), so a
      holiday has a spot return of 0 and the move lands on the next day with data.
    - For each holding month (t, t+1], the accrual c_{i,t} / N_{t+1} is added on
      every weekday, N_{t+1} = number of weekdays in (t, t+1].
    - A currency's daily returns start with the first holding month after its
      first month-end with a valid carry.
    - If the carry at t is missing (the currency sits out that month), the
      accrual is set to 0 and `accrual_available` is False: the daily return is
      then the spot return only. These days have no monthly counterpart.

    Output: long DataFrame with columns date, currency, formation_date,
    n_weekdays, spot_return, carry_accrual, daily_return, price_filled,
    accrual_available. Timing: dated by the day on which the return is
    realized (D1.12).
    """
    calendar = pd.DatetimeIndex(calendar)
    weekdays = pd.bdate_range(calendar[0], calendar[-1])
    # Fill on all weekdays from the first available price, so a missing price
    # on calendar[0] itself is filled from earlier days (backward-looking only).
    all_weekdays = pd.bdate_range(min(daily_price.index.min(), calendar[0]), calendar[-1])
    raw_price = daily_price.reindex(all_weekdays)
    filled_price = raw_price.ffill()
    price_filled = (raw_price.isna() & filled_price.notna()).reindex(weekdays)
    spot_return = np.log(filled_price).diff().reindex(weekdays)

    holding_start = pd.Series(calendar[:-1], index=calendar[1:])
    formation_of_day = pd.Series(pd.NaT, index=weekdays)
    n_weekdays = pd.Series(np.nan, index=weekdays)
    for realization_date, formation_date in holding_start.items():
        in_month = (weekdays > formation_date) & (weekdays <= realization_date)
        formation_of_day[in_month] = formation_date
        n_weekdays[in_month] = in_month.sum()

    frames = []
    for currency in carry.columns:
        valid_carry = carry[currency].dropna()
        if valid_carry.empty:
            continue
        first_month_end = valid_carry.index.min()
        days = weekdays[(weekdays > first_month_end) & formation_of_day.notna().to_numpy()]
        carry_t = carry[currency].reindex(formation_of_day.loc[days].to_numpy()).to_numpy()
        accrual = carry_t / n_weekdays.loc[days].to_numpy()
        available = ~np.isnan(accrual)
        accrual = np.where(available, accrual, 0.0)
        frame = pd.DataFrame(
            {
                "date": days,
                "currency": currency,
                "formation_date": formation_of_day.loc[days].to_numpy(),
                "n_weekdays": n_weekdays.loc[days].to_numpy().astype(int),
                "spot_return": spot_return.loc[days, currency].to_numpy(),
                "carry_accrual": accrual,
                "price_filled": price_filled.loc[days, currency].to_numpy(),
                "accrual_available": available,
            }
        )
        frame["daily_return"] = frame["spot_return"] + frame["carry_accrual"]
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def ex_ante_vol(weights_t, daily_returns, t, method="sample", window=63, lam=0.94, min_obs=42):
    """Ex-ante annualized volatility of the current weights (D1.6).

    sigma_hat_t = sqrt(252 * w_t' Sigma_t w_t)

    Inputs
    - weights_t: Series (currency -> weight) chosen at month-end t; zeros are ignored.
    - daily_returns: wide DataFrame (date x currency) of D1.5 daily returns.
    - t: formation month-end. Only rows dated <= t are used (the window
      includes day t itself, whose return is known at the close of t).
    - method: "sample" = sample covariance (ddof=1) over the last `window`
      weekdays, estimated pairwise with at least `min_obs` observations per
      pair (P1.6); "ewma" = pandas ewm(alpha=1-lam, min_periods=window).cov()
      on all data up to t (P1.7).

    Output: dict with sigma_hat (NaN if not computable), status ("ok",
    "not_started" if fewer than `window` daily rows exist up to t, or
    "short_history" if a held currency lacks enough observations), and the
    covariance matrix used (annualized x252).
    Timing: dated by formation month-end t; uses data up to and including t only.
    """
    held = weights_t[weights_t != 0]
    history = daily_returns.loc[daily_returns.index <= t, held.index]
    if len(history) < window:
        return {"sigma_hat": np.nan, "status": "not_started", "cov": None}
    if method == "sample":
        sample = history.iloc[-window:]
        cov = sample.cov(min_periods=min_obs)
    elif method == "ewma":
        cov_all = history.ewm(alpha=1.0 - lam, min_periods=window).cov()
        cov = cov_all.loc[history.index[-1]]
    else:
        raise ValueError(f"unknown method {method!r}")
    if cov.isna().to_numpy().any():
        return {"sigma_hat": np.nan, "status": "short_history", "cov": cov * 252}
    w = held.to_numpy()
    variance = float(w @ cov.to_numpy() @ w)
    return {"sigma_hat": np.sqrt(252.0 * variance), "status": "ok", "cov": cov * 252}


def vol_target_scale(sigma_hat, sigma_star, cap=2.0, short_history=None):
    """Volatility-targeting scale s_t = min(sigma_star / sigma_hat_t, cap) (D1.6).

    Inputs
    - sigma_hat: Series of ex-ante vols indexed by formation month-end t.
    - sigma_star: target vol (annualized), a number.
    - cap: leverage cap (2.0 in the main version; None = uncapped diagnostic).
    - short_history: optional boolean Series; where True the scale is set to 1
      (P1.6: a held currency has too little history for a covariance).
    Output: DataFrame with columns scale and cap_binding, indexed by t.
    Timing: dated by formation month-end t, held for the month.
    """
    raw = sigma_star / sigma_hat
    scale = raw if cap is None else np.minimum(raw, cap)
    cap_binding = pd.Series(False, index=sigma_hat.index) if cap is None else raw > cap
    if short_history is not None:
        scale = scale.where(~short_history, 1.0)
        cap_binding = cap_binding & ~short_history
    return pd.DataFrame({"scale": scale, "cap_binding": cap_binding})


def vol_forecasts(weights, daily_returns, method="sample", window=63, lam=0.94, min_obs=42):
    """Ex-ante vol for every formation month-end of a weights table.

    Calls ex_ante_vol at each t. Output: DataFrame indexed by formation date
    with sigma_hat and status. Months with status "not_started" come before
    the vol-targeted series starts (P1.6).
    """
    rows = []
    for t in weights.index:
        result = ex_ante_vol(weights.loc[t], daily_returns, t, method, window, lam, min_obs)
        rows.append({"formation_date": t, "sigma_hat": result["sigma_hat"], "status": result["status"]})
    return pd.DataFrame(rows).set_index("formation_date")


def run_vol_target(weights, forecasts, sigma_star, currency_returns, calendar, cap=2.0):
    """Scaled carry portfolio: weights s_t * w_t paired with returns at t+1.

    Inputs: unscaled weights (formation-dated), the vol_forecasts table,
    sigma_star, currency returns (realization-dated), calendar, cap.
    Months before the vol series starts ("not_started") are dropped.
    Output: dict with scales (formation-dated DataFrame: sigma_hat, status,
    scale, cap_binding, short_history), scaled_weights, paired and returns
    (realization-dated Series).
    """
    started = forecasts[forecasts["status"] != "not_started"].copy()
    short_history = started["status"] == "short_history"
    scale = vol_target_scale(started["sigma_hat"], sigma_star, cap, short_history)
    scales = started.join(scale)
    scales["short_history"] = short_history
    scaled_weights = weights.loc[scales.index].mul(scales["scale"], axis=0)
    paired = pair_weights_with_returns(scaled_weights, currency_returns, calendar)
    return {"scales": scales, "scaled_weights": scaled_weights, "paired": paired,
            "returns": portfolio_returns(paired)}


def holding_month_portfolio_daily_returns(weights, daily_returns, calendar):
    """Daily returns of each month's held portfolio over its holding month.

    For formation date t, the daily return on day d in (t, t+1] is
    sum_i w_{i,t} r_{i,d}. Used to compare the ex-ante forecast with the
    realized volatility of the same holdings (D1.6).
    Output: long DataFrame with formation_date, date, portfolio_return.
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    frames = []
    for t in weights.index:
        if t not in next_date.index:
            continue
        held = weights.loc[t]
        held = held[held != 0]
        block = daily_returns.loc[(daily_returns.index > t) & (daily_returns.index <= next_date.loc[t]), held.index]
        if block.empty:
            continue
        frames.append(pd.DataFrame({"formation_date": t, "date": block.index,
                                    "portfolio_return": block.fillna(0.0).to_numpy() @ held.to_numpy()}))
    return pd.concat(frames, ignore_index=True)
