import pandas as pd
import numpy as np

def strategy(df):
    # Calculate Ichimoku cloud components
    span_A = 9
    span_B = 26
    span_C = 52
    length = 78
    
    df['span_a'] = df['high'].rolling(span_A).max()
    df['span_b'] = df['close'].rolling(span_B).max()
    df['span_c'] = df['low'].rolling(span_C).min()
    df['tenkan'] = df['close'].ewm(span=9, adjust=False).mean()
    df['kijun'] = df['close'].ewm(span=26, adjust=False).mean()
    df['senkou_span_a'] = df['span_a'] + (df['tenkan'] - df['span_a']) / 2
    df['senkou_span_b'] = df['span_b'] - (df['kijun'] - df['span_b']) / 2
    
    # Generate buy and sell signals
    df['buy_signal'] = np.where(df['close'] > df['senkou_span_a'], 
                                np.where(df['tenkan'] > df['kijun'], 1, 0),
                                0)
    
    df['sell_signal'] = np.where(df['close'] < df['senkou_span_b'], 
                                  np.where(df['tenkan'] < df['kijun'], -1, 0), 0)
    
    # Calculate position based on signals
    df['position'] = df.apply(lambda row: 
                               np.where((row['buy_signal'] == 1) & (df.loc[row.name-1, 'sell_signal'] == 0),
                                        (df.loc[row.name-1, 'close'] / df.loc[row.name-1, 'open']) - 1,
                                        np.where((row['sell_signal'] == -1) & (df.loc[row.name-1, 'buy_signal'] == 0), 
                                                 -(df.loc[row.name-1, 'close'] / df.loc[row.name-1, 'open']) + 1, 
                                                 0)), axis=1)
    
    return df['position']
