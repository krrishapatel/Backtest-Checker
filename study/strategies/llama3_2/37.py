import pandas as pd
import numpy as np

def strategy(df):
    # Calculate weekly trend filter
    df['trend'] = df['close'].ewm(span=13, adjust=False).mean()
    
    # Calculate daily returns
    df['return'] = df['close'].pct_change()
    
    # Initialize position and portfolio value
    positions = np.zeros(len(df))
    portfolio_value = 0
    
    # Iterate through each day
    for i in range(1, len(df)):
        # Get the current and previous trend values
        current_trend = df['trend'].iloc[i]
        prev_trend = df['trend'].iloc[i-1]
        
        # Check if current trend is different from previous trend
        if current_trend != prev_trend:
            # Calculate the position based on which trend is higher
            positions[i] = np.sign(current_trend - prev_trend)
            
            # Update portfolio value
            portfolio_value += positions[i] * df['close'].iloc[i]
        
        # Add daily return to portfolio value
        portfolio_value *= (1 + df['return'].iloc[i-1])
    
    # Return the positions as a pandas Series
    return pd.Series(positions, index=df.index)
