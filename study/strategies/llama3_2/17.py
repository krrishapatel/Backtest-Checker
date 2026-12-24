import pandas as pd

def strategy(df):
    # Calculate daily returns
    df['return'] = (df['close'] - df['close'].shift(1)) / df['close'].shift(1)

    # Create a mask for gap trading based on open against previous close
    gap_mask = (df['open'] > df['close'].shift(1))

    # Assign positions based on the mask
    df['position'] = np.where(gap_mask, 1, np.where(df['return'] < 0, -1, 0))

    # Calculate position value by multiplying the return with position and then summing them up
    df['value'] = df['position'].shift(1) * (df['close'] / df['close'].shift(1)) - df['position']

    # Return the final value of the positions 
    return df['value']
