import numpy as np
import pandas as pd


def strategy(df, window=50, buy_level=0.2, sell_level=0.8):
    lowest = df["low"].rolling(window).min()
    highest = df["high"].rolling(window).max()
    location = (df["close"] - lowest) / (highest - lowest).replace(0, np.nan)

    signal = pd.Series(np.nan, index=df.index)
    signal[location <= buy_level] = 1.0
    signal[location >= sell_level] = 0.0
    return signal.ffill().shift(1).fillna(0)
