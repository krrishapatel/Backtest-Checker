import numpy as np
import pandas as pd


def strategy(df, period=14, lower=30, upper=70):
    delta = df["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rsi = 100 - 100 / (1 + gain / loss)

    signal = pd.Series(np.nan, index=df.index)
    signal[rsi < lower] = 1.0
    signal[rsi > upper] = 0.0
    return signal.ffill().shift(1).fillna(0)
