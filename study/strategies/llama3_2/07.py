import pandas as pd
import numpy as np

def strategy(df):
    df['Return'] = df['close'].pct_change()
    df['Momentum'] = df['Return'].rolling(window=12).mean().shift(1)
    df['Position'] = np.where((df['Return'] > 0) & (df['Momentum'] < 0), 1, 
                             np.where((df['Return'] == 0) | (df['Momentum'] >= 0), 0, -1))
    return df['Position']
