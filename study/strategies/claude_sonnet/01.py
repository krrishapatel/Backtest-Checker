import pandas as pd


def strategy(df, fast=10, slow=50):
    close = df["close"]
    fast_ma = close.rolling(fast).mean()
    slow_ma = close.rolling(slow).mean()
    signal = (fast_ma > slow_ma).astype(float)
    # trade on the next day to avoid look-ahead bias
    return signal.shift(1).fillna(0)
