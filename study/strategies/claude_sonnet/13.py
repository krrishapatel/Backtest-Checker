import numpy as np
import pandas as pd


def strategy(df, k_window=14, d_window=3, oversold=20, overbought=80):
    lowest = df["low"].rolling(k_window).min()
    highest = df["high"].rolling(k_window).max()
    k = 100 * (df["close"] - lowest) / (highest - lowest).replace(0, np.nan)
    d = k.rolling(d_window).mean()

    signal = pd.Series(np.nan, index=df.index)
    signal[(k < oversold) & (k > d)] = 1.0
    signal[(k > overbought) & (k < d)] = 0.0
    return signal.ffill().shift(1).fillna(0)
