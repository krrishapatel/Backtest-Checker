import numpy as np
import pandas as pd


def strategy(df, q=1e-5, r=1e-3):
    prices = np.log(df["close"].values)
    F = np.array([[1.0, 1.0], [0.0, 1.0]])  # level and slope
    H = np.array([[1.0, 0.0]])
    Q = q * np.eye(2)
    x = np.array([prices[0], 0.0])
    P = np.eye(2)
    slopes = np.zeros(len(prices))

    for t, z in enumerate(prices):
        x = F @ x
        P = F @ P @ F.T + Q
        gain = P @ H.T / (H @ P @ H.T + r)
        x = x + gain.ravel() * (z - x[0])
        P = (np.eye(2) - gain @ H) @ P
        slopes[t] = x[1]

    position = pd.Series((slopes > 0).astype(float), index=df.index)
    position.iloc[:20] = 0.0
    return position.shift(1).fillna(0)
