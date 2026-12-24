import pandas as pd
import numpy as np

def strategy(df):
    df['ROC'] = df.close.pct_change()
    roc_threshold = df['ROC'].mean() * 2  # calculate threshold from mean of ROCs
    
    df['Signal'] = np.where((df['ROC'] > roc_threshold) | (df['ROC'] < -roc_threshold), 
                            np.sign(df['ROC']), 0)
    
    df['Position'] = df['Signal'].shift(1).fillna(method='ffill')
    
    # calculate returns
    df['Return'] = df.close.pct_change()
    
    # backtest strategy
    df['Hold'] = (df['Position'] == 1) | (df['Position'] == 0)
    return df[['Return', 'Hold']]
