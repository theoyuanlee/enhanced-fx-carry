"""Signals for the FX carry project.

Every signal is dated by its formation date t: it uses only information
available at the close of t (decision D1.12).
"""

import numpy as np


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
