import numpy as np
import pandas as pd


def strategy(df, window=60, vol_window=20):
    close = df["close"]
    momentum = close.pct_change(window)
    volatility = close.pct_change().rolling(vol_window).std() * np.sqrt(window)
    normalized = momentum / volatility

    position = np.tanh(normalized)
    return position.shift(1).fillna(0)
