import pandas as pd
import numpy as np

def strategy(df):
    # Calculate daily range
    df['range'] = df['high'] - df['low']
    
    # Calculate yesterday's close price
    df['yesterday_close'] = df['close'].shift(1)
    
    # Create mask for long positions (above 20-day moving average and above yesterday's close)
    long_mask = (df['range'] > df['range'].rolling(window=20).mean()) & (df['close'] > df['yesterday_close'])
    
    # Create mask for short positions (below 20-day moving average and below yesterday's close)
    short_mask = (df['range'] < df['range'].rolling(window=20).mean()) & (df['close'] < df['yesterday_close'])
    
    # Calculate position
    df['position'] = np.where(long_mask | ((~long_mask) & (df['close'] > df['yesterday_close'])) | short_mask, 1, 
                               np.where((~long_mask) & (~short_mask) & (df['close'] < df['yesterday_close']), -1, 0))
    
    # Calculate return
    df['return'] = df['position'].shift(1) * ((df['close'] - df['yesterday_close']) / df['yesterday_close'])
    
    # Return position series
    return df['position']
