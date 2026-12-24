import pandas as pd


def strategy(df, vol_window=20, lookback=252):
    returns = df["close"].pct_change()
    vol = returns.rolling(vol_window).std()
    # threshold uses only past volatility
    threshold = vol.rolling(lookback, min_periods=60).median()

    position = (vol < threshold).astype(float)
    return position.shift(1).fillna(0)
