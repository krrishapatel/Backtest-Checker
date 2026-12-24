import pandas as pd
import numpy as np

def strategy(df):
    df['peak'] = df.high.max()
    mask = (df.close / df['peak']) < 0.9
    position = np.where(mask, 1, -np.where(~mask & df.close.shift(1) > df.close, 1, 0))
    return pd.Series(position, index=df.index)
