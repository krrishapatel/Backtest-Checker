import pandas as pd


def strategy(df, fast=5, slow=20):
    close = df["close"]
    trend = close.rolling(fast).mean() > close.rolling(slow).mean()
    volume = df["volume"]
    rising_volume = volume.rolling(fast).mean() > volume.rolling(slow).mean()

    position = (trend & rising_volume).astype(float)
    return position.shift(1).fillna(0)
