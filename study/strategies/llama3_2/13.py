import pandas as pd
import numpy as np

def strategy(df):
    df['rsi'] = df['close'].ewm(span=14, adjust=False).mean()
    df['stochastic'] = 100 - (100 / (1 + df['low]/df['high']))
    
    oversold_level = 20
    overbought_level = 80
    
    df['signal'] = np.where(df['rsi'] < oversold_level, 
                            np.where(df['stochastic'] > overbought_level, -1, 0), 
                            np.where(df['stochastic'] < oversold_level, 1, 0))
    
    df['position'] = df['signal'].shift(1) + (df['close'] * df['signal'])
    df['position'] = np.where(df['position'] > 1, 1, 
                              np.where(df['position'] < -1, -1, 0))
    
    df['return'] = df['position'].diff().fillna(0) * (df['close'] / df['close'].shift(1))
    
    return pd.Series(df['return'])
