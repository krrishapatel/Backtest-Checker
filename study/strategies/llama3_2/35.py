import pandas as pd
import numpy as np

def strategy(df):
    df['100day_avg'] = df['close'].rolling(100).mean()

    signal = ((df['close'] > df['100day_avg']) & (df['close'].shift(1) < df['100day_avg'].shift(1))) | \
             ((df['close'] < df['100day_avg']) & (df['close'].shift(1) > df['100day_avg'].shift(1)))

    signal = signal.astype(int)

    long_signals = signal[(signal == 1)]
    short_signals = signal[~(signal == 0)]

    # Adding some adjustments to the signals
    df.loc[long_signals.index, 'position'] = np.where(df['close'][long_signals.index] > df['100day_avg'][long_signals.index], 1,
                                                   -np.inf)
    df.loc[short_signals.index, 'position'] = np.where(df['close'][short_signals.index] < df['100day_avg'][short_signals.index], -1,
285                                         np.inf)

    df['return'] = (df['close'].shift(-1) - df['close']).fillna(0)
    df['pos_return'] = df['position'].shift() * df['return']

    # Adding position with flat days
    today_position = 0
    for i in range(len(df)):
        if i == 0:
            continue

        df.loc[i, 'position'] += df.loc[i-1, 'pos_return']
        
        # Check if we need to adjust the position due to a new entry or exit signal
        long_signal = ((df['close'][i] > df['100day_avg'][i]) & (df['close'].shift(1)[i] < df['100day_avg'].shift(1)[i]))
        short_signal = ((df['close'][i] < df['100day_avg'][i]) & (df['close'].shift(1)[i] > df['100day_avg'].shift(1)[i]))

        if long_signal and today_position != 0:
            df.loc[i, 'position'] = 1
            today_position = 0
        elif short_signal and today_position != 0:
            df.loc[i, 'position'] = -1
            today_position = 0

    return df[['position']]
