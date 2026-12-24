import numpy as np
import pandas as pd


def strategy(df):
    close = df["close"]

    momentum = np.sign(close.pct_change(60))

    z = (close - close.rolling(20).mean()) / close.rolling(20).std()
    reversion = pd.Series(0.0, index=df.index)
    reversion[z < -1] = 1.0
    reversion[z > 1] = -1.0

    breakout = pd.Series(np.nan, index=df.index)
    breakout[close > close.rolling(20).max().shift(1)] = 1.0
    breakout[close < close.rolling(20).min().shift(1)] = -1.0
    breakout = breakout.ffill()

    votes = momentum.fillna(0) + reversion + breakout.fillna(0)
    position = np.sign(votes)
    return position.shift(1).fillna(0)
