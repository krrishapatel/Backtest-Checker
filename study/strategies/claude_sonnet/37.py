import pandas as pd


def strategy(df, weeks=20, daily_window=10):
    close = df["close"]
    weekly = close.resample("W-FRI").last()
    weekly_up = (weekly > weekly.rolling(weeks).mean()).astype(float)
    # use only completed weeks: the Friday label is reached before it applies
    weekly_up = weekly_up.reindex(close.index, method="ffill").fillna(0)

    daily_entry = close > close.rolling(daily_window).mean()
    position = ((weekly_up == 1) & daily_entry).astype(float)
    return position.shift(1).fillna(0)
