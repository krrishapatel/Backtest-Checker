import pandas as pd
import numpy as np

def strategy(df):
    # Calculate RSI(14)
    df['rsi'] = df['close'].ewm(span=14, adjust=False).mean() * 100 / (df['close'].ewm(span=13, adjust=False).mean() - df['close'].ewm(span=14, adjust=False).mean()) + 30
    
    # Initialize position
    df['position'] = 0.0
    
    # Buy when RSI(14) is below 30
    mask = (df['rsi'] < 30)
    df.loc[mask, 'position'] = np.where(df['close'].shift(-1) > df['close'], 1, -1)
    
    # Exit when RSI(14) is above 70
    mask = (df['rsi'] > 70)
    df.loc[mask, 'position'] = 0.0
    
    # Calculate returns
    df['returns'] = np.where(df['position'].shift(-1) != df['position'], (df['close'] - df['close'].shift(-1)) / df['close'].shift(-1), 1)
    
    return df['position']
