import pandas as pd
import numpy as np

def strategy(df):
    df['high_low'] = df['high'] - df['low']
    df['return'] = (df['close'] / df['open']) * 0.01 - 1
    
    # Calculate 55-day and 20-day moving averages
    df['ma_55_day'] = df['close'].ewm(span=55, adjust=False).mean()
    df['ma_20_day'] = df['close'].ewm(span=20, adjust=False).mean()
    
    # Generate buy and sell signals based on moving average crossover strategy
    df.loc[(df['ma_55_day'] > df['ma_20_day']) & (df['ma_55_day'].shift(1) <= df['ma_20_day'].shift(1)), 'position'] = 1
    df.loc[(df['ma_55_day'] < df['ma_20_day']) & (df['ma_55_day'].shift(1) >= df['ma_20_day'].shift(1)), 'position'] = -1
    
    # Calculate position value and return
    df['pos_value'] = df['position'].apply(lambda x: 100 if x == 1 else -100 if x == -1 else 0)
    df['daily_return'] = df['close'] / df['open']
    
    # Update position based on daily returns
    df.loc[df['position'] != 0, 'pos_value'] *= df['daily_return']
    df.loc[df['position'] == 0, 'pos_value'] = 0
    
    return df[['position', 'pos_value']]
