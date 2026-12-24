import numpy as np
import pandas as pd


def strategy(df, window=20, entry=2.0, exit=0.5):
    close = df["close"]
    z = (close - close.rolling(window).mean()) / close.rolling(window).std()

    position = 0
    positions = []
    for value in z:
        if np.isnan(value):
            position = 0
        elif value < -entry:
            position = 1
        elif value > entry:
            position = -1
        elif abs(value) < exit:
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
