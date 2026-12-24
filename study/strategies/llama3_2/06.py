import numpy as np
import pandas as pd

def strategy(df):
    z_score = (df['close'].diff(1) - df['close'].mean()) / df['close'].std()
    positions = np.where(z_score < -2 | z_score > 2, 
                        np.sign(z_score), 
                        np.where(z_score.diff(1).cumsum() > 0, 1, np.nan))
    return positions
