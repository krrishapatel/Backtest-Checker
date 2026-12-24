import numpy as np
import pandas as pd


def strategy(df, window=100, momentum_window=20, band=0.05):
    log_price = np.log(df["close"])
    lags = np.arange(2, 20)

    def hurst(series):
        spread = [np.std(series[lag:] - series[:-lag]) for lag in lags]
        if min(spread) <= 0:
            return np.nan
        return np.polyfit(np.log(lags), np.log(spread), 1)[0]

    h = log_price.rolling(window).apply(hurst, raw=True)
    direction = np.sign(log_price.diff(momentum_window))

    position = pd.Series(0.0, index=df.index)
    trending = h > 0.5 + band
    reverting = h < 0.5 - band
    position[trending] = direction[trending]
    position[reverting] = -direction[reverting]
    return position.shift(1).fillna(0)
