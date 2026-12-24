import pandas as pd
import numpy as np

def strategy(df):
    df['high_low_diff'] = df['high'] - df['low']
    df['smooth'] = df['close'].ewm(span=10, adjust=False).mean()
    
    df['long_signal'] = (df['smooth'] > df['close']) & (df['high_low_diff'] < np.median(df['high_low_diff']))
    df['short_signal'] = (df['smooth'] < df['close']) & (df['high_low_diff'] > np.median(df['high_low_diff']))
    
    df['long_position'] = np.where(df['long_signal'], 1, -np.where(df['short_signal'], -1, 0))
    df['short_position'] = np.where(~df['long_signal'] & ~df['short_signal'], -1, 0)
    
    df['position'] = df.apply(lambda row: row['long_position'] + row['short_position'], axis=1)
    df['return'] = (df['close'] - df['close'].shift(1)) / df['close'].shift(1) * df['position']
    
    return df[['position', 'return']].dropna()
