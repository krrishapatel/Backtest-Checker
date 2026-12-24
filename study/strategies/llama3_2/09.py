import pandas as pd
import numpy as np

def strategy(df):
    df['diff'] = df['close'].diff()
    df['down'] = (df['low'] - df['close']) / abs(df['close'])
    df['three_down'] = (df['down'] == 1).cumsum()

    positions = pd.Series(np.nan, index=df.index)
    positions[df['three_down'] == 3] = 1
    positions[df['diff'] < 0] = 1

    return positions
