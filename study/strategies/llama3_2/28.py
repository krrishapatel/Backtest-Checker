import pandas as pd
import numpy as np

def strategy(df):
    # Calculate ADX
    df['DX'] = np.abs((df['High'] - df['Low']) / (df['High'] + df['Low']) * 100)
    
    # Apply trend filter
    df['Trend'] = df.groupby('Date')['Close'].transform(lambda x: np.sign(np.diff(x)))
    
    # Calculate ADX above 25
    df['Above_25'] = df['DX'] > 25
    
    # Create position series
    df['Position'] = np.where(df['Trend'] != 0 & df['Above_25'], 
                             np.where(df['Trend'].shift(1) == -df['Trend'].shift(-1), -1, 1),
                             np.where(df['Trend'].shift(1) != df['Trend'].shift(-1), 1, 0))
    
    # Calculate daily returns
    df['Returns'] = df['Close'].pct_change()
    
    # Create position series based on returns
    df['Position_Returns'] = np.where(df['Position'] == -1, df['Returns'], 
                                     np.where(df['Position'] == 1, (1 + df['Returns']), 
                                              0))
    
    return df[['Date', 'Position', 'Position_Returns']]
