"""Loading and cleaning helpers for the FX carry project.

Every later notebook loads processed data through `load_processed`, which drops
the evaluation period by default. The split dates below are the single place in
the code where they are defined. See docs/decision_log.md (D0.1) for the decision.

Data layers:
- data/raw/: files as delivered (read only by notebook 00).
- data/interim/: four category files built by notebook 00 (read only by
  notebook 01, through `load_interim`).
- data/processed/: panels built by notebook 01 (read by every later stage,
  through `load_processed`).

Conventions used throughout (see docs/data_dictionary.md):
- Spot S and forward F are USD per unit of foreign currency after conversion.
- Raw forward tickers hold forward points; outright = spot + points / scale,
  computed in the ticker's own quote direction before any inversion.
- Risk reversals are sign-aligned so that higher = more expensive protection
  against foreign-currency depreciation.
"""

from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Sample split (LOCKED, decision D0.1 in docs/decision_log.md).
# Do not change these without an explicit new decision by Theo.
# ---------------------------------------------------------------------------
SAMPLE_START = pd.Timestamp("2007-01-01")
DISCOVERY_END = pd.Timestamp("2018-06-30")
VALIDATION_START = pd.Timestamp("2018-07-01")
VALIDATION_END = pd.Timestamp("2021-06-30")
EVALUATION_START = pd.Timestamp("2021-07-01")
SAMPLE_END = pd.Timestamp("2026-06-30")

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
INTERIM_DIR = REPO_ROOT / "data" / "interim"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"

# Interim category files (decision D0.13) and the raw files each one combines.
INTERIM_CATEGORIES = {
    "fx_spot_forward": ["g10_fx_spot_forward_long", "em_fx_spot_forward_long"],
    "fx_options": ["g10_fx_options_long", "em_fx_options_long"],
    "rates": ["g10_interest_rates_long", "g10_rates_gaps_long", "em_interest_rates_long",
              "em_onshore_rates_long", "usd_riskfree_long"],
    "macro": ["global_risk_long", "macro_market_proxies_long", "em_risk_long", "fx_carry_benchmarks_long"],
}


# ---------------------------------------------------------------------------
# Raw loading and reshaping
# ---------------------------------------------------------------------------
def load_raw_long(path, keep_raw_string=False, drop_after_sample_end=True):
    """Load one raw long-format parquet file.

    Inputs
    - path: file path (str or Path), or a bare file stem such as
      "g10_fx_spot_forward_long" which is looked up in data/raw/.
    - keep_raw_string: if True, keep the original `value` column as
      `value_raw` so parsing failures can be inspected.
    - drop_after_sample_end: if True, drop rows dated after SAMPLE_END
      (2026-06-30). Those dates are outside the research sample.

    Output
    - DataFrame with columns date (datetime64), ticker, field, value (float).
      Values that cannot be parsed as numbers become NaN.

    Timing: dates are as delivered (Bloomberg close of that day). No shifting.
    """
    path = Path(path)
    if path.suffix != ".parquet":
        path = RAW_DIR / f"{path.name}.parquet"
    raw = pd.read_parquet(path)
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(raw["date"]),
            "ticker": raw["ticker"].astype(str),
            "field": raw["field"].astype(str),
            "value": pd.to_numeric(raw["value"], errors="coerce"),
        }
    )
    if keep_raw_string:
        out["value_raw"] = raw["value"]
    if drop_after_sample_end:
        out = out[out["date"] <= SAMPLE_END]
    return out.reset_index(drop=True)


def pivot_long_to_wide(df, field):
    """Pivot a long table to wide format for one field.

    Inputs
    - df: long DataFrame with columns date, ticker, field, value.
    - field: e.g. "PX_LAST", "PX_BID" or "PX_ASK".

    Output
    - DataFrame indexed by date, one column per ticker. Raises an error if a
      (date, ticker) pair appears more than once, so duplicates can never be
      silently averaged.
    """
    subset = df[df["field"] == field]
    return subset.pivot(index="date", columns="ticker", values="value").sort_index()


def drop_weekends(df, date_col="date"):
    """Drop Saturday and Sunday rows (the FX trading calendar is Mon-Fri).

    Input: DataFrame with a datetime column `date_col` (or a DatetimeIndex if
    date_col is None). Output: same DataFrame without weekend rows.
    """
    dates = df.index if date_col is None else df[date_col]
    return df[pd.DatetimeIndex(dates).dayofweek < 5]


def filter_dates(df, end=VALIDATION_END, date_col="date"):
    """Keep only rows dated on or before `end` (default: validation end).

    Used in Stage 0 to restrict every value-based check to pre-evaluation data.
    Works on a date column or, if date_col is None, on the index.
    """
    dates = df.index if date_col is None else df[date_col]
    return df[pd.DatetimeIndex(dates) <= end]


# ---------------------------------------------------------------------------
# FX conversions
# ---------------------------------------------------------------------------
def forward_points_to_outright(spot, points, scale):
    """Convert forward points to an outright forward.

    F_quote = S_quote + points / scale, in the ticker's own quote direction
    (apply BEFORE any inversion to USD per foreign).

    Inputs: spot and points as floats, Series or DataFrames on the same dates;
    scale as a positive number (1, 10, 100, 1000 or 10000).
    Output: outright forward, same shape as the inputs.
    Timing: same date as the inputs.
    """
    return spot + points / scale


def to_usd_per_foreign(bid, mid, ask, quote_direction):
    """Express bid, mid and ask in USD per unit of foreign currency.

    Inputs
    - bid, mid, ask: quotes in the raw direction (floats or Series).
    - quote_direction: "USD_PER_FOREIGN" (e.g. AUDUSD) or "FOREIGN_PER_USD"
      (e.g. USDJPY).

    Output
    - (bid, mid, ask) in USD per foreign. For FOREIGN_PER_USD quotes the
      reciprocal is taken and bid and ask swap: the new bid is 1 / old ask and
      the new ask is 1 / old bid, so that bid < ask is preserved.
    Timing: unchanged.
    """
    if quote_direction == "USD_PER_FOREIGN":
        return bid, mid, ask
    if quote_direction == "FOREIGN_PER_USD":
        return 1.0 / ask, 1.0 / mid, 1.0 / bid
    raise ValueError(f"Unknown quote_direction: {quote_direction}")


def align_risk_reversal(rr, option_quote_direction):
    """Sign-align a risk reversal to 'protection against foreign depreciation'.

    A Bloomberg RR is vol(call on base ccy) - vol(put on base ccy).
    - XXXUSD (foreign is the base): a put on the base is protection against
      foreign depreciation, so expensive protection means RR < 0. Aligned = -RR.
    - USDXXX (USD is the base): a USD call is a put on the foreign currency,
      so expensive protection means RR > 0. Aligned = +RR.

    Output: aligned RR (higher = more expensive downside protection on the
    foreign currency). Timing: unchanged.
    """
    if option_quote_direction == "XXXUSD":
        return -rr
    if option_quote_direction == "USDXXX":
        return rr
    raise ValueError(f"Unknown option_quote_direction: {option_quote_direction}")


def implied_annual_differential(spot_usd_per_foreign, fwd_usd_per_foreign, tenor_months):
    """Annualized interest differential implied by a forward (approximation).

    c = log(S) - log(F) with S, F in USD per foreign. Under covered interest
    parity c is approximately (i_foreign - i_usd) * tenor_months / 12, so the
    annualized differential is c * 12 / tenor_months. This ignores day-count
    and the exact spot/forward value dates (an error of a few percent of the
    differential itself, far smaller than the factor-10 errors we screen for).

    Output: annualized differential in decimal units (0.05 = 5% per year).
    """
    carry = np.log(spot_usd_per_foreign) - np.log(fwd_usd_per_foreign)
    return carry * 12.0 / tenor_months


# ---------------------------------------------------------------------------
# Calendar helpers
# ---------------------------------------------------------------------------
def last_weekday_of_month(dates):
    """Return the last Monday-Friday date of the calendar month of each date.

    Input: DatetimeIndex, Series of datetimes, or a single Timestamp.
    Output: same type with each date replaced by its month's last weekday.
    """
    calendar_month_end = pd.to_datetime(dates) + pd.offsets.MonthEnd(0)
    if isinstance(calendar_month_end, pd.Timestamp):
        return _roll_back_to_weekday(calendar_month_end.normalize())
    return calendar_month_end.map(lambda d: _roll_back_to_weekday(d.normalize()))


def _roll_back_to_weekday(date):
    """Move a date back to the nearest Monday-Friday (unchanged if a weekday)."""
    while date.dayofweek >= 5:
        date = date - pd.Timedelta(days=1)
    return date


def month_end_values(daily_df, max_fallback_days=3, key_columns=None):
    """Take one observation per calendar month at the month-end date.

    Rule (PROPOSED in Stage 0):
    - The month-end date is the last weekday (Mon-Fri) of the calendar month.
    - Use the row on that date if all `key_columns` are non-missing there.
    - Otherwise use the most recent earlier weekday, at most
      `max_fallback_days` weekdays back, on which all key columns are
      non-missing. Backward only, so no look-ahead is possible.
    - Otherwise the month is left missing.
    - All columns are taken from the same source date, so e.g. spot and
      forward for one currency always come from the same day.

    Inputs
    - daily_df: DataFrame indexed by date (weekdays), one column per series.
    - max_fallback_days: number of weekdays the rule may step back.
    - key_columns: columns that must be non-missing on the source date
      (default: all columns).

    Output
    - DataFrame indexed by month-end date (last weekday of the month) with the
      same columns plus `source_date` (date the values come from) and
      `is_fallback` (True if source_date is earlier than the month-end date).
      Months with no usable date have NaN values and NaT source_date.
    Timing: every value is known at the close of its month-end date.
    """
    if key_columns is None:
        key_columns = list(daily_df.columns)
    daily_df = daily_df.sort_index()
    usable = daily_df[key_columns].notna().all(axis=1)

    months = pd.period_range(daily_df.index.min(), daily_df.index.max(), freq="M")
    rows = []
    for month in months:
        target = _roll_back_to_weekday(month.to_timestamp(how="end").normalize())
        window = pd.bdate_range(end=target, periods=max_fallback_days + 1)
        candidates = [d for d in window[::-1] if d in usable.index and usable.loc[d]]
        if candidates:
            source = candidates[0]
            row = daily_df.loc[source].to_dict()
            row.update({"source_date": source, "is_fallback": source != target})
        else:
            row = {col: np.nan for col in daily_df.columns}
            row.update({"source_date": pd.NaT, "is_fallback": False})
        row["date"] = target
        rows.append(row)
    result = pd.DataFrame(rows).set_index("date")
    return result[list(daily_df.columns) + ["source_date", "is_fallback"]]


def apply_publication_lag(monthly_series, lag_months):
    """Shift a low-frequency series to the month-end at which it is usable.

    Inputs
    - monthly_series: Series indexed by the reference-period end date
      (e.g. 2007-01-31 for January CPI, 2007-03-31 for Q1 GDP).
    - lag_months: number of months after the reference month at which the
      value is first used. 1 means "usable from the month-end of m+1".

    Output
    - DataFrame indexed by the availability date (last weekday of the month
      reference month + lag_months) with columns `value` and
      `reference_period` (the reference-period end date the value describes).
    Timing: a value indexed at month-end t was published on or before t under
    the assumed lag, so it may be used at t.
    """
    ref_month = pd.DatetimeIndex(monthly_series.index).to_period("M")
    available_month = ref_month + lag_months
    available_date = [
        _roll_back_to_weekday(p.to_timestamp(how="end").normalize()) for p in available_month
    ]
    return pd.DataFrame(
        {
            "value": monthly_series.to_numpy(),
            "reference_period": pd.DatetimeIndex(monthly_series.index),
        },
        index=pd.DatetimeIndex(available_date, name="date"),
    )


# ---------------------------------------------------------------------------
# Data-quality screens
# ---------------------------------------------------------------------------
def weekday_coverage(series):
    """Share of weekdays between the first and last valid date that have data.

    Input: Series indexed by date. Output: float in [0, 1] (NaN if empty).
    This is metadata (availability), not a statistic of values.
    """
    valid = series.dropna()
    if valid.empty:
        return np.nan
    weekdays = pd.bdate_range(valid.index.min(), valid.index.max())
    observed = pd.DatetimeIndex(valid.index)
    return observed[observed.dayofweek < 5].nunique() / len(weekdays)


def stale_runs(series, min_run=5):
    """Find runs of identical consecutive values.

    Input: Series indexed by date (missing values are dropped first, so a
    run is "identical across consecutive available observations").
    Output: DataFrame with start, end, length, value for every run of length
    >= min_run, sorted by length (longest first).
    """
    valid = series.dropna()
    if valid.empty:
        return pd.DataFrame(columns=["start", "end", "length", "value"])
    run_id = (valid != valid.shift()).cumsum()
    grouped = valid.groupby(run_id)
    runs = pd.DataFrame(
        {
            "start": grouped.apply(lambda s: s.index.min()),
            "end": grouped.apply(lambda s: s.index.max()),
            "length": grouped.size(),
            "value": grouped.first(),
        }
    )
    runs = runs[runs["length"] >= min_run]
    return runs.sort_values("length", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Processed data access (all later stages must use this)
# ---------------------------------------------------------------------------
def load_processed(name, include_evaluation=False):
    """Load a processed panel from data/processed/ with the evaluation guard.

    Inputs
    - name: file stem, e.g. "fx_daily" or "fx_month_end".
    - include_evaluation: if False (default), drop every row dated after
      VALIDATION_END (2021-06-30). Only Stage 7 may set this to True.

    Output: DataFrame. Rows dated after SAMPLE_END are always dropped.
    The date is taken from a `date` column if present, else from the index.
    """
    panel = pd.read_parquet(PROCESSED_DIR / f"{name}.parquet")
    end = SAMPLE_END if include_evaluation else VALIDATION_END
    if "date" in panel.columns:
        panel = panel[panel["date"] <= end]
    else:
        panel = panel[pd.DatetimeIndex(panel.index) <= end]
    return panel


def load_interim(category, include_evaluation=False):
    """Load one interim category file from data/interim/ with the evaluation guard.

    Only notebook 01 may call this. Later stages must not read data/interim/;
    they load the processed panels with `load_processed`.

    Inputs
    - category: "fx_spot_forward", "fx_options", "rates" or "macro".
    - include_evaluation: if False (default), drop every row dated after
      VALIDATION_END (2021-06-30). Notebook 01 sets it to True only in the
      cells that build the processed panels by mechanical transformation.

    Output: long DataFrame with columns date, ticker, field, value, source_file,
    as written by notebook 00 (numbers parsed, rows after SAMPLE_END dropped,
    the 7 duplicate macro tickers removed, nothing else cleaned).
    """
    if category not in INTERIM_CATEGORIES:
        raise ValueError(f"unknown interim category {category!r}; expected one of {list(INTERIM_CATEGORIES)}")
    frame = pd.read_parquet(INTERIM_DIR / f"{category}_long.parquet")
    end = SAMPLE_END if include_evaluation else VALIDATION_END
    return frame[frame["date"] <= end].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Stage 1 helpers: periods, month-end calendar, month-end price tables
# ---------------------------------------------------------------------------
def assign_period(dates):
    """Map realization dates to their sample period (decision D0.2).

    Input: DatetimeIndex, Series or list of dates. For monthly returns these
    must be REALIZATION dates (t+1), because an observation belongs to the
    period in which its outcome is realized.

    Output: numpy array of strings, "discovery" (date <= DISCOVERY_END) or
    "validation" (VALIDATION_START <= date <= VALIDATION_END).

    Raises ValueError for any date after VALIDATION_END, so evaluation-period
    returns can never be assigned to a period by accident before Stage 7.
    """
    dates = pd.DatetimeIndex(pd.to_datetime(dates))
    if (dates > VALIDATION_END).any():
        raise ValueError(f"dates after VALIDATION_END ({VALIDATION_END.date()}) found: evaluation period")
    if (dates < SAMPLE_START).any():
        raise ValueError("dates before SAMPLE_START found")
    return np.where(dates <= DISCOVERY_END, "discovery", "validation")


def month_end_calendar(start=SAMPLE_START, end=VALIDATION_END):
    """List of month-end dates: the last weekday (Mon-Fri) of each month (D0.6).

    Inputs: start and end dates (inclusive by month). The default end is
    VALIDATION_END, so the calendar never reaches the evaluation period.
    Output: DatetimeIndex named "date", e.g. 2007-01-31, 2007-02-28, ...,
    2021-06-30 (174 dates for the default range).

    In Stage 1 "t+1" always means the next date in this calendar (P1.2).
    """
    months = pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="M")
    dates = [_roll_back_to_weekday(m.to_timestamp(how="end").normalize()) for m in months]
    dates = [d for d in dates if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
    return pd.DatetimeIndex(dates, name="date")


def month_end_price_table(fx_month_end, instrument):
    """Wide month-end price table using the D1.4 price rule.

    Inputs
    - fx_month_end: the processed panel (columns date, currency, instrument,
      mid, last, ...), as returned by load_processed("fx_month_end").
    - instrument: e.g. "SPOT" or "FWD_1M".

    Output: (price, price_is_last_fallback)
    - price: DataFrame (month-end date x currency), USD per foreign. Mid where
      available, otherwise PX_LAST (D1.4).
    - price_is_last_fallback: boolean DataFrame, True where PX_LAST was used
      because mid was missing.
    Timing: indexed by the month-end date t; the value comes from the D0.6
    `source_date`, which is t or up to 3 weekdays earlier, so it is known at t.
    """
    rows = fx_month_end[fx_month_end["instrument"] == instrument]
    mid = rows.pivot(index="date", columns="currency", values="mid").sort_index()
    last = rows.pivot(index="date", columns="currency", values="last").sort_index()
    price = mid.where(mid.notna(), last)
    price_is_last_fallback = mid.isna() & last.notna()
    return price, price_is_last_fallback


def month_end_source_dates(fx_month_end, instrument="SPOT"):
    """Wide table (month-end date x currency) of the D0.6 `source_date`.

    Used to explain differences between month-end and daily prices: when the
    source date is earlier than the month-end date, a fallback day was used.
    """
    rows = fx_month_end[fx_month_end["instrument"] == instrument]
    return rows.pivot(index="date", columns="currency", values="source_date").sort_index()


def daily_price_table(fx_daily, instrument="SPOT"):
    """Wide daily price table (date x currency) using the D1.4 price rule.

    Mid where available, otherwise PX_LAST. Returns (price, price_is_last_fallback).
    Dates are as in the processed panel (weekdays with data); no filling here.
    Timing: the value dated d is the New York close of day d.
    """
    rows = fx_daily[fx_daily["instrument"] == instrument]
    mid = rows.pivot(index="date", columns="currency", values="mid").sort_index()
    last = rows.pivot(index="date", columns="currency", values="last").sort_index()
    price = mid.where(mid.notna(), last)
    price_is_last_fallback = mid.isna() & last.notna()
    return price, price_is_last_fallback


# ---------------------------------------------------------------------------
# Stage 3: data-validity rule for daily spot (decision D3.2)
# ---------------------------------------------------------------------------
def neutralize_bad_prints(daily_returns, sigma_window=63, min_obs=42, threshold=8.0, reversal=0.10):
    """Find and neutralize isolated bad prints in daily spot returns (D3.2, P3.4).

    Rule, for currency i on day d (rows are consecutive weekdays):
    - sigma_hat = standard deviation (ddof = 1) of the non-filled `spot_return`
      values over the `sigma_window` weekdays ending at d-1, with at least
      `min_obs` non-filled values (otherwise no test on day d);
    - day d is a bad print if |r_d| > threshold * sigma_hat AND
      |r_d + r_{d+1}| <= reversal * |r_d| (the move is reversed the next day).
    sigma_hat is computed from the uncorrected returns.

    Treatment: the price of day d is treated as missing and forward-filled,
    so r_d -> 0 and r_{d+1} -> r_d + r_{d+1}; day d is marked `price_filled`.
    The daily return is rebuilt as spot_return + carry_accrual (D1.5).

    Input: long daily panel as `currency_returns_daily` (date, currency,
    spot_return, carry_accrual, price_filled, ...), one row per weekday.
    Output: (corrected, hits)
    - corrected: copy of the panel with spot_return, daily_return and
      price_filled updated and a new boolean column `bad_print_neutralized`;
    - hits: DataFrame currency, date, next_date, r_d, r_next, sigma_hat, ratio
      (= |r_d| / sigma_hat).
    Timing: a DATA-VALIDITY rule. It looks at day d+1, so it is applied to the
    data before any signal is built and is never a trading rule.
    """
    frames, hits = [], []
    for currency, group in daily_returns.sort_values(["currency", "date"]).groupby("currency"):
        g = group.reset_index(drop=True).copy()
        observed = g["spot_return"].where(~g["price_filled"])
        sigma_hat = observed.rolling(sigma_window, min_periods=min_obs).std().shift(1)
        r = g["spot_return"]
        r_next = r.shift(-1)
        is_hit = (r.abs() > threshold * sigma_hat) & ((r + r_next).abs() <= reversal * r.abs())
        hit_rows = np.flatnonzero(is_hit.to_numpy())
        if len(hit_rows) > 1 and (np.diff(hit_rows) == 1).any():
            raise ValueError(f"{currency}: two adjacent bad prints; the rule is not defined for this case")
        g["bad_print_neutralized"] = False
        for i in hit_rows:
            hits.append({"currency": currency, "date": g.loc[i, "date"], "next_date": g.loc[i + 1, "date"],
                         "r_d": r.iloc[i], "r_next": r_next.iloc[i], "sigma_hat": sigma_hat.iloc[i],
                         "ratio": abs(r.iloc[i]) / sigma_hat.iloc[i]})
            g.loc[i + 1, "spot_return"] = g.loc[i + 1, "spot_return"] + g.loc[i, "spot_return"]
            g.loc[i, "spot_return"] = 0.0
            g.loc[i, "price_filled"] = True
            g.loc[i, "bad_print_neutralized"] = True
        g["daily_return"] = g["spot_return"] + g["carry_accrual"]
        frames.append(g)
    corrected = pd.concat(frames, ignore_index=True)
    hits = pd.DataFrame(hits, columns=["currency", "date", "next_date", "r_d", "r_next", "sigma_hat", "ratio"])
    return corrected, hits
