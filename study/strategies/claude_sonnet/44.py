import pandas as pd


def strategy(df, dip=0.10):
    position = 0
    peak = None
    positions = []
    for price in df["close"]:
        if peak is None:
            peak = price
        if price > peak:
            # new peak: take profit
            peak = price
            position = 0
        elif price <= peak * (1 - dip):
            position = 1
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
