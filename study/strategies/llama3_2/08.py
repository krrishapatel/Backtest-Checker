import pandas as pd
import numpy as np

def strategy(df):
    # Calculate daily returns
    df['returns'] = df['close'].pct_change()
    
    # Calculate Bollinger Bands parameters (20-day moving average and 2 standard deviations)
    window = 20
    std_dev = 2
    df['moving_avg'] = df['close'].rolling(window).mean()
    df['std_dev'] = df['close'].rolling(window).std() * std_dev
    
    # Calculate upper and lower Bollinger Bands
    df['upper_bb'] = df['moving_avg'] + df['std_dev']
    df['lower_bb'] = df['moving_avg'] - df['std_dev']
    
    # Identify trend direction (positive or negative)
    df['trend'] = np.where(df['returns'].rolling(window).mean() > 0, 1, -1)
    
    # Calculate daily volatility
    df['volatility'] = df['returns'].rolling(window).std()
    
    # Target 10% yearly volatility (standard deviation over time period of 252 trading days)
    target_vol = np.sqrt(252) * 0.1
    
    # Create signal for long and short positions based on trend direction and volatility
    df['signal'] = np.where((df['returns'].rolling(window).mean() > 0 & df['volatility'] < target_vol) | (df['returns'].rolling(window).mean() < 0), 1, -1)
    
    # Create position signal based on trend direction and volatility
    df['position'] = np.where((df['trend'] == df['signal']) & (df['volatility'] > target_vol), 1, np.where(df['returns'].rolling(window).mean() > 0, 1, -1))
    
    # Return position signal as a pandas Series
    return pd.Series(df['position'])
