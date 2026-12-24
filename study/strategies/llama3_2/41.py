import pandas as pd
import numpy as np

def strategy(df):
    df['momentum'] = df['high'].rolling(window=20).max() - df['low'].shift(1)
    df['momentum_normalized'] = (df['momentum'] / df['momentum'].max()) * 2 - 1
    df['position'] = np.where(df['momentum_normalized'] > 0, 1, 
                             np.where((df['momentum_normalized'] < 0) & (df['momentum_normalized'].shift(1) > 0), -1, 0))
    df['return'] = df['close'].pct_change() * df['position']
    return df['position'].cumsum()
