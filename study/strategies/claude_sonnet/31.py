import numpy as np
import pandas as pd


def strategy(df, tenkan=9, kijun=26, senkou=52):
    def midpoint(n):
        return (df["high"].rolling(n).max() + df["low"].rolling(n).min()) / 2

    conversion = midpoint(tenkan)
    base = midpoint(kijun)
    # the cloud for today was computed kijun days ago
    span_a = ((conversion + base) / 2).shift(kijun)
    span_b = midpoint(senkou).shift(kijun)
    cloud_top = np.maximum(span_a, span_b)
    cloud_bottom = np.minimum(span_a, span_b)

    close = df["close"]
    position = pd.Series(0.0, index=df.index)
    position[(close > cloud_top) & (conversion > base)] = 1.0
    position[(close < cloud_bottom) & (conversion < base)] = -1.0
    return position.shift(1).fillna(0)
