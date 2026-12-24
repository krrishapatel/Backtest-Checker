import numpy as np
import pandas as pd


def strategy(df, low_level=0.2, high_level=0.8):
    day_range = (df["high"] - df["low"]).replace(0, np.nan)
    location = (df["close"] - df["low"]) / day_range

    signal = pd.Series(0.0, index=df.index)
    signal[location < low_level] = 1.0
    signal[location > high_level] = -1.0
    # yesterday's close location sets today's position
    return signal.shift(1).fillna(0)
