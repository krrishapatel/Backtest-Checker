import numpy as np
import pandas as pd


def strategy(df, window=100, entry=1.5, exit=0.25):
    close = df["close"]
    spread = close - close.rolling(window).mean()
    z = spread / spread.rolling(window).std()

    position = 0
    positions = []
    for value in z:
        if value < -entry:
            position = 1
        elif value > entry:
            position = -1
        elif abs(value) < exit:
            position = 0
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
