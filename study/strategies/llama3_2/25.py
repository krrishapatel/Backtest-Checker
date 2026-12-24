import pandas as pd
import numpy as np

def strategy(df):
    df['range'] = df['high'] - df['low']
    df['percent_low'] = df['low'] / df['range']
    
    # Calculate daily returns
    df['return'] = (df['close'] - df['open']) / df['open']
    
    # Buy when price is in the lowest 20%
    df['position'] = np.where(df['percent_low'] < 0.2, 1, np.where(df['return'].shift(1) < 0, -1, 0))
    
    return df['position']
