import pandas as pd
import numpy as np

def strategy(df):
    df['high_low'] = df['high'] - df['low']
    df['open_close'] = df['open'] - df['close']
    
    # Bullish Engulfing Pattern
    df['engulfing_pattern'] = (df['close'].shift(1) < df['low']) & (df['close'] > df['high'].shift(1))
    df['bullish_engulfing'] = df['engulfing_pattern'] & (df['open_close'] < 0)
    
    # Set position based on bullish engulfing pattern
    df['position'] = np.where(df['bullish_engulfing'], 1, np.where((df['high_low'] > 0) | ((df['close'].shift(1) - df['close']) * (df['open_close'] < 0)), -1, 0))
    
    # Calculate returns and position
    df['returns'] = (df['close'] / df['close'].shift(1)) * df['position']
    df['position'] = df['returns'].cumsum()
    
    return df['position']
