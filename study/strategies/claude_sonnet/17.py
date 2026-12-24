import numpy as np
import pandas as pd


def strategy(df, threshold=0.02):
    # Fade large gaps. The day's return includes the gap itself, so the
    # signal from today's gap is applied from the next day.
    gap = df["open"] / df["close"].shift(1) - 1
    signal = pd.Series(0.0, index=df.index)
    signal[gap < -threshold] = 1.0
    signal[gap > threshold] = -1.0
    return signal.shift(1).fillna(0)
