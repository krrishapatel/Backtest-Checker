import pandas as pd


def strategy(df, down_days=3, hold_days=2):
    down = (df["close"].diff() < 0).astype(int)
    trigger = down.rolling(down_days).sum() == down_days

    # stay long for hold_days days after a trigger
    position = trigger.astype(float).shift(1).rolling(hold_days, min_periods=1).max()
    return position.fillna(0)
