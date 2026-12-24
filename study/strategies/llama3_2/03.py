import pandas as pd
import numpy as np

def strategy(df):
    # Calculate Bollinger Bands
    df['bb_lower'] = df['close'].rolling(window=20).mean() - 2 * df['close'].rolling(window=20).std()
    df['bb_upper'] = df['close'].rolling(window=20).mean() + 2 * df['close'].rolling(window=20).std()

    # Initialize positions
    positions = np.zeros(len(df))

    # Iterate over days
    for i in range(1, len(df)):
        if (df['low'][i] < df['bb_lower'][i]) or (df['high'][i] > df['bb_upper'][i]):
            # Long position if price is below lower band and above upper band
            positions[i] = 1
        elif (df['close'][i] - df['close'][i-1]) * positions[i-1] < 0:
            # Revert to flat if close price is not within bands
            positions[i] = 0
        else:
            # Short position if price is above upper band and below lower band
            positions[i] = -1

    # Calculate daily returns
    df['positions'] = positions
    df['returns'] = (df['close'].pct_change() * df['positions'])

    return df['positions']
