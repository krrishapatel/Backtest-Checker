import numpy as np
import pandas as pd


def strategy(df, order=5, tolerance=0.03, max_gap=60, hold_days=20):
    close = df["close"].values
    troughs = []
    neckline = None
    days_left = 0
    positions = np.zeros(len(close))

    for t in range(len(close)):
        i = t - order  # trough is confirmed order days later
        if i >= order and close[i] == close[i - order:t + 1].min():
            if troughs:
                j = troughs[-1]
                similar = abs(close[i] / close[j] - 1) <= tolerance
                if similar and order < i - j <= max_gap:
                    neckline = close[j:i + 1].max()
            troughs.append(i)

        # enter on a break above the neckline
        if neckline is not None and close[t] > neckline:
            days_left = hold_days
            neckline = None

        if days_left > 0:
            positions[t] = 1
            days_left -= 1

    return pd.Series(positions, index=df.index).shift(1).fillna(0)
