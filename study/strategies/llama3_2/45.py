import pandas as pd
import numpy as np
from sklearn.metrics import mean_absolute_error

def strategy(df):
    # Calculate daily returns
    df['ret'] = (df['close'].pct_change() + 1).cumprod()

    # Calculate ensemble vote of momentum
    momentum_short = df['low'].rolling(20, min_periods=1) < df['low'].shift(1)
    momentum_long = df['high'].rolling(20, min_periods=1) > df['high'].shift(1)
    momentum = np.where(momentum_short + momentum_long == 2, -1, np.where(momentum_short + momentum_long == 1, 0.5, 1))

    # Calculate mean reversion
    mvr = (df['low'] / df['high']).rolling(window=20, min_periods=1).mean()
    if mvr.iloc[-1] < 0.5:
        signal = np.where(df['close'].shift(1) > df['close'], -1, 1)
    else:
        signal = np.zeros_like(momentum)

    # Calculate breakout signals
    long_breakout = df['high'] > df['high'].rolling(window=20, min_periods=1).max()
    short_breakout = df['low'] < df['low'].rolling(window=20, min_periods=1).min()

    # Ensemble the signals
    ensemble_signal = np.where(momentum + signal + long_breakout - short_breakout == 2, -1, 
                               np.where((momentum + signal + long_breakout - short_breakout) == 1, 0.5, 1))

    # Initialize position and returns
    positions = [0]
    returns = []

    for i in range(1, len(df)):
        position = int(np.sign(ensemble_signal.iloc[i-1]))
        if position != 0:
            return_value = (df['ret'].iloc[i] - df['ret'].iloc[i-1]) * np.abs(position)
            positions.append(position)
            returns.append(return_value)

    # Calculate the cumulative returns
    cumulative_returns = pd.Series(returns).cumprod()

    # Create a DataFrame with the position and the returns
    result = pd.DataFrame({'position': positions, 'return': returns})
    return result
