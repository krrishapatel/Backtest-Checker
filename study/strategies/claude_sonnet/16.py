import pandas as pd


def strategy(df, window=20, volume_mult=2.0, hold_days=5):
    average_volume = df["volume"].rolling(window).mean().shift(1)
    spike = df["volume"] > volume_mult * average_volume
    up = df["close"] > df["close"].shift(1)
    trigger = (spike & up).astype(float)

    position = trigger.shift(1).rolling(hold_days, min_periods=1).max()
    return position.fillna(0)
