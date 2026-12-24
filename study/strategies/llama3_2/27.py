import pandas as pd
import numpy as np

def strategy(df):
    # Calculate VWAP
    df['VWAP'] = df['close'].rolling(window=20).mean()

    # Calculate mean reversion bands
    upper_band = df['VWAP'] + 2 * df['VWAP'].std()
    lower_band = df['VWAP'] - 2 * df['VWAP'].std()

    # Initialize position
    position = np.zeros_like(df.index)

    # Iterate over each day
    for i in range(1, len(df)):
        if df['close'][i] < lower_band[i-1]:
            position[i] = -1
        elif df['close'][i] > upper_band[i-1]:
            position[i] = 1
        else:
            position[i] = np.where(position[i-1] == 0, 0, position[i-1])

    # Calculate daily returns and update position
    df['return'] = (df['close'].shift(-1) - df['close']) / df['close'].shift(-1)
    df['position'] = position * df['return']

    return df['position']
