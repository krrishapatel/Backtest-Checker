import pandas as pd
import numpy as np

def strategy(df):
    df['high_low_diff'] = df['high'] - df['low']
    df['high_high_diff'] = df['high'] - df['high'].shift(1)
    df['close_low_diff'] = df['close'] - df['low']
    
    df['ATR'] = df['high_low_diff'].rolling(window=14, min_periods=1).mean()
    df['upper_band'] = df['close'] + 2 * df['ATR']
    df['lower_band'] = df['close'] - 2 * df['ATR']
    
    # Keltner Channel Breakout
    df['long_signal'] = np.where((df['close'] > df['upper_band']) & (df['close'].shift(1) <= df['upper_band'].shift(1)), 
                                 1, np.where(df['close'] < df['lower_band'], -1, 0))
    
    # Short signal
    df['short_signal'] = np.where((df['close'] < df['lower_band']) & (df['close'].shift(1) >= df['lower_band'].shift(1)), 
                                 -1, np.where(df['close'] > df['upper_band'], 1, 0))
    
    # Combine signals
    df['position'] = df['long_signal'].combine_first(df['short_signal'])
    return df['position']
