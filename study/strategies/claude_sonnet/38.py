import pandas as pd


def strategy(df, hold_days=5):
    o, c = df["open"], df["close"]
    prev_o, prev_c = o.shift(1), c.shift(1)
    engulfing = (prev_c < prev_o) & (c > o) & (o <= prev_c) & (c >= prev_o)

    position = engulfing.astype(float).shift(1).rolling(hold_days, min_periods=1).max()
    return position.fillna(0)
