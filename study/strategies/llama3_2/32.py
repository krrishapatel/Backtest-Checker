import pandas as pd
import numpy as np

def strategy(df):
    df['sma'] = df['close'].rolling(window=14).mean()
    df['pssar'] = df['high'].max() - df['low'].min()

    # Add a column to track the position
    df['position'] = 0

    # Initialize variables for trend following
    ppsr = np.nan
    long_entry_price = None
    short_entry_price = None

    for index, row in df.iterrows():
        if pd.isna(row['pssar']):
            ppsr = np.nan
            continue
        
        # Update PPSAR values on each day
        ppsr = (row['high'] + row['low']) / 2
        
        # Check for long entry conditions
        if row['close'] > df.loc[index-1, 'sma'] and (long_entry_price is None or row['close'] < long_entry_price):
            long_entry_price = row['close']
            df.at[index, 'position'] = 1

        # Check for short entry conditions
        elif row['close'] < df.loc[index-1, 'sma'] and (short_entry_price is None or row['close'] > short_entry_price):
            short_entry_price = row['close']
            df.at[index, 'position'] = -1

    return df['position']
