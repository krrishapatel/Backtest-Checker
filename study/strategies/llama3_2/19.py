import pandas as pd
import numpy as np

def strategy(df):
    df['ema_50'] = df['close'].ewm(span=50, adjust=False).mean()
    df['ema_200'] = df['close'].ewm(span=200, adjust=False).mean()

    df['candlestick_body'] = np.where((df['high'] - df['low']) > 0, 
                                      (df['high'] + df['low']) / 2 - df['close'], 
                                      df['close'] - ((df['low'] + df['high']) / 2))

    df['double_bottom'] = np.where(df['candlestick_body'].shift(1) < df['candlestick_body'] & 
                                   df['candlestick_body'].shift(-2) > df['candlestick_body'], 
                                   True, False)

    # Calculate the position based on the 'double_bottom' indicator
    df['position'] = np.where(df['double_bottom'], 1, -np.where(df['ema_50'] < df['close'], 1, 0))
    df['return'] = (df['close'].shift(-1) - df['close']) / df['close']

    # Calculate the trading returns
    df['trading_return'] = df['position'] * df['return']

    return df[['position', 'trading_return']]
