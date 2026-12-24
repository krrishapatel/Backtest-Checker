import numpy as np
import pandas as pd


def strategy(df, step=0.02, max_step=0.2):
    high, low = df["high"].values, df["low"].values
    n = len(df)
    trend = np.zeros(n)
    if n < 2:
        return pd.Series(trend, index=df.index)

    direction, sar, extreme, af = 1, low[0], high[0], step
    for t in range(1, n):
        sar += af * (extreme - sar)
        if direction == 1:
            sar = min(sar, low[t - 1], low[max(t - 2, 0)])
            if low[t] < sar:
                direction, sar, extreme, af = -1, extreme, low[t], step
            elif high[t] > extreme:
                extreme, af = high[t], min(af + step, max_step)
        else:
            sar = max(sar, high[t - 1], high[max(t - 2, 0)])
            if high[t] > sar:
                direction, sar, extreme, af = 1, extreme, high[t], step
            elif low[t] < extreme:
                extreme, af = low[t], min(af + step, max_step)
        trend[t] = direction

    return pd.Series(trend, index=df.index).shift(1).fillna(0)
