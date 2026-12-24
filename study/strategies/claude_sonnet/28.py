import numpy as np
import pandas as pd


def strategy(df, period=14, threshold=25):
    high, low, close = df["high"], df["low"], df["close"]
    up = high.diff()
    down = -low.diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0)
    minus_dm = down.where((down > up) & (down > 0), 0.0)
    true_range = pd.concat(
        [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1
    ).max(axis=1)

    def wilder(series):
        return series.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()

    atr = wilder(true_range)
    plus_di = 100 * wilder(plus_dm) / atr
    minus_di = 100 * wilder(minus_dm) / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = wilder(dx)

    position = np.sign(plus_di - minus_di).where(adx > threshold, 0.0)
    return position.shift(1).fillna(0)
