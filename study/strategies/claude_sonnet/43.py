import pandas as pd


def strategy(df, spans=(8, 13, 21, 55)):
    close = df["close"]
    emas = [close.ewm(span=s, adjust=False).mean() for s in spans]

    bullish = (emas[0] > emas[1]) & (emas[1] > emas[2]) & (emas[2] > emas[3])
    bearish = (emas[0] < emas[1]) & (emas[1] < emas[2]) & (emas[2] < emas[3])

    position = bullish.astype(float) - bearish.astype(float)
    position.iloc[:max(spans)] = 0.0
    return position.shift(1).fillna(0)
