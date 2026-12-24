import pandas as pd
import numpy as np

def macd_crossover(df):
    # Calculate MACD and signal line
    df['MACD'] = df['close'].ewm(span=12, adjust=False).mean() - df['close'].ewm(span=26, adjust=False).mean()
    df['signal'] = df['MACD'].ewm(span=9, adjust=False).mean()

    # Calculate buy and sell signals
    df['long_signal'] = np.where((df['MACD'] > df['signal']) & (df['MACD'].shift(1) <= df['signal'].shift(1)), 1, 0)
    df['short_signal'] = np.where((df['MACD'] < df['signal']) & (df['MACD'].shift(1) >= df['signal'].shift(1)), -1, 0)

    # Calculate positions
    df['position'] = df['long_signal'].combine_first(df['short_signal'])

    # Calculate returns
    df['return'] = df['close'].pct_change()

    # Return positions with returns
    return df[['position', 'return']].dropna()
