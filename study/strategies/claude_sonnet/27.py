import numpy as np
import pandas as pd


def strategy(df, window=20, entry=0.02):
    typical = (df["high"] + df["low"] + df["close"]) / 3
    vwap = (typical * df["volume"]).rolling(window).sum() / df["volume"].rolling(window).sum()
    deviation = df["close"] / vwap - 1

    position = 0
    positions = []
    for dev in deviation:
        if dev < -entry:
            position = 1
        elif dev > entry:
            position = -1
        elif (position == 1 and dev >= 0) or (position == -1 and dev <= 0):
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
