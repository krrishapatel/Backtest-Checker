import pandas as pd


def strategy(df, stop=0.05, window=20):
    close = df["close"]
    breakout = close > close.rolling(window).max().shift(1)

    position = 0
    peak = 0.0
    positions = []
    for price, is_breakout in zip(close, breakout):
        if position == 1:
            peak = max(peak, price)
            if price < peak * (1 - stop):
                position = 0
        elif is_breakout:
            position = 1
            peak = price
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
