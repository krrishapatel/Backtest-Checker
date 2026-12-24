import pandas as pd
import numpy as np

def strategy(df):
    df['returns'] = (df['close'] - df['close'].shift(1))
    
    # Calculate daily volume ratio
    df['volume_ratio'] = df['volume'] / df['volume'].rolling(window=10).mean()
    
    # Buy signal
    buy_signal = np.where(df['volume_ratio'] > 2 * df['volume'].mean(), True, False)
    
    # Short signal
    short_signal = ~np.where(buy_signal, True, False)
    
    # Generate positions
    long_positions = buy_signal & (df['close'] < df['high'])
    short_positions = short_signal & (df['close'] > df['low'])
    
    # Generate positions
    positions = pd.Series(np.where((long_positions | short_positions) & (df['close'] >= df['open']), 1, 
                                   np.where((buy_signal & (df['close'] < df['high'])) | (short_signal & (df['close'] > df['low'])), -1, 0)),
                            index=df.index)
    
    # Calculate returns
    positions['return'] = df['returns'].cumsum()
    
    return positions
