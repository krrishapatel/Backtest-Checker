import numpy as np
import pandas as pd


def strategy(df, window=60):
    high = df["high"].rolling(window).max()
    low = df["low"].rolling(window).min()
    # days since each extreme, to know which direction the swing went
    since_high = df["high"].rolling(window).apply(lambda x: window - 1 - np.argmax(x), raw=True)
    since_low = df["low"].rolling(window).apply(lambda x: window - 1 - np.argmin(x), raw=True)
    uptrend = since_high < since_low

    swing = high - low
    level_382 = high - 0.382 * swing
    level_618 = high - 0.618 * swing
    close = df["close"]

    position = 0
    positions = []
    for c, up, hi, l382, l618 in zip(close, uptrend, high, level_382, level_618):
        if position == 0 and up and l618 <= c <= l382:
            position = 1
        elif position == 1 and (c < l618 or c >= hi * 0.99):
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
