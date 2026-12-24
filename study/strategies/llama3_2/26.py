import pandas as pd
import numpy as np

def strategy(df):
    df['ema_50'] = df['close'].ewm(span=50, adjust=False).mean()
    df['ema_200'] = df['close'].ewm(span=200, adjust=False).mean()

    signal = np.where((df['ema_50'] > df['ema_200']) & (df['ema_50'].shift(1) < df['ema_200'].shift(1)), 1, 
                      np.where(df['ema_50'] < df['ema_200'], -1, 0))

    # Trailing stop of 5%
    trailing_stop = df['close'] * (1 - 0.05)
    signal *= np.where(signal > 0, df['close'].shift(1) >= trailing_stop.shift(1), 1)

    return signal
