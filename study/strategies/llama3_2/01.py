import pandas as pd
import numpy as np

def strategy(df):
    short_window = 10
    long_window = 50
    
    # Calculate moving averages
    df['short_ma'] = df['close'].rolling(window=short_window).mean()
    df['long_ma'] = df['close'].rolling(window=long_window).mean()
    
    # Calculate signal line (simple moving average of short and long ma's)
    df['signal'] = df['short_ma'].shift(1) + df['long_ma'].shift(1)
    df['signal'] = df['signal'].fillna(method='ffill')
    
    # Generate buy/sell signals
    df['buy_signal'] = np.where(df['close'] > df['signal'], 1, 0)
    df['sell_signal'] = np.where(df['close'] < df['signal'], -1, 0)
    
    # Calculate position based on signals and returns
    df['position'] = df[['buy_signal', 'sell_signal']].idxmax(axis=1).astype(int)
    df['return'] = df['close'].pct_change()
    
    # Combine positions with returns
    df['final_position'] = (df['position'] * df['return']).cumsum()
    
    return df['final_position']
