import pandas as pd
import numpy as np

def strategy(df):
    # Calculate exponential moving averages
    df['ema8'] = df['close'].ewm(span=8, adjust=False).mean()
    df['ema13'] = df['close'].ewm(span=13, adjust=False).mean()
    df['ema21'] = df['close'].ewm(span=21, adjust=False).mean()
    df['ema55'] = df['close'].ewm(span=55, adjust=False).mean()

    # Calculate the ribbon
    df['ribbon'] = np.where(df['ema8'] > df['ema13'], 1,
                            np.where(df['ema13'] < df['ema21'], -1,
                                     np.where(df['ema21'] > df['ema55'], 1, 0)))

    # Calculate positions and returns
    df['pos'] = df['ribbon'].shift(1) * (df['close'] / df['close'].iloc[0] - 1)
    df['return'] = df['pos'] * df['ribbon']

    return df['return']
