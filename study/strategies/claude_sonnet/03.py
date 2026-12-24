import numpy as np
import pandas as pd


def strategy(df, window=20, num_std=2.0):
    close = df["close"]
    mid = close.rolling(window).mean()
    std = close.rolling(window).std()
    upper = mid + num_std * std
    lower = mid - num_std * std

    position = 0
    positions = []
    for price, m, u, l in zip(close, mid, upper, lower):
        if position == 0:
            if price < l:
                position = 1
            elif price > u:
                position = -1
        elif position == 1 and price >= m:
            position = 0
        elif position == -1 and price <= m:
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
