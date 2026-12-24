import pandas as pd
import numpy as np

def strategy(df):
    df['MA_50'] = df['close'].rolling(window=50).mean()
    df['MACD'] = df['close'].ewm(span=12, adjust=False).mean() - df['close'].ewm(span=26, adjust=False).mean()

    df.loc[df['high'] >= df['MA_50'], 'Signal'] = np.where(df['macd'] > 0, 1, -1)
    df.loc[df['low'] <= df['MA_50'], 'Signal'] = np.where(df['macd'] < 0, 1, -1)

    df['Position'] = df['close'].diff()
    df['Long'] = np.where((df['high'] >= df['MA_50']) & (df['low'] <= df['MA_50']), 1, 0)
    df['Short'] = np.where((df['high'] <= df['MA_50']) & (df['low'] >= df['MA_50']), -1, 0)

    df['Position'] = df.apply(lambda row: (row['Long'] + row['Short']) / 2 if pd.notna(row['Position']) else np.nan, axis=1)
    
    return df[['Position']]
