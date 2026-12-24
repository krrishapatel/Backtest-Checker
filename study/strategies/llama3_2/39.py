import pandas as pd
import numpy as np

def strategy(df):
    df['high_low'] = df['high'] - df['low']
    df['wr_mom'] = df['high_low'].diff().ewm(span=14, adjust=False).mean()
    df['wr'] = 100.0 - (df['wr_mom'] / df['high_low']).abs()
    
    df['signal'] = np.where(df['wr'] > 70, 1, 
                            np.where((df['wr'] < -30) & (df['wr'].shift(1) > -30), -1,
                                    0))
    
    position = df['signal'].diff().fillna(0)
    return position
