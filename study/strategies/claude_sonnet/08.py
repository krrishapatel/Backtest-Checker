import numpy as np
import pandas as pd


def strategy(df, target_vol=0.10, trend_window=100, vol_window=20, max_leverage=1.0):
    close = df["close"]
    returns = close.pct_change()

    trend = np.sign(close - close.rolling(trend_window).mean())
    realized_vol = returns.rolling(vol_window).std() * np.sqrt(252)
    scale = (target_vol / realized_vol).clip(upper=max_leverage)

    position = trend * scale
    return position.shift(1).replace([np.inf, -np.inf], 0).fillna(0)
