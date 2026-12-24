import numpy as np
import pandas as pd


def strategy(df, price_window=50, obv_window=20):
    close = df["close"]
    obv = (np.sign(close.diff()).fillna(0) * df["volume"]).cumsum()

    price_up = close > close.rolling(price_window).mean()
    volume_up = obv > obv.rolling(obv_window).mean()

    position = (price_up & volume_up).astype(float)
    return position.shift(1).fillna(0)
