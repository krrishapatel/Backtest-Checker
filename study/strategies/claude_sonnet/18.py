import numpy as np
import pandas as pd


def strategy(df, order=5, tolerance=0.02):
    close = df["close"].values
    support = resistance = None
    position = 0
    positions = np.zeros(len(close))

    for t in range(len(close)):
        # an extremum at t - order is only confirmed once order more days pass
        i = t - order
        if i >= order:
            window = close[i - order:t + 1]
            if close[i] == window.min():
                support = close[i]
            if close[i] == window.max():
                resistance = close[i]

        price = close[t]
        if support is not None and price < support * (1 - tolerance):
            position = 0
        elif resistance is not None and price > resistance:
            position = 1
        elif support is not None and price <= support * (1 + tolerance):
            position = 1
        elif resistance is not None and price >= resistance * (1 - tolerance):
            position = 0
        positions[t] = position

    return pd.Series(positions, index=df.index).shift(1).fillna(0)
