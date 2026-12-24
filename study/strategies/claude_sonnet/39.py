import numpy as np
import pandas as pd


def strategy(df, window=14, oversold=-80, overbought=-20):
    highest = df["high"].rolling(window).max()
    lowest = df["low"].rolling(window).min()
    wr = -100 * (highest - df["close"]) / (highest - lowest).replace(0, np.nan)

    signal = pd.Series(np.nan, index=df.index)
    signal[wr < oversold] = 1.0
    signal[wr > overbought] = 0.0
    return signal.ffill().shift(1).fillna(0)
