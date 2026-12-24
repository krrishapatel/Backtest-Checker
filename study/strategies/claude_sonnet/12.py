import numpy as np
import pandas as pd


def strategy(df, window=20):
    x = np.arange(window)
    x_centered = x - x.mean()

    def slope(prices):
        return np.dot(x_centered, prices) / np.dot(x_centered, x_centered)

    slopes = df["close"].rolling(window).apply(slope, raw=True)
    return np.sign(slopes).shift(1).fillna(0)
