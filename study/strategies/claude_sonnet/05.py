import numpy as np
import pandas as pd


def strategy(df, window=20):
    # compare today's close with the prior window, excluding today
    prior_high = df["high"].rolling(window).max().shift(1)
    prior_low = df["low"].rolling(window).min().shift(1)

    signal = pd.Series(np.nan, index=df.index)
    signal[df["close"] > prior_high] = 1.0
    signal[df["close"] < prior_low] = -1.0
    return signal.ffill().shift(1).fillna(0)
