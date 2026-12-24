import numpy as np
import pandas as pd

def strategy(df):
    # Calculate daily returns
    df['ret'] = (df['close'].pct_change() + 1) * 100
    
    # Define weekday columns
    weekdays = ['Monday', 'Tuesday', 'Wednesday']
    
    # Map weekdays to their corresponding indices
    mapping = {day: i for i, day in enumerate(weekdays)}
    
    # Calculate average return by week
    df['avg_ret'] = df.groupby(pd.Grouper(freq='W')).mean().sort_values(by='ret')
    
    # Get the best weekday
    best_weekday = df.groupby('ret').size().idxmax()
    best_weekday = [key for key, value in mapping.items() if value == best_weekday][0]
    
    # Create a mask to identify weekdays with the best average return
    mask = (df.index.weekday == mapping[best_weekday])
    
    # Calculate positions based on the mask
    pos = np.where(mask, 1, 0)
    pos[mask] = np.where(df['ret'] > df.groupby('W')['ret'].transform('min'), 1, -1)
    
    return pd.Series(pos, index=df.index)
