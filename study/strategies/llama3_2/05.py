import pandas as pd
import numpy as np

def strategy(df):
    df['high_diff'] = df.high - df.close
    df['low_diff'] = df.close - df.low
    
    # Moving averages for high and low differences
    df['ma_high_diff'] = df['high_diff'].rolling(window=20).mean()
    df['ma_low_diff'] = df['low_diff'].rolling(window=20).mean()

    df['buy_signal'] = (df.high_diff > df['ma_high_diff']) & (df.high_diff.shift(1) <= df['ma_high_diff'].shift(1))
    df['sell_signal'] = (df.low_diff < df['ma_low_diff']) & (df.low_diff.shift(1) >= df['ma_low_diff'].shift(1))

    df['position'] = np.where((df.buy_signal | df.sell_signal) & ~df.position.mask, 
                             np.where(df.buy_signal, 1, -1), 
                             df.position.shift(1))
    
    # Calculate position value
    df['position_value'] = df.position * ((df.close - df.close.shift(1)) / df.close.shift(1))

    return df[['position', 'position_value']]
