import numpy as np
import pandas as pd


def strategy(df, span=10):
    # causal exponential smoothing, applied twice to reduce noise
    smooth = df["close"].ewm(span=span, adjust=False).mean().ewm(span=span, adjust=False).mean()
    slope = smooth.diff()

    position = pd.Series(np.where(slope > 0, 1.0, -1.0), index=df.index)
    position.iloc[:span] = 0.0
    return position.shift(1).fillna(0)
