import pandas as pd
import numpy as np

def regime_filter(df):
    # Calculate daily volatility using standard deviation of returns
    df['return'] = (df['close'] - df['close'].shift(1)) / df['close'].shift(1)
    df['volatility'] = df['return'].rolling(window=20).std() * np.sqrt(252)  # Use a rolling window to calculate volatility over the last 20 days

    # Create a mask for low and high volatility
    low_vol_mask = df['volatility'] < (df['volatility'].mean() + 2 * df['volatility'].std())
    high_vol_mask = df['volatility'] > (df['volatility'].mean() - 2 * df['volatility'].std())

    # Create a position mask
    position_mask = low_vol_mask | high_vol_mask

    # Initialize the position Series with zeros
    pos = pd.Series(0, index=df.index)

    # Set positions for days in low and high volatility
    pos[position_mask] = 1
    pos[~position_mask] = -1

    return pos
