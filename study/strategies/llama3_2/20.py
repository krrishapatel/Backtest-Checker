import pandas as pd
import numpy as np

def strategy(df):
    # Calculate moving averages and volume changes
    df['5-day_avg'] = df['close'].rolling(5).mean()
    df['20-day_avg'] = df['close'].rolling(20).mean()
    df['volume_change'] = df['volume'].diff()

    # Generate buy and sell signals
    long_signal = (df['5-day_avg'] > df['20-day_avg']) & (df['volume_change'] >= 0)
    short_signal = (df['5-day_avg'] < df['20-day_avg']) & (df['volume_change'] <= 0)

    # Combine buy and sell signals
    signal = long_signal | short_signal

    # Initialize positions
    position = np.zeros_like(df.index, dtype=float)

    # Update positions based on signals
    for i in range(1, len(df)):
        if signal[i]:
            position[i] = 1
        elif not signal[i-1]:
            position[i] = -1
        position[i] += position[i-1]

    # Calculate returns and adjust positions
    df['return'] = (df['close'].shift(-1) - df['close']).div(df['close'])
    df.loc[signal, 'position'] = 0

    return position
