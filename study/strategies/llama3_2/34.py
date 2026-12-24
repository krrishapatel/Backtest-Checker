import pandas as pd
import numpy as np

def strategy(df):
    # Calculate daily returns
    df['return'] = (df['close'].pct_change() * 252).round(8)

    # Calculate upper and lower Donchian lines
    df['upper_high'] = df[['high', 'low']].max(axis=1)
    df['lower_low'] = df[['low', 'high']].min(axis=1)

    # Calculate the center of the channel
    df['center_line'] = (df['upper_high'] + df['lower_low']) / 2

    # Calculate volatility
    df['volatility'] = np.abs(df['close'].pct_change())

    # Create a mask for long positions
    long_mask = df['return'] > 0
    short_mask = df['return'] < 0

    # Create a mask to consider the volatility filter
    low_volatility_mask = df['volatility'] < 1.2 * df['center_line'].abs()

    # Create a mask for short positions with low volatility
    short_low_volatility_mask = (df['return'] < 0) & low_volatility_mask

    # Calculate the final position
    df['position'] = np.where(long_mask & low_volatility_mask, 1, np.where(short_low_volatility_mask, -1, 0))

    return df['position']
