import numpy as np
import pandas as pd


def strategy(df, ema_span=20, atr_window=10, mult=2.0):
    close = df["close"]
    prev_close = close.shift(1)
    true_range = pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev_close).abs(),
        (df["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    atr = true_range.rolling(atr_window).mean()
    mid = close.ewm(span=ema_span, adjust=False).mean()

    position = 0
    positions = []
    for c, m, a in zip(close, mid, atr):
        if c > m + mult * a:
            position = 1
        elif c < m - mult * a:
            position = -1
        elif (position == 1 and c < m) or (position == -1 and c > m):
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
