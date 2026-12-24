import numpy as np
import pandas as pd


def strategy(df, lookback=252, skip=21):
    close = df["close"]
    momentum = close.shift(skip) / close.shift(lookback) - 1
    position = np.sign(momentum)
    return position.shift(1).fillna(0)
