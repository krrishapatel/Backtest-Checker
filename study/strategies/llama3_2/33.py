import pandas as pd
import numpy as np

def strategy(df):
    # Calculate daily returns
    df['returns'] = df['close'].pct_change()

    # Calculate volume trend (on-balance volume)
    df['tbv'] = df['volume']
    df['cumulative_tbv'] = df['tbv'].cumsum()
    
    # Normalize the volume to have a mean of 0 and standard deviation of 1
    mean, std = df['tbv'].mean(), df['tbv'].std()
    normalized_tbv = (df['tbv'] - mean) / std
    
    # Calculate the trend direction using simple moving average
    df['long_ma'] = normalized_tbv.rolling(window=5).mean()
    df['short_ma'] = normalized_tbv.rolling(window=20).mean()
    
    # Create a mask to identify days when the long and short moving averages are on opposite sides of the zero line
    mask = (df['long_ma'] > 0) & (df['short_ma'] < 0)
    
    # Create another mask for days when the long and short moving averages are both positive or both negative
    mask_long_positive = df['long_ma'] > 0
    mask_short_negative = df['short_ma'] < 0
    
    # Apply these masks to get positions
    df['position'] = np.where(mask, -1, np.where(mask_long_positive & mask_short_negative, 1, 0))
    
    return df['position']
