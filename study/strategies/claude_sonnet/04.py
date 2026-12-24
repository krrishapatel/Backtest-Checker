import numpy as np
import pandas as pd


def strategy(df, fast=12, slow=26, signal_span=9):
    close = df["close"]
    macd = close.ewm(span=fast, adjust=False).mean() - close.ewm(span=slow, adjust=False).mean()
    signal_line = macd.ewm(span=signal_span, adjust=False).mean()

    position = pd.Series(np.where(macd > signal_line, 1.0, -1.0), index=df.index)
    position.iloc[:slow] = 0.0
    return position.shift(1).fillna(0)
