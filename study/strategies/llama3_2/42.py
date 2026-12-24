import pandas as pd
import numpy as np

def strategy(df):
    # Calculate swing high and low
    df['swing_high'] = df['high'].max()
    df['swing_low'] = df['low'].min()

    # Define Fibonacci retracement levels (23.6%, 38.2%, 61.8%)
    fib_levels = [0.236, 0.382, 0.618]

    # Calculate the last swing high and low
    last_high, last_low = df.loc[df['high'].idxmax(), ['high', 'low']]
    last_close = df.loc[df['close'].idxmax(), 'close']

    # Initialize position array
    positions = np.zeros(len(df))

    # Loop through each day in the DataFrame
    for i, row in df.iterrows():
        # Calculate return from previous close to current close
        ret = row['close'] - last_close

        # Check if we are at a swing high or low
        if (row['high'] >= last_high) & (row['low'] <= last_low):
            # Calculate Fibonacci retracement levels
            fib_retr_levels = last_high * np.array(fib_levels)

            # Find the closest Fibonacci retracement level to current close
            min_diff = float('inf')
            pos = None
            for fib_level in fib_retr_levels:
                diff = abs(row['close'] - fib_level)
                if diff < min_diff:
                    min_diff = diff
                    pos = 1 if row['close'] > fib_level else -1

            # Set position based on closest Fibonacci retracement level
            positions[i] = np.where(np.abs(df.loc[df.index <= i, 'close']) >= np.abs(pos * last_close), pos, 0)
        elif (i == len(df) - 1):
            # If we are at the last day and there is no previous close,
            # set position to the return from current close to last high
            positions[i] = ret

        # Update last high and low
        if i > 0:
            last_high, last_low = row['high'], row['low']
            last_close = row['close']

    # Return positions
    return pd.Series(positions)
