"""Portfolio construction and backtesting for the FX carry project.

Dating convention (decision D1.12), used by every function here:
- signals, ranks, weights and volatility scales are dated by their FORMATION
  month-end t (the close at which they are known);
- realized returns are dated by their REALIZATION date: t+1 for monthly
  returns, the day itself for daily returns;
- formation-dated and realization-dated series meet in exactly one place,
  `pair_weights_with_returns`.

"t+1" always means the next date in the month-end calendar (P1.2).

Stage 4 adds the strategy building blocks (D4.2 to D4.12): ranking on any
score, inverse-volatility leg weights, scaled weights, the shared cost helper
(strategy_net_returns), the real-time fitted HAR forecast and the ATM-based
portfolio volatility.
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


# ---------------------------------------------------------------------------
# Transaction costs (Stage 2; decisions D2.1 to D2.6, details P2.2 to P2.10)
# ---------------------------------------------------------------------------
# All half-spreads are LOG half-spreads, h = (log ask - log bid) / 2. A log
# half-spread is unchanged by the quote inversion with the bid/ask swap, so it
# is the same in the raw and in the converted (USD per foreign) direction.
# Components: "spot" (h^S), "points" (h^P = h^F - h^S) and "forward" (h^F, the
# 1M outright forward, rebuilt as h^S + h^P after the D2.4 treatment).

NDF_CURRENCIES = ("BRL", "CLP", "COP", "IDR", "INR", "KRW", "PEN", "PHP")  # D2.2
SPREAD_COMPONENTS = ("spot", "points")
POINTS_TOLERANCE = 1e-9  # |points spread| <= 1e-9 x raw spot mid counts as zero (P2.2)


def half_spreads_from_quotes(fx_daily, metadata, currencies):
    """Daily quoted log half-spreads and quote flags per currency (P2.2).

    Inputs
    - fx_daily: processed panel (date, currency, instrument, bid, mid, ask, last,
      bid_ask_crossed), USD per foreign (D0.8).
    - metadata: currency_metadata.csv (columns currency, raw_spot_quote_direction,
      point_scale).
    - currencies: list of currencies to include.

    Output: DataFrame, one row per weekday with a spot or 1M forward row, with
    - raw quotes in the ticker's own direction (inversion undone with the
      bid/ask swap): s_bid_raw, s_ask_raw, s_last_raw, f_bid_raw, f_ask_raw,
      f_last_raw, and reconstructed raw points p_bid_raw, p_ask_raw, p_last_raw
      = (F_raw - S_raw) x scale, rounded to 6 decimals;
    - h_spot, h_forward (NaN if bid or ask missing), h_points = h_forward - h_spot;
    - points_spread_raw = (F_ask - F_bid) - (S_ask - S_bid) in the raw direction
      (= (points ask - points bid) / scale);
    - flags: spot_zero (bid = ask exactly), points_zero (|spread| <= 1e-9 x raw
      spot mid), points_negative (below -1e-9 x raw spot mid), spot_missing,
      points_missing (forward or spot bid/ask missing, including Stage 0
      crossed quotes), spot_crossed, forward_crossed.
    Timing: each row describes the quotes at the close of its date.
    """
    meta = metadata.set_index("currency")
    rows = fx_daily[fx_daily["currency"].isin(currencies) & fx_daily["instrument"].isin(["SPOT", "FWD_1M"])]
    rows = rows[pd.DatetimeIndex(rows["date"]).dayofweek < 5]
    wide = rows.pivot_table(index=["date", "currency"], columns="instrument",
                            values=["bid", "mid", "ask", "last", "bid_ask_crossed"], aggfunc="first")
    wide.columns = [f"{field}_{instr}" for field, instr in wide.columns]
    wide = wide.reset_index()
    inverted = wide["currency"].map(meta["raw_spot_quote_direction"]).eq("FOREIGN_PER_USD").to_numpy()
    scale = wide["currency"].map(meta["point_scale"]).astype(float).to_numpy()

    def raw(bid, ask, last):
        return (np.where(inverted, 1.0 / wide[ask], wide[bid]), np.where(inverted, 1.0 / wide[bid], wide[ask]),
                np.where(inverted, 1.0 / wide[last], wide[last]))

    out = wide[["date", "currency"]].copy()
    out["s_bid_raw"], out["s_ask_raw"], out["s_last_raw"] = raw("bid_SPOT", "ask_SPOT", "last_SPOT")
    out["f_bid_raw"], out["f_ask_raw"], out["f_last_raw"] = raw("bid_FWD_1M", "ask_FWD_1M", "last_FWD_1M")
    s_mid_raw = np.where(inverted, 1.0 / wide["mid_SPOT"], wide["mid_SPOT"])
    for side in ("bid", "ask", "last"):
        out[f"p_{side}_raw"] = ((out[f"f_{side}_raw"] - out[f"s_{side}_raw"]) * scale).round(6)
    out["h_spot"] = 0.5 * (np.log(wide["ask_SPOT"]) - np.log(wide["bid_SPOT"]))
    out["h_forward"] = 0.5 * (np.log(wide["ask_FWD_1M"]) - np.log(wide["bid_FWD_1M"]))
    out["h_points"] = out["h_forward"] - out["h_spot"]
    out["points_spread_raw"] = (out["f_ask_raw"] - out["f_bid_raw"]) - (out["s_ask_raw"] - out["s_bid_raw"])
    tolerance = POINTS_TOLERANCE * s_mid_raw
    out["spot_crossed"] = wide["bid_ask_crossed_SPOT"].astype("boolean").fillna(False).astype(bool)
    out["forward_crossed"] = wide["bid_ask_crossed_FWD_1M"].astype("boolean").fillna(False).astype(bool)
    out["spot_missing"] = out["h_spot"].isna()
    out["points_missing"] = out["h_forward"].isna() | out["h_spot"].isna()
    out["spot_zero"] = ~out["spot_missing"] & (wide["bid_SPOT"] == wide["ask_SPOT"])
    out["points_zero"] = ~out["points_missing"] & (out["points_spread_raw"].abs() <= tolerance)
    out["points_negative"] = ~out["points_missing"] & (out["points_spread_raw"] < -tolerance)
    return out.sort_values(["currency", "date"]).reset_index(drop=True)


# Home-market holiday calendars for the D2.4 diagnosis (P2.3), from the `holidays`
# package: country codes, except EUR (TARGET calendar, "XECB") and CNH (mainland
# China and Hong Kong). US public holidays are added for every currency.
HOLIDAY_CALENDARS = {
    "AUD": ["AU"], "CAD": ["CA"], "CHF": ["CH"], "EUR": ["XECB"], "GBP": ["GB"], "JPY": ["JP"],
    "NOK": ["NO"], "NZD": ["NZ"], "SEK": ["SE"], "BRL": ["BR"], "CLP": ["CL"], "CNH": ["CN", "HK"],
    "COP": ["CO"], "HUF": ["HU"], "IDR": ["ID"], "ILS": ["IL"], "INR": ["IN"], "KRW": ["KR"],
    "MXN": ["MX"], "MYR": ["MY"], "PEN": ["PE"], "PHP": ["PH"], "PLN": ["PL"], "SGD": ["SG"],
    "THB": ["TH"], "TRY": ["TR"], "ZAR": ["ZA"],
}


def holiday_dates_by_currency(currencies, years):
    """Public holidays in each currency's home market or in the US (P2.3).

    Inputs: list of currencies (keys of HOLIDAY_CALENDARS) and an iterable of years.
    Output: dict currency -> set of datetime.date.
    The `holidays` package reconstructs historical calendars from rules; it may
    miss ad hoc holidays (for example one-off bridge days or mourning days).
    """
    import holidays as holidays_package

    years = list(years)
    us = set(holidays_package.country_holidays("US", years=years))
    result = {}
    for currency in currencies:
        dates = set(us)
        for code in HOLIDAY_CALENDARS[currency]:
            if code.startswith("X"):
                dates |= set(holidays_package.financial_holidays(code, years=years))
            else:
                dates |= set(holidays_package.country_holidays(code, years=years))
        result[currency] = dates
    return result


def _in_stale_run(series, min_run=5):
    """Boolean Series: True on days inside a run of >= min_run identical consecutive values.

    Same definition as data.stale_runs (missing values dropped first), applied day by day.
    """
    valid = series.dropna()
    flag = pd.Series(False, index=series.index)
    if valid.empty:
        return flag
    run_id = (valid != valid.shift()).cumsum()
    run_length = valid.groupby(run_id).transform("size")
    flag.loc[valid.index] = (run_length >= min_run).to_numpy()
    return flag


def zero_spread_diagnosis(quotes, holiday_dates):
    """D2.4 artifact categories for every zero-spread day (P2.3).

    Inputs
    - quotes: output of half_spreads_from_quotes.
    - holiday_dates: dict currency -> set of dates that are a public holiday in
      the home country or in the US (built with the `holidays` package).

    For each currency and component (spot; points), every zero-spread day is
    flagged in five categories (a day can be in several):
    1 holiday; 2 repeated quote (bid, ask and last all identical to the previous
    available weekday); 3 inside a stale run of >= 5 identical PX_LAST values
    (raw spot last, or reconstructed raw points last); 4 bid = ask = last;
    5 isolated (previous and next available weekday have a positive spread).
    This is a data-quality diagnosis, not a trading rule, so category 5 may use
    the next day (like the Stage 0 screens). Replacement is backward-only.

    Output: DataFrame with one row per (currency, component, zero-spread date)
    and boolean columns holiday, repeated_quote, stale_run, bid_ask_last_equal,
    isolated, any_category.
    """
    frames = []
    for currency, block in quotes.groupby("currency"):
        block = block.set_index("date").sort_index()
        holidays_ccy = holiday_dates.get(currency, set())
        for component, prefix, zero_col, positive in [
            ("spot", "s", "spot_zero", ~block["spot_missing"] & ~block["spot_zero"]),
            ("points", "p", "points_zero", ~block["points_missing"] & ~block["points_zero"] & ~block["points_negative"]),
        ]:
            bid, ask, last = block[f"{prefix}_bid_raw"], block[f"{prefix}_ask_raw"], block[f"{prefix}_last_raw"]
            # comparisons with the previous / next AVAILABLE weekday = previous / next row of this currency
            repeated = (bid == bid.shift(1)) & (ask == ask.shift(1)) & (last == last.shift(1))
            stale = _in_stale_run(last)
            if component == "spot":
                equal = (bid == ask) & (ask == last)
            else:
                # reconstructed raw points are rounded to 6 decimals, so floating-point
                # noise from the inversion cannot break an exact equality
                equal = block[zero_col] & (last == bid)
            isolated = positive.shift(1, fill_value=False) & positive.shift(-1, fill_value=False)
            zero_days = block.index[block[zero_col]]
            if len(zero_days) == 0:
                continue
            frame = pd.DataFrame({
                "currency": currency, "component": component, "date": zero_days,
                "holiday": [d.date() in holidays_ccy for d in zero_days],
                "repeated_quote": repeated.loc[zero_days].to_numpy(),
                "stale_run": stale.loc[zero_days].to_numpy(),
                "bid_ask_last_equal": equal.loc[zero_days].to_numpy(),
                "isolated": isolated.loc[zero_days].to_numpy(),
            })
            frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    categories = ["holiday", "repeated_quote", "stale_run", "bid_ask_last_equal", "isolated"]
    result["any_category"] = result[categories].any(axis=1)
    return result


def diagnosis_summary(diagnosis, threshold=0.80):
    """Per currency and component: zero-spread days, share in each category,
    share in at least one, and the D2.4 verdict (>= 80% -> treat all as missing;
    otherwise "STOP: report to Theo"). Also the number of days caught by each
    category alone (in that category and in no other), and, for information, the
    share in at least one category other than bid = ask = last (the verdict does
    not use it)."""
    categories = ["holiday", "repeated_quote", "stale_run", "bid_ask_last_equal", "isolated"]
    grouped = diagnosis.groupby(["currency", "component"])
    summary = grouped[categories + ["any_category"]].mean().add_prefix("share_")
    summary.insert(0, "zero_spread_days", grouped.size())
    n_cats = diagnosis[categories].sum(axis=1)
    for cat in categories:
        only = diagnosis[cat] & (n_cats == 1)
        summary[f"only_{cat}"] = only.groupby([diagnosis["currency"], diagnosis["component"]]).sum()
    others = [c for c in categories if c != "bid_ask_last_equal"]
    summary["share_any_excluding_bid_ask_last_equal"] = (
        diagnosis[others].any(axis=1).groupby([diagnosis["currency"], diagnosis["component"]]).mean())
    summary["verdict"] = np.where(summary["share_any_category"] >= threshold,
                                  "artifact: all zero spreads treated as missing", "STOP: report to Theo")
    return summary.reset_index()


def effective_half_spreads(quotes, artifact_components, windows=(20, 60, 250), min_positive=5):
    """Effective daily log half-spreads after the D2.4 treatment (P2.5).

    Inputs
    - quotes: output of half_spreads_from_quotes.
    - artifact_components: set of (currency, component) pairs whose zero spreads
      are treated as missing quotes (D2.4 verdicts plus Theo's decisions).
      Zero spreads of other pairs are kept as 0 (status "observed_zero").
    - windows, min_positive: the LOCKED replacement windows (20, 60, 250
      weekdays) and the minimum number of positive observations (5).

    Rules, per currency and component (spot; points), on every weekday from
    the currency's first to its last quote row:
    - "observed": a positive quoted half-spread, used as is.
    - points only, "observed_floored": the raw points spread is positive but
      h^P = h^F - h^S <= 0 in logs; h^P is set to 0 (conservative) and the day
      is not used as a positive observation.
    - "replaced": a missing quote (no row, bid or ask missing, crossed, negative
      points spread, or an artifact zero) gets the median of the POSITIVE
      observed half-spreads of the same currency and component over the 20
      weekdays ending at the day (inclusive), if at least 5 exist; otherwise
      60, otherwise 250 weekdays. Only days on or before the day are used
      (backward-looking, no look-ahead).
    - "unresolved": no window has 5 positive values; h_effective is NaN.
    The forward is rebuilt as h^F_eff = h^S_eff + h^P_eff.

    Output: long DataFrame with columns date, currency, component ("spot",
    "points", "forward"), h_quoted, h_effective, status, replacement_reason,
    window_used. Timing: the value dated d uses quotes up to d only.
    """
    frames = []
    for currency, block in quotes.groupby("currency"):
        block = block.set_index("date").sort_index()
        days = pd.bdate_range(block.index.min(), block.index.max())
        block = block.reindex(days)
        no_row = block["currency"].isna()
        effective = {}
        for component in SPREAD_COMPONENTS:
            if component == "spot":
                quoted = block["h_spot"]
                missing = block["spot_missing"].fillna(True).astype(bool)
                zero = block["spot_zero"].fillna(False).astype(bool)
                crossed = block["spot_crossed"].fillna(False).astype(bool)
                negative = pd.Series(False, index=days)
                floored = pd.Series(False, index=days)
            else:
                quoted = block["h_points"]
                missing = block["points_missing"].fillna(True).astype(bool)
                zero = block["points_zero"].fillna(False).astype(bool)
                crossed = (block["forward_crossed"].fillna(False) | block["spot_crossed"].fillna(False)).astype(bool)
                negative = block["points_negative"].fillna(False).astype(bool)
                floored = ~missing & ~zero & ~negative & (quoted <= 0)
            artifact = (currency, component) in artifact_components
            positive = ~missing & ~zero & ~negative & ~floored
            reason = pd.Series(None, index=days, dtype=object)
            reason[missing] = "missing_bid_ask"
            reason[missing & crossed] = "crossed_quote"
            reason[no_row] = "no_quote_row"
            reason[negative] = "negative_points_spread"
            if artifact:
                reason[zero] = "zero_spread_artifact"
            needs = reason.notna()
            positive_values = quoted.where(positive)
            replacement = pd.Series(np.nan, index=days)
            window_used = pd.Series(np.nan, index=days)
            for window in windows:
                median = positive_values.rolling(window, min_periods=min_positive).median()
                fill = needs & replacement.isna() & median.notna()
                replacement[fill] = median[fill]
                window_used[fill] = window
            h_eff = quoted.where(positive)
            h_eff[floored] = 0.0
            if not artifact:
                h_eff[zero] = 0.0
            h_eff[needs] = replacement[needs]
            status = pd.Series("observed", index=days, dtype=object)
            status[floored] = "observed_floored"
            if not artifact:
                status[zero] = "observed_zero"
            status[needs] = np.where(replacement[needs].notna(), "replaced", "unresolved")
            effective[component] = h_eff
            frames.append(pd.DataFrame({"date": days, "currency": currency, "component": component,
                                        "h_quoted": quoted.to_numpy(), "h_effective": h_eff.to_numpy(),
                                        "status": status.to_numpy(), "replacement_reason": reason.to_numpy(),
                                        "window_used": window_used.to_numpy()}))
        spot_status = frames[-2]["status"].to_numpy()
        points_status = frames[-1]["status"].to_numpy()
        forward_status = np.where((spot_status == "unresolved") | (points_status == "unresolved"), "unresolved",
                                  np.where((spot_status == "replaced") | (points_status == "replaced"), "built_from_replaced",
                                           np.where(points_status == "observed_floored", "observed_floored", "observed")))
        frames.append(pd.DataFrame({"date": days, "currency": currency, "component": "forward",
                                    "h_quoted": block["h_forward"].to_numpy(),
                                    "h_effective": (effective["spot"] + effective["points"]).to_numpy(),
                                    "status": forward_status, "replacement_reason": None, "window_used": np.nan}))
    return pd.concat(frames, ignore_index=True)


def trade_day_half_spreads(effective_wide, source_dates):
    """Effective half-spreads on the D0.6 source date of each month-end (P2.6).

    Inputs
    - effective_wide: DataFrame (weekday x currency) of one component's
      effective half-spreads.
    - source_dates: DataFrame (month-end x currency) of source dates (the day
      the month-end mid came from), from data.month_end_source_dates.
    Output: DataFrame (month-end x currency); NaN where there is no source date.
    Timing: dated by the month-end; the value is the spread on its source date,
    which is on or before the month-end.
    """
    out = pd.DataFrame(np.nan, index=source_dates.index, columns=source_dates.columns)
    for currency in source_dates.columns:
        if currency not in effective_wide.columns:
            continue
        days = pd.to_datetime(source_dates[currency])
        valid = days.notna()
        out.loc[valid, currency] = effective_wide[currency].reindex(days[valid]).to_numpy()
    return out


def full_round_trip_costs(paired, h_fwd_month_end, h_spot_month_end, h_spot_daily, exits=None):
    """D2.1 cost: every position opens at the forward ask/bid at t and closes at the spot bid/ask at t+1.

    cost_{i,t+1} = |w_{i,t}| (h^F_{i,t} + h^S_{i,t+1})

    Inputs
    - paired: output of pair_weights_with_returns (formation_date,
      realization_date, currency, weight, currency_return); for vol-targeted
      portfolios the weights are s_t w_t.
    - h_fwd_month_end, h_spot_month_end: trade_day_half_spreads tables of the
      1M forward and spot (month-end x currency).
    - h_spot_daily: effective spot half-spreads (weekday x currency), used for
      D1.7 early exits, which close at the spot bid/ask of the exit day.
    - exits: optional DataFrame (formation_date, currency, exit_date) of D1.7
      early exits.
    Output: (positions, portfolio_cost)
    - positions: paired plus h_fwd_t, h_spot_t1, exit_date, cost (at 1x);
    - portfolio_cost: Series of the summed cost, indexed by realization date
      t+1 (D1.12): the whole round trip formed at t is charged to the return
      dated t+1.
    """
    positions = paired.copy()
    positions["h_fwd_t"] = h_fwd_month_end.stack().reindex(
        pd.MultiIndex.from_frame(positions[["formation_date", "currency"]])).to_numpy()
    positions["h_spot_t1"] = h_spot_month_end.stack().reindex(
        pd.MultiIndex.from_frame(positions[["realization_date", "currency"]])).to_numpy()
    positions["exit_date"] = pd.NaT
    if exits is not None and len(exits):
        key = exits.set_index(["formation_date", "currency"])["exit_date"]
        exit_dates = key.reindex(pd.MultiIndex.from_frame(positions[["formation_date", "currency"]])).to_numpy()
        positions["exit_date"] = pd.to_datetime(exit_dates)
        has_exit = positions["exit_date"].notna()
        positions.loc[has_exit, "h_spot_t1"] = [h_spot_daily.loc[d, c] for d, c in
                                                zip(positions.loc[has_exit, "exit_date"], positions.loc[has_exit, "currency"])]
    positions["cost"] = positions["weight"].abs() * (positions["h_fwd_t"] + positions["h_spot_t1"])
    portfolio_cost = positions.groupby("realization_date")["cost"].sum(min_count=1)
    portfolio_cost.name = "cost"
    return positions, portfolio_cost


def trading_realistic_costs(weights, h_spot_month_end, h_points_month_end, h_fwd_month_end, calendar,
                            ndf_currencies=NDF_CURRENCIES, h_spot_daily=None, exits=None):
    """D2.2 cost: FX-swap rolls for deliverable forwards, NDFs settle at the fixing (P2.9).

    For each formation month-end t and currency i (weights w scaled for
    vol-targeted portfolios; w_{t-1} = 0 at the first formation month):
    - deliverable: continuing part c = min(|w_{t-1}|, |w_t|) if same sign, else 0;
      cost = c h^P_t + (|w_{t-1}| - c) h^S_t + (|w_t| - c) h^F_t
      (rolled part pays the points half-spread through an FX swap; the reduced
      or closed part pays the spot half-spread; the new or increased part pays
      the outright forward half-spread);
    - NDF: cost = |w_t| h^F_t (the maturing NDF settles at the fixing without a spread).
    D1.7 early exits (formed at t, closed on exit_date) pay |w_t| h^S on the exit
    day, charged to the return dated t+1, and the position counts as new at t+1.
    The cost of trades at t is charged to the return dated t+1 (D1.12). Only
    formation dates whose t+1 is in the calendar are used, so no terminal
    liquidation after the last paired formation date is charged.

    Output: (by_currency, portfolio_cost): DataFrame (realization date x
    currency) and its row sum, both indexed by realization date t+1.
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    w = weights.fillna(0.0)
    w = w[w.index.isin(next_date.index)]
    previous = w.shift(1).fillna(0.0)
    exit_cost = pd.DataFrame(0.0, index=w.index, columns=w.columns)
    if exits is not None and len(exits):
        for _, row in exits.iterrows():
            t, currency = row["formation_date"], row["currency"]
            if t not in w.index or currency not in w.columns or w.loc[t, currency] == 0:
                continue
            exit_cost.loc[t, currency] = abs(w.loc[t, currency]) * h_spot_daily.loc[row["exit_date"], currency]
            later = w.index[w.index > t]
            if len(later):
                previous.loc[later[0], currency] = 0.0
    cols = w.columns
    h_s = h_spot_month_end.reindex(index=w.index, columns=cols)
    h_p = h_points_month_end.reindex(index=w.index, columns=cols)
    h_f = h_fwd_month_end.reindex(index=w.index, columns=cols)
    a_now, a_prev = w.abs(), previous.abs()
    same_sign = (np.sign(w) == np.sign(previous)) & (w != 0)
    continuing = np.minimum(a_now, a_prev).where(same_sign, 0.0)

    def term(amount, h):
        return (amount * h).where(amount > 0, 0.0)

    deliverable = term(continuing, h_p) + term(a_prev - continuing, h_s) + term(a_now - continuing, h_f)
    ndf = term(a_now, h_f)
    ndf_columns = [c for c in cols if c in ndf_currencies]
    by_currency = deliverable.copy()
    by_currency[ndf_columns] = ndf[ndf_columns]
    by_currency = by_currency + exit_cost
    by_currency.index = next_date.loc[w.index].to_numpy()
    by_currency.index.name = "realization_date"
    portfolio_cost = by_currency.sum(axis=1, min_count=1)
    portfolio_cost.name = "cost"
    return by_currency, portfolio_cost


def net_returns(gross, cost, multiplier=1.0):
    """Net return = gross - multiplier x cost (both realization-dated, aligned on the gross index)."""
    return gross - multiplier * cost.reindex(gross.index)


def breakeven_multiplier(gross, cost):
    """Break-even cost multiplier m* = mean(gross) / mean(cost at 1x) (P2.8).

    Returns NaN if the mean gross return is zero or negative ("n/a").
    """
    mean_gross, mean_cost = gross.mean(), cost.reindex(gross.index).mean()
    if not mean_gross > 0:
        return np.nan
    return mean_gross / mean_cost


# ---------------------------------------------------------------------------
# Stage 4: signal to strategy (decisions D4.1 to D4.12)
# ---------------------------------------------------------------------------
# Every function below takes or returns formation-dated weights or scales
# (dated t) or realization-dated returns and costs (dated t+1). Weights meet
# returns only through pair_weights_with_returns.
STAGE4_SCENARIOS = {"d21_0.5x": ("d21", 0.5), "d22_1x": ("d22", 1.0), "d21_1x": ("d21", 1.0)}  # D2.10


def score_rank_weights(score, membership, k):
    """Long the k highest-score and short the k lowest-score members (D1.2 rule, any score; D4.2).

    Inputs: score (formation month-end x currency), membership (boolean, same
    index), k. The rule is exactly that of carry_rank_weights: only members
    with a valid score at t are ranked (others sit out, D1.7); ties are broken
    alphabetically; the P1.4 small cross-section rule applies; weights are
    +-1/k_t. carry_rank_weights never uses a property specific to carry (only
    the ordering of the values), so this function calls it with the score in
    place of carry, which guarantees that both stay identical.
    Output: (weights, ranks, info) as carry_rank_weights. Timing: dated t.
    """
    return carry_rank_weights(score, membership, k)


def inverse_vol_leg_weights(weights, sigma):
    """Inverse-volatility weights within each leg of a long/short portfolio (D4.4, P4.6).

    w_{i,t} = sign(w^base_{i,t}) (1 / sigma_{i,t}) / sum_{j in leg} (1 / sigma_{j,t}),
    so each leg's absolute weights sum to 1 and the selected currencies and
    signs are those of the baseline.
    Inputs: weights (formation month-end x currency, the baseline weights, 0 =
    not held); sigma (forecast vols sigma_hat_{i,t}, same layout, known at t).
    Fallback: if any held currency of a leg has no positive finite sigma at t,
    that leg uses equal weights (1 / n_leg) that month.
    Output: (new_weights, info); info has one row per formation date and leg
    with n_held, fallback (bool) and max_share (largest |w| in the leg).
    Timing: dated t.
    """
    sigma = sigma.reindex(index=weights.index, columns=weights.columns)
    new_weights = pd.DataFrame(0.0, index=weights.index, columns=weights.columns)
    info_rows = []
    for t in weights.index:
        for leg, sign in [("long", 1.0), ("short", -1.0)]:
            held = weights.columns[(np.sign(weights.loc[t]) == sign).to_numpy()]
            if len(held) == 0:
                continue
            leg_sigma = sigma.loc[t, held]
            fallback = bool(leg_sigma.isna().any() or (leg_sigma <= 0).any())
            raw = pd.Series(1.0, index=held) if fallback else 1.0 / leg_sigma
            leg_weights = raw / raw.sum()
            new_weights.loc[t, held] = sign * leg_weights.to_numpy()
            info_rows.append({"formation_date": t, "leg": leg, "n_held": len(held), "fallback": fallback,
                              "max_share": float(leg_weights.max())})
    return new_weights, pd.DataFrame(info_rows)


def scale_weights(weights, scale):
    """Scaled weights s_t w_t for a formation-dated scale Series (D4.3, D4.5).

    Months where the scale is missing are dropped: the variant does not exist
    there (for example S1 before its first forecast). Output: DataFrame
    (formation month-end x currency), dated t.
    """
    scale = scale.dropna()
    common = weights.index.intersection(scale.index)
    return weights.loc[common].mul(scale.loc[common], axis=0)


def spread_inputs_from_panel(half_spreads_daily, fx_month_end, calendar, currencies):
    """Trade-day half-spreads for the cost functions, built exactly as notebook 04 (P4.12).

    Inputs: half_spreads_daily (long: date, currency, component, h_effective;
    notebook 04 output), fx_month_end (for the D0.6 source dates), calendar,
    currencies (column order).
    Output: dict with
    - h_spot, h_points, h_fwd: month-end x currency effective half-spreads on
      the source date of the month-end (spot source date for spot, 1M forward
      source date for points and forward), dated by the month-end;
    - h_spot_daily: weekday x currency effective spot half-spreads (for D1.7
      early exits, which close at the exit-day spot bid or ask).
    """
    wide = {c: half_spreads_daily[half_spreads_daily["component"] == c].pivot(index="date", columns="currency", values="h_effective")
            for c in ("spot", "points", "forward")}
    from src import data as D
    source_spot = D.month_end_source_dates(fx_month_end, "SPOT").reindex(index=calendar, columns=currencies)
    source_fwd = D.month_end_source_dates(fx_month_end, "FWD_1M").reindex(index=calendar, columns=currencies)
    return {"h_spot": trade_day_half_spreads(wide["spot"], source_spot),
            "h_points": trade_day_half_spreads(wide["points"], source_fwd),
            "h_fwd": trade_day_half_spreads(wide["forward"], source_fwd),
            "h_spot_daily": wide["spot"]}


def early_exits_table(currency_returns_monthly):
    """D1.7 early exits (formation_date, currency, exit_date) from currency_returns_monthly (P4.12)."""
    exits = currency_returns_monthly[currency_returns_monthly["early_exit"]]
    return exits[["formation_date", "currency", "exit_date"]].copy()


def strategy_net_returns(weights, currency_returns, calendar, spread_inputs, exits=None):
    """Gross return, cost and net return of any formation-dated weight table (the shared cost helper, H2).

    Steps: pair_weights_with_returns -> portfolio_returns (gross); D2.1 cost
    with full_round_trip_costs; D2.2 cost with trading_realistic_costs. Scaled
    or reweighted weights enter both cost functions directly (D4.12).
    Inputs: weights (formation month-end x currency), currency_returns
    (realization month-end x currency), calendar, spread_inputs (from
    spread_inputs_from_panel), exits (from early_exits_table).
    Output: DataFrame indexed by realization date t+1 with gross_return and,
    for each scenario s in d21_0.5x, d22_1x, d21_1x (D2.10), cost_{s} and
    net_{s} = gross_return - cost_{s}. The whole round trip of the position
    formed at t is charged to the return dated t+1 (D1.12). A month in which
    every weight is zero (trigger scale 0) has gross return 0 and D2.1 cost 0;
    under D2.2 it pays for closing the previous month's positions.
    """
    paired = pair_weights_with_returns(weights, currency_returns, calendar)
    # every formation date with a realization date in the returns index gets a return, including
    # months in which all weights are zero (a trigger scale of 0): their gross return is 0
    calendar_index = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar_index[1:], index=calendar_index[:-1])
    formation = weights.index[weights.index.isin(next_date.index)]
    realization = pd.DatetimeIndex(next_date.loc[formation].to_numpy())
    realization = realization[realization.isin(currency_returns.index)]
    gross = portfolio_returns(paired).reindex(realization, fill_value=0.0)
    without_positions = realization.difference(pd.DatetimeIndex(paired["realization_date"].unique()))
    _, cost_d21 = full_round_trip_costs(paired, spread_inputs["h_fwd"], spread_inputs["h_spot"],
                                        spread_inputs["h_spot_daily"], exits)
    _, cost_d22 = trading_realistic_costs(weights, spread_inputs["h_spot"], spread_inputs["h_points"], spread_inputs["h_fwd"],
                                          calendar, h_spot_daily=spread_inputs["h_spot_daily"], exits=exits)
    cost_d21 = cost_d21.reindex(gross.index)
    cost_d21.loc[without_positions] = 0.0          # no position, no D2.1 cost (D2.2 still charges the closing trades)
    base_cost = {"d21": cost_d21, "d22": cost_d22.reindex(gross.index)}
    out = pd.DataFrame({"gross_return": gross})
    for scenario, (model, multiplier) in STAGE4_SCENARIOS.items():
        out[f"cost_{scenario}"] = multiplier * base_cost[model]
        out[f"net_{scenario}"] = out["gross_return"] - out[f"cost_{scenario}"]
    out.index.name = "realization_date"
    return out


HAR_TERMS = ["log_rv_w", "log_rv_m", "log_rv_q"]


def har_vol_forecasts(har_terms, targets, calendar, min_train=60):
    """Real-time fitted HAR forecast of portfolio volatility (S1, D4.3, D4.7, P4.7).

    Inputs
    - har_terms: DataFrame indexed by formation month-end t with log_rv_w,
      log_rv_m, log_rv_q (plain RV of the current-weight pseudo-portfolio, D3.3,
      D3.17), known at t;
    - targets: Series of log plain RV indexed by realization month-end t+1;
    - calendar; min_train (minimum number of training pairs, D3.8).
    Method, for every formation date t with all three terms:
    1. pair terms dated s with targets dated s+1 (stats.pair_predictors_with_targets);
    2. training set = complete pairs with realization date <= t (targets known
       at the close of t); if fewer than min_train, no forecast (status
       "short_training");
    3. OLS of the target on a constant and the three terms; f_t = forecast
       from the terms at t; v_t = SSR / (n - k);
    4. sigma_hat_t = exp(f_t + v_t / 2), the mean of a lognormal RV.
    The formation month's own target (dated t+1) is never required: whether a
    position exists never depends on a future value.
    Output: DataFrame indexed by formation date with forecast_log, resid_var,
    sigma_hat, n_train, coef_const, coef_log_rv_w, coef_log_rv_m, coef_log_rv_q,
    status ("ok", "short_training", "missing_terms"). Timing: dated t.
    """
    from src import stats as S
    predictors = har_terms[HAR_TERMS].rename_axis("formation_date").reset_index()
    target_frame = pd.DataFrame({"realization_date": targets.index, "target": targets.to_numpy()})
    pairs = S.pair_predictors_with_targets(predictors, target_frame, calendar).dropna(subset=["target", *HAR_TERMS])
    rows = []
    for t in har_terms.index:
        x_t = har_terms.loc[t, HAR_TERMS]
        row = {"formation_date": t, "forecast_log": np.nan, "resid_var": np.nan, "sigma_hat": np.nan, "n_train": 0,
               **{f"coef_{c}": np.nan for c in ["const", *HAR_TERMS]}}
        train = pairs[pairs["realization_date"] <= t]
        row["n_train"] = len(train)
        if x_t.isna().any():
            row["status"] = "missing_terms"
        elif len(train) < min_train:
            row["status"] = "short_training"
        else:
            fit = S.ols(train["target"], S.add_constant(train[HAR_TERMS]))
            forecast_log = float(fit["params"]["const"] + x_t.to_numpy(dtype=float) @ fit["params"][HAR_TERMS].to_numpy())
            resid_var = float(np.sum(fit["residuals"] ** 2) / (fit["n"] - fit["k"]))
            row.update({"forecast_log": forecast_log, "resid_var": resid_var, "sigma_hat": np.exp(forecast_log + 0.5 * resid_var),
                        "status": "ok", **{f"coef_{c}": fit["params"][c] for c in ["const", *HAR_TERMS]}})
        rows.append(row)
    return pd.DataFrame(rows).set_index("formation_date")


def atm_portfolio_vol(weights_t, atm_vol_t, daily_returns, t, window=63, min_obs=42):
    """Portfolio volatility from implied vols and historical correlations (S3, D4.3, P4.9).

    sigma_hat_t = sqrt(w_t' D_t R_t D_t w_t), D_t = diag(ATM_{i,t} / 100) over the held currencies.
    Inputs: weights_t (Series currency -> weight at t; zeros ignored),
    atm_vol_t (Series currency -> 1M ATM implied vol in vol points at t),
    daily_returns (wide, date x currency, corrected D1.5 daily returns), t.
    R_t: sample correlation matrix over the last `window` weekday rows dated
    <= t (day t included), pairwise with at least `min_obs` observations (P1.6).
    Output: dict with sigma_hat (annualized; NaN if not computable), status
    ("ok", "not_started", "short_history" if R_t has a missing entry,
    "missing_atm" if a held currency has no ATM vol), and corr (R_t).
    Timing: dated t; uses data up to and including t only.
    """
    held = weights_t[weights_t != 0]
    atm = atm_vol_t.reindex(held.index)
    history = daily_returns.loc[daily_returns.index <= t, held.index]
    if len(history) < window:
        return {"sigma_hat": np.nan, "status": "not_started", "corr": None}
    corr = history.iloc[-window:].corr(min_periods=min_obs)
    if corr.isna().to_numpy().any():
        return {"sigma_hat": np.nan, "status": "short_history", "corr": corr}
    if atm.isna().any() or (atm <= 0).any():
        return {"sigma_hat": np.nan, "status": "missing_atm", "corr": corr}
    dw = held.to_numpy() * atm.to_numpy() / 100.0
    return {"sigma_hat": float(np.sqrt(dw @ corr.to_numpy() @ dw)), "status": "ok", "corr": corr}


# ---------------------------------------------------------------------------
# Stage 6: intra-month (daily) risk management (decisions D6.2 to D6.9)
# ---------------------------------------------------------------------------
# Three dates matter here. A rule's SIGNAL day d is the close at which the
# information is known. The EXECUTION day e is the close at which the trade is
# done (the next weekday after d under D6.2, or d itself in the same-close
# diagnostic). A trade done at the close of e first affects the daily return
# dated the weekday after e. Monthly results stay dated by realization t+1 (D1.12).
def _exit_dates(exits):
    """{(formation_date, currency): exit_date} for D1.7 early exits (empty dict if none)."""
    if exits is None or len(exits) == 0:
        return {}
    return {(row.formation_date, row.currency): row.exit_date for row in exits.itertuples()}


def intra_month_scale_paths(weights, start_scale, target_scale, calendar, observed, execution="next_close",
                            exits=None):
    """Daily in-force exposure scales of a monthly portfolio under an intra-month rule (the timing engine, D6.2, P6.4, P6.5).

    Inputs
    - weights: unscaled monthly weights (formation month-end x currency; 0 = not held).
    - start_scale: Series indexed by formation date t, the scale s0_t set at the
      month-end rebalance. Months with a missing start scale are not part of the
      variant (as scale_weights).
    - target_scale: Series indexed by weekday d, the scale the rule wants given
      the information at the close of d; NaN = no new decision on d.
    - calendar: month-end calendar.
    - observed: weekday x currency boolean table, True where the currency's spot
      price of that day is observed (not forward-filled, after D3.2).
    - execution: "next_close" (tradable, D6.2: decided at the close of d, done at
      the close of the next weekday) or "same_close" (diagnostic only, done at
      the close of d).
    - exits: optional D1.7 early exits (formation_date, currency, exit_date).

    Rules
    - For the holding month (t, t+1], only signal days t < d < t+1 are used, in
      order. The portfolio's decided scale starts at s0_t; a target that is not
      NaN and differs from the decided scale is a decision, with portfolio
      execution day e (next weekday after d, or d). If e >= t+1 the decision is
      void: the month-end rebalance supersedes it.
    - Per currency (P6.5): on each weekday e_i < t+1 on which its price is
      observed, a held currency moves to the latest decided scale among the
      decisions with e <= e_i, if that differs from its current scale. So a
      currency whose market is closed on e trades on its next observed day
      (delayed), and a newer decision that is known by then is executed in the
      same single trade. A currency with no observed day left keeps its scale to
      the month-end. A currency closed through a D1.7 early exit makes no trade
      after its exit day.
    - In-force scale s_{i,tau}, the scale that earns the daily return dated tau
      in (t, t+1]: the scale after all of currency i's trades executed at closes
      strictly before tau.

    Output: dict with
    - paths: long DataFrame date (return day tau), formation_date, currency, scale;
    - trades: DataFrame formation_date, currency, signal_date,
      portfolio_execution_date, execution_date, old_scale, new_scale, delayed
      (execution_date > portfolio_execution_date); variant_id is left to the caller;
    - end_scale: DataFrame (formation date x currency), the scale held at the
      close of t+1 (or of the exit day): s_{i,end};
    - decisions: DataFrame formation_date, signal_date, portfolio_execution_date,
      old_scale, new_scale, void;
    - start_scale: the start scales s0_t of the months in the variant.
    """
    if execution not in ("next_close", "same_close"):
        raise ValueError("execution must be 'next_close' or 'same_close'")
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    start_scale = start_scale.dropna()
    exit_of = _exit_dates(exits)
    targets = target_scale.dropna()
    path_rows, trade_rows, decision_rows, end_rows = [], [], [], []
    for t in weights.index:
        if t not in start_scale.index or t not in next_date.index:
            continue
        t1 = next_date.loc[t]
        s0 = float(start_scale.loc[t])
        days = pd.bdate_range(t, t1)[1:]                   # return days tau in (t, t+1]
        signal_days = targets.index[(targets.index > t) & (targets.index < t1)]
        decisions, decided = [], s0                       # decisions: (e, signal day, new decided scale)
        for d in signal_days:
            target = float(targets.loc[d])
            if target == decided:
                continue
            e = d + pd.offsets.BDay(1) if execution == "next_close" else d
            void = bool(e >= t1)
            decision_rows.append((t, d, e, decided, target, void))
            if not void:
                decisions.append((e, d, target))
            decided = target
        held = weights.loc[t]
        held = held[held != 0]
        for currency in held.index:
            exit_day = exit_of.get((t, currency))
            last_day = exit_day if exit_day is not None and not pd.isna(exit_day) else t1
            current, trades_of_currency = s0, []
            if decisions:
                obs = observed[currency].reindex(days).fillna(False).to_numpy() if currency in observed.columns \
                    else np.zeros(len(days), dtype=bool)
                for day, is_observed in zip(days, obs):
                    if day >= t1 or day > last_day:
                        break
                    if not is_observed:
                        continue
                    known = [dec for dec in decisions if dec[0] <= day]
                    if not known:
                        continue
                    e, d, target = known[-1]
                    if target != current:
                        trades_of_currency.append((day, target))
                        trade_rows.append((t, currency, d, e, day, current, target, bool(day > e)))
                        current = target
            # in-force scale: trades executed at closes strictly before the return day
            scale, k = s0, 0
            for tau in days:
                while k < len(trades_of_currency) and trades_of_currency[k][0] < tau:
                    scale = trades_of_currency[k][1]
                    k += 1
                path_rows.append((tau, t, currency, scale))
            end_rows.append((t, currency, current))
    paths = pd.DataFrame(path_rows, columns=["date", "formation_date", "currency", "scale"])
    trades = pd.DataFrame(trade_rows, columns=["formation_date", "currency", "signal_date", "portfolio_execution_date",
                                               "execution_date", "old_scale", "new_scale", "delayed"])
    decisions = pd.DataFrame(decision_rows, columns=["formation_date", "signal_date", "portfolio_execution_date",
                                                     "old_scale", "new_scale", "void"])
    end = pd.DataFrame(end_rows, columns=["formation_date", "currency", "scale"])
    end_scale = end.pivot(index="formation_date", columns="currency", values="scale") if len(end) else pd.DataFrame()
    used_start = start_scale[start_scale.index.isin(end_scale.index)] if len(end_scale) else start_scale.iloc[:0]
    return {"paths": paths, "trades": trades, "end_scale": end_scale, "decisions": decisions,
            "start_scale": used_start}


def trading_realistic_costs_held(weights_new, previous_held, h_spot_month_end, h_points_month_end, h_fwd_month_end,
                                 calendar, ndf_currencies=NDF_CURRENCIES, h_spot_daily=None, exits=None,
                                 exit_positions=None):
    """D2.2 month-end cost when the position held before the rebalance is given explicitly (D6.8, P6.6).

    Same rule as trading_realistic_costs (FX-swap roll of the continuing part,
    spot for the reduced or closed part, outright forward for the new or
    increased part; NDFs pay |w_t| h^F_t), except that the previous position of
    currency i at the rebalance t is previous_held_{i,t} instead of w_{i,t-1}.
    Stage 6 passes previous_held_{i,t} = w_{i,t-1} s_{i,end}(t-1), the position
    actually held at the end of the previous month after intra-month trades.
    With previous_held = weights_new.shift(1) the result equals
    trading_realistic_costs exactly (checked in notebook 11).

    Inputs: weights_new (formation month-end x currency, the position opened at
    t, i.e. s0_t w_t); previous_held (same layout, indexed by the rebalance date
    t; missing = 0); the month-end half-spread tables; calendar; exits (D1.7);
    exit_positions (optional, same layout as weights_new: the position closed on
    the exit day; default weights_new). An exited position pays |exit position|
    h^S on its exit day, and counts as new at the next rebalance (previous = 0).
    Output: (by_currency, portfolio_cost), indexed by realization date t+1 (D1.12).
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    w = weights_new.fillna(0.0)
    w = w[w.index.isin(next_date.index)]
    previous = previous_held.reindex(index=w.index, columns=w.columns).fillna(0.0)
    closed = w if exit_positions is None else exit_positions.reindex(index=w.index, columns=w.columns).fillna(0.0)
    exit_cost = pd.DataFrame(0.0, index=w.index, columns=w.columns)
    if exits is not None and len(exits):
        for _, row in exits.iterrows():
            t, currency = row["formation_date"], row["currency"]
            if t not in w.index or currency not in w.columns or w.loc[t, currency] == 0:
                continue
            exit_cost.loc[t, currency] = abs(closed.loc[t, currency]) * h_spot_daily.loc[row["exit_date"], currency]
            later = w.index[w.index > t]
            if len(later):
                previous.loc[later[0], currency] = 0.0
    cols = w.columns
    h_s = h_spot_month_end.reindex(index=w.index, columns=cols)
    h_p = h_points_month_end.reindex(index=w.index, columns=cols)
    h_f = h_fwd_month_end.reindex(index=w.index, columns=cols)
    a_now, a_prev = w.abs(), previous.abs()
    same_sign = (np.sign(w) == np.sign(previous)) & (w != 0)
    continuing = np.minimum(a_now, a_prev).where(same_sign, 0.0)

    def term(amount, h):
        return (amount * h).where(amount > 0, 0.0)

    deliverable = term(continuing, h_p) + term(a_prev - continuing, h_s) + term(a_now - continuing, h_f)
    ndf = term(a_now, h_f)
    ndf_columns = [c for c in cols if c in ndf_currencies]
    by_currency = deliverable.copy()
    by_currency[ndf_columns] = ndf[ndf_columns]
    by_currency = by_currency + exit_cost
    by_currency.index = next_date.loc[w.index].to_numpy()
    by_currency.index.name = "realization_date"
    portfolio_cost = by_currency.sum(axis=1, min_count=1)
    portfolio_cost.name = "cost"
    return by_currency, portfolio_cost


def screen_intra_month_spreads(half_spreads_daily, trades, window=63, min_positive=20, spike=10.0, revert=2.0):
    """Extreme-quote screen for the half-spreads paid by intra-month trades (D6.9, P6.7).

    For each executed trade, the paid component is `spot` for a reduction and
    `forward` (the outright forward, spot plus points) for an increase (D6.8);
    h = its effective half-spread on the execution day e_i. m = the median of the
    positive effective values of the same currency and component over the
    `window` weekdays ending at e_i - 1 (at least `min_positive` positive values,
    otherwise no screen). If h > spike x m and the value on the next weekday is
    <= revert x m (an isolated spike that reverts), h is replaced by m and the
    trade is flagged. Month-end trade-day spreads are never screened.

    Inputs: half_spreads_daily (long: date, currency, component, h_effective);
    trades (from intra_month_scale_paths, with a variant_id column added).
    Output: (trades_out, hits)
    - trades_out: trades plus component, h_quoted, median_63, h_next, screened, h_used;
    - hits: one row per screened (currency, component, execution_date) with the
      values in basis points (h_quoted_bp, median_bp, h_next_bp, h_used_bp) and
      the variant_ids whose trades were screened.
    Timing: m uses days before e_i only; the next-day value is used as a
    data-validity test (as D3.2), never as a trading signal.
    """
    out = trades.copy()
    if out.empty:
        for column in ["component", "h_quoted", "median_63", "h_next", "screened", "h_used"]:
            out[column] = pd.Series(dtype=float)
        return out, pd.DataFrame(columns=["currency", "component", "execution_date", "h_quoted_bp", "median_bp",
                                          "h_next_bp", "h_used_bp", "variant_ids"])
    out["component"] = np.where(out["new_scale"] < out["old_scale"], "spot", "forward")
    wide = {c: half_spreads_daily[half_spreads_daily["component"] == c].pivot(index="date", columns="currency",
                                                                               values="h_effective").sort_index()
            for c in ("spot", "forward")}
    cache = {}
    quoted, median, nxt = [], [], []
    for row in out.itertuples():
        key = (row.currency, row.component, row.execution_date)
        if key not in cache:
            series = wide[row.component][row.currency]
            position = series.index.get_loc(row.execution_date)
            h = series.iloc[position]
            history = series.iloc[max(0, position - window):position]
            positive = history[history > 0]
            m = float(positive.median()) if len(positive) >= min_positive else np.nan
            h_next = series.iloc[position + 1] if position + 1 < len(series) else np.nan
            cache[key] = (h, m, h_next)
        h, m, h_next = cache[key]
        quoted.append(h)
        median.append(m)
        nxt.append(h_next)
    out["h_quoted"], out["median_63"], out["h_next"] = quoted, median, nxt
    out["screened"] = (out["median_63"].notna() & (out["h_quoted"] > spike * out["median_63"])
                       & (out["h_next"] <= revert * out["median_63"]))
    out["h_used"] = out["h_quoted"].where(~out["screened"], out["median_63"])
    flagged = out[out["screened"]]
    if "variant_id" not in flagged.columns:
        flagged = flagged.assign(variant_id="")
    hits = (flagged.groupby(["currency", "component", "execution_date"])
            .agg(h_quoted=("h_quoted", "first"), median=("median_63", "first"), h_next=("h_next", "first"),
                 h_used=("h_used", "first"), variant_ids=("variant_id", lambda v: ";".join(sorted(set(v)))))
            .reset_index())
    for column in ["h_quoted", "median", "h_next", "h_used"]:
        hits[f"{column}_bp"] = 1e4 * hits.pop(column)
    hits = hits[["currency", "component", "execution_date", "h_quoted_bp", "median_bp", "h_next_bp", "h_used_bp",
                 "variant_ids"]]
    return out, hits


def intra_month_strategy_returns(weights, scale_paths, currency_returns, daily_returns_clean, calendar,
                                 spread_inputs, intra_spreads, exits=None):
    """Gross returns, D2.1 and D2.2 costs and net returns of a monthly portfolio with intra-month scale changes (D6.7, D6.8, P6.6).

    Gross (realization month t+1):
      R_{t+1} = sum_i w_{i,t} [ s0_t r_{i,t+1} + sum_{tau in (t,t+1]} (s_{i,tau} - s0_t) r^clean_{i,tau} ]
    with r_{i,t+1} the monthly return (D1.4, D1.7) and r^clean the D1.5 daily
    return after D3.2. The first part is computed exactly as
    strategy_net_returns on the weights s0_t w_t, and the second part is added;
    it is exactly 0 in a month without an intra-month trade, so monthly rules
    are reproduced exactly. Days after a D1.7 exit day are not counted.

    D2.1 (at 1x): per held currency |w_{i,t}| [ s0_t h^F_{i,t} + sum_trades |ds| h_{i,e_i}
    + s_{i,end} h^S_{i,t+1} ], with h_{i,e_i} the screened spot (reduction) or
    forward (increase) half-spread of the execution day, and h^S_{i,t+1} the
    month-end spot half-spread on its D0.6 source date (the exit-day value for a
    D1.7 exit).
    D2.2 (at 1x): month-end trades as trading_realistic_costs, with the previous
    position w_{i,t-1} s_{i,end}(t-1) (trading_realistic_costs_held); D1.7 exits
    close the held position |w| s_end at the exit-day spot half-spread (D2.12);
    intra-month trades cost |w_{i,t}| |ds| h_{i,e_i}, as under D2.1.
    Every cost of the holding month is charged to the return dated t+1 (D1.12).

    Inputs: weights (unscaled, formation month-end x currency); scale_paths
    (output of intra_month_scale_paths); currency_returns (realization month-end
    x currency); daily_returns_clean (weekday x currency, D1.5 after D3.2);
    calendar; spread_inputs (spread_inputs_from_panel); intra_spreads (the
    trades with h_used, from screen_intra_month_spreads); exits (D1.7).
    Output: DataFrame indexed by realization date with gross_return and, for
    each scenario s in d21_0.5x, d22_1x, d21_1x, cost_{s}, cost_intra_{s} (the
    intra-month part of cost_{s}) and net_{s}, so that
    stats.compare_strategies works unchanged.
    """
    calendar = pd.DatetimeIndex(calendar)
    next_date = pd.Series(calendar[1:], index=calendar[:-1])
    end_scale = scale_paths["end_scale"]
    formation = end_scale.index
    s0 = scale_paths["start_scale"]
    w = weights.reindex(index=formation).fillna(0.0)
    scaled = w.mul(s0.reindex(formation), axis=0)
    base = strategy_net_returns(scaled, currency_returns, calendar, spread_inputs, exits)

    # intra-month gross adjustment: w_i sum_tau (s_{i,tau} - s0) r^clean_{i,tau}
    paths = scale_paths["paths"].copy()
    paths["s0"] = s0.reindex(paths["formation_date"]).to_numpy()
    moved = paths[paths["scale"] != paths["s0"]]
    exit_of = _exit_dates(exits)
    adjust = pd.Series(0.0, index=base.index)
    if len(moved):
        stacked = daily_returns_clean.stack()
        r = stacked.reindex(pd.MultiIndex.from_arrays([moved["date"], moved["currency"]])).to_numpy()
        weight = w.stack().reindex(pd.MultiIndex.from_arrays([moved["formation_date"], moved["currency"]])).to_numpy()
        keep = np.array([not (exit_of.get((f, c)) is not None and d > exit_of[(f, c)])
                         for f, c, d in zip(moved["formation_date"], moved["currency"], moved["date"])], dtype=bool)
        contribution = pd.Series(weight * (moved["scale"].to_numpy() - moved["s0"].to_numpy()) * r)
        if np.isnan(contribution[keep]).any():
            raise ValueError("missing clean daily return on a day with a changed scale")
        realization = next_date.reindex(moved["formation_date"]).to_numpy()
        by_month = contribution[keep].groupby(realization[keep]).sum()
        adjust = adjust.add(by_month.reindex(adjust.index).fillna(0.0), fill_value=0.0)

    # intra-month trade costs at 1x: |w_{i,t}| |ds| h_{i,e_i}
    trades = intra_spreads
    intra = pd.Series(0.0, index=base.index)
    if len(trades):
        weight = w.stack().reindex(pd.MultiIndex.from_arrays([trades["formation_date"], trades["currency"]])).to_numpy()
        trade_cost = np.abs(weight) * (trades["new_scale"] - trades["old_scale"]).abs().to_numpy() * trades["h_used"].to_numpy()
        if np.isnan(trade_cost).any():
            raise ValueError("an intra-month trade has no half-spread on its execution day")
        realization = next_date.reindex(trades["formation_date"]).to_numpy()
        intra = intra.add(pd.Series(trade_cost).groupby(realization).sum().reindex(intra.index).fillna(0.0),
                          fill_value=0.0)

    # D2.1 correction for the closing leg: |w| (s_end - s0) h^S_{t+1} (0 without trades)
    end = end_scale.reindex(columns=w.columns)
    paired = pair_weights_with_returns(scaled, currency_returns, calendar)
    positions, _ = full_round_trip_costs(paired, spread_inputs["h_fwd"], spread_inputs["h_spot"],
                                         spread_inputs["h_spot_daily"], exits)
    key = pd.MultiIndex.from_frame(positions[["formation_date", "currency"]])
    s_end = end.stack().reindex(key).to_numpy()
    s_start = s0.reindex(positions["formation_date"]).to_numpy()
    unscaled = w.stack().reindex(key).to_numpy()
    closing = pd.Series(np.abs(unscaled) * (s_end - s_start) * positions["h_spot_t1"].to_numpy())
    closing_by_month = closing.groupby(positions["realization_date"].to_numpy()).sum()
    d21 = base["cost_d21_1x"] + closing_by_month.reindex(base.index).fillna(0.0) + intra

    # D2.2 with the previous position actually held at the end of the previous month
    previous_held = (w * end.reindex(index=w.index).fillna(0.0)).shift(1)
    exit_positions = w * end.reindex(index=w.index).fillna(0.0)
    _, d22_month_end = trading_realistic_costs_held(scaled, previous_held, spread_inputs["h_spot"],
                                                    spread_inputs["h_points"], spread_inputs["h_fwd"], calendar,
                                                    h_spot_daily=spread_inputs["h_spot_daily"], exits=exits,
                                                    exit_positions=exit_positions)
    d22 = d22_month_end.reindex(base.index) + intra

    out = pd.DataFrame({"gross_return": base["gross_return"] + adjust.reindex(base.index)})
    model_cost = {"d21": d21, "d22": d22}
    for scenario, (model, multiplier) in STAGE4_SCENARIOS.items():
        out[f"cost_{scenario}"] = multiplier * model_cost[model]
        out[f"cost_intra_{scenario}"] = multiplier * intra
        out[f"net_{scenario}"] = out["gross_return"] - out[f"cost_{scenario}"]
    out.index.name = "realization_date"
    return out



# ---------------------------------------------------------------------------
# Stage 7: helpers for the single evaluation run (notebook 13; D7.9, P7.19).
# Each function moves logic that notebooks 08, 09 or 11 defined locally, with
# no change in behaviour, so that notebook 13 rebuilds the frozen series with
# the same code. The earlier notebooks are not modified.
# ---------------------------------------------------------------------------
def from_first_position(weights):
    """Drop the leading months without any position (notebooks 08 and 09, unchanged).

    Input: formation-dated weights (month-end x currency, 0 = not held).
    Output: (trimmed weights starting at the first month with a position,
    number of months without any position after that start). A variant starts
    at its first portfolio. Timing: formation-dated, as the input.
    """
    has_position = weights.abs().sum(axis=1) > 0
    first = has_position.idxmax()
    trimmed = weights.loc[first:]
    return trimmed, int((~has_position.loc[first:]).sum())


def effective_half_spreads_by_period(quotes, artifacts_before, artifacts_from, split_date, **kwargs):
    """D2.4 effective half-spreads with a different artifact set before and from a split date (Stage 7, D7.14).

    Inputs: quotes (half_spreads_from_quotes); artifacts_before, the
    (currency, component) pairs whose zero spreads are treated as missing on
    days before `split_date` (the Stage 2 verdicts, D2.4 and D2.7);
    artifacts_from, the pairs treated as missing on days from `split_date` on
    (the evaluation-period diagnosis of notebook 12, D7.14); other keyword
    arguments go to effective_half_spreads.
    The replacement medians use only POSITIVE observed spreads, which do not
    depend on the artifact set, so running effective_half_spreads with each set
    and taking each day from the run of its own period is exact. The backward
    windows (20, 60, 250 weekdays) run across the split.
    Output: as effective_half_spreads. Timing: the value dated d uses quotes up
    to d only.
    """
    split_date = pd.Timestamp(split_date)
    before = effective_half_spreads(quotes, artifacts_before, **kwargs)
    after = effective_half_spreads(quotes, artifacts_from, **kwargs)
    keys = ["date", "currency", "component"]
    if not before[keys].equals(after[keys]):
        raise ValueError("the two runs do not have the same rows")
    use_after = (after["date"] >= split_date).to_numpy()
    out = before.copy()
    out.loc[use_after] = after.loc[use_after].to_numpy()
    return out


def run_intra_month_variant(weights, start_scale, target_scale, calendar, observed, half_spreads_daily, currency_returns,
                            daily_returns_clean, spread_inputs, exits=None, execution="next_close", variant_id=""):
    """Timing engine, D6.9 spread screen and intra-month returns of one Stage 6 variant (notebook 11 `run_engine`, unchanged).

    Inputs: unscaled monthly weights; start_scale (formation-dated s0_t);
    target_scale (weekday-dated, NaN = no decision); calendar; observed
    (weekday x currency, True where the spot price is observed after D3.2);
    half_spreads_daily (long, D2.4 effective spreads); currency_returns
    (realization-dated monthly returns); daily_returns_clean (D1.5 after D3.2);
    spread_inputs (spread_inputs_from_panel); exits (D1.7); execution.
    Output: (run, result). run holds paths, trades (with the screened
    half-spreads), hits, end_scale, decisions and start_scale;
    result is the realization-dated DataFrame of intra_month_strategy_returns.
    Timing: decisions at the close of d, execution at the close of d+1 (D6.2).
    """
    paths = intra_month_scale_paths(weights, start_scale, target_scale, calendar, observed, execution=execution, exits=exits)
    trades, hits = screen_intra_month_spreads(half_spreads_daily, paths["trades"].assign(variant_id=variant_id))
    result = intra_month_strategy_returns(weights, paths, currency_returns, daily_returns_clean, calendar, spread_inputs,
                                          trades, exits)
    run = {"paths": paths["paths"], "trades": trades, "hits": hits, "end_scale": paths["end_scale"],
           "decisions": paths["decisions"], "start_scale": paths["start_scale"]}
    return run, result


def weekly_vol_targets(weights, daily_returns, calendar, sigma_star, method, cap=2.0):
    """Rule A weekly re-estimation targets (D6.3; notebook 11 Step 4, unchanged).

    For each holding month (t, t+1] of the unscaled weights and each Friday f
    with t < f < t+1: sigma_hat_f = ex_ante_vol of the weights w_t with daily
    returns dated <= f (`method` "sample" or "ewma", as D1.6), and the target
    scale min(sigma* / sigma_hat_f, cap); NaN if the forecast status is not ok.
    Inputs: weights (formation month-end x currency), daily_returns (D1.5,
    weekday x currency), calendar, sigma_star (the D1.6 discovery value), method.
    Output: DataFrame indexed by Friday (date) with formation_date, sigma_hat,
    status and target. Timing: known at the close of the Friday; executed at the
    next close by the timing engine.
    """
    calendar = pd.DatetimeIndex(calendar)
    weekdays = pd.bdate_range(calendar[0], calendar[-1])
    fridays = weekdays[weekdays.dayofweek == 4]
    rows = []
    for t, t1 in zip(calendar[:-1], calendar[1:]):
        if t not in weights.index:
            continue
        for friday in fridays[(fridays > t) & (fridays < t1)]:
            forecast = ex_ante_vol(weights.loc[t], daily_returns, friday, method=method)
            target = min(sigma_star / forecast["sigma_hat"], cap) if forecast["status"] == "ok" else np.nan
            rows.append({"date": friday, "formation_date": t, "sigma_hat": forecast["sigma_hat"], "status": forecast["status"],
                         "target": target})
    return pd.DataFrame(rows).set_index("date")


def series_turnover_exposure(weights, start_scale, calendar, run=None):
    """Turnover, gross exposure and mean scale per formation month of any series (notebook 11 metric helpers, unchanged).

    Inputs: unscaled weights w_t (formation month-end x currency); start_scale
    s0_t (formation-dated; 1 for unscaled series); calendar; run (output of
    run_intra_month_variant for a Stage 6 variant, else None).
    - turnover_t: the month-end trade from the position held at the end of the
      previous month to s0_t w_t, plus the intra-month trades |w_t| |ds| in
      (t, t+1]; the first month is dropped (as turnover);
    - gross_exposure_t: mean over the return days of sum_i |w_i| s_{i,tau}
      (s0_t |w| for a series without intra-month trades);
    - mean_scale_t: gross_exposure_t / sum_i |w_{i,t}|.
    For a series without intra-month trades these equal turnover(s0 w),
    sum |s0 w| and s0 (notebooks 08 and 09).
    Output: DataFrame indexed by formation date with turnover, gross_exposure,
    mean_scale (turnover NaN in the first month).
    """
    calendar = pd.DatetimeIndex(calendar)
    s0 = start_scale.dropna()
    form = s0.index[s0.index.isin(calendar[:-1]) & s0.index.isin(weights.index)]   # formation dates with a realization month
    w_v = weights.reindex(form).fillna(0.0)
    opened = w_v.mul(s0.reindex(form), axis=0)
    held_end = opened if run is None else w_v * run["end_scale"].reindex(index=form, columns=w_v.columns).fillna(0.0)
    month_end = (opened - held_end.shift(1)).abs().sum(axis=1).iloc[1:]
    intra = pd.Series(0.0, index=month_end.index)
    if run is not None and len(run["trades"]):
        tr = run["trades"]
        size = (w_v.stack().reindex(pd.MultiIndex.from_arrays([tr["formation_date"], tr["currency"]])).abs().to_numpy()
                * (tr["new_scale"] - tr["old_scale"]).abs().to_numpy())
        intra = intra.add(pd.Series(size).groupby(tr["formation_date"].to_numpy()).sum(), fill_value=0.0).reindex(month_end.index)
    abs_w = w_v.abs().sum(axis=1)
    if run is not None:
        p = run["paths"]
        weight = w_v.stack().reindex(pd.MultiIndex.from_arrays([p["formation_date"], p["currency"]])).abs().to_numpy()
        day = pd.DataFrame({"formation_date": p["formation_date"].to_numpy(), "date": p["date"].to_numpy(),
                            "exposure": weight * p["scale"].to_numpy()})
        gross_exposure = day.groupby(["formation_date", "date"])["exposure"].sum().groupby(level=0).mean().reindex(w_v.index)
    else:
        gross_exposure = opened.abs().sum(axis=1)
    return pd.DataFrame({"turnover": (month_end + intra).reindex(form), "gross_exposure": gross_exposure,
                         "mean_scale": gross_exposure / abs_w})
