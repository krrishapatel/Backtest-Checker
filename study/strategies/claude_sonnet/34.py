import numpy as np
import pandas as pd


def strategy(df, window=20, vol_window=20, lookback=252):
    close = df["close"]
    upper = df["high"].rolling(window).max().shift(1)
    lower = df["low"].rolling(window).min().shift(1)
    vol = close.pct_change().rolling(vol_window).std()
    calm = vol < vol.rolling(lookback, min_periods=60).quantile(0.7)

    position = 0
    positions = []
    for c, u, l, ok in zip(close, upper, lower, calm):
        if position == 0 and c > u and ok:
            position = 1
        elif position == 1 and c < l:
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
