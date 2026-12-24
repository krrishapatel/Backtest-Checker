import pandas as pd
from sklearn.model_selection import GridSearchCV
from sklearn.linear_model import LinearRegression
from scipy.stats import norm

def strategy(df):
    # Define possible MA lengths to search for best performance
    ma_lengths = [5, 10, 15, 20, 25]

    # Initialize dataframe with NA values for the first row (before any moving average)
    df['MA_short'] = df.close.shift(1)
    df['MA_long'] = df.close.shift(-1)

    # Create a list of features to use in grid search
    features = {
        'short_ma_length': ma_lengths,
        'long_ma_length': ma_lengths
    }

    # Define the target variable (returns based on MA crossovers)
    def returns(df):
        df['short_signal'] = 0.5 * (df['close'].shift(1) > df['MA_short'].shift(1)) - 0.5
        df['long_signal'] = 0.5 * (df['MA_long'].shift(-1) < df['close'].shift(-1)) - 0.5
        return df[['short_signal', 'long_signal']].mean(axis=1)

    # Perform grid search for optimal MA lengths
    param_grid = {'short_ma_length': ma_lengths, 'long_ma_length': ma_lengths}
    scores = {}
    for short_ma_length in features['short_ma_length']:
        for long_ma_length in features['long_ma_length']:
            model = LinearRegression()
            X = df[['short_ma_length', 'long_ma_length']]
            y = returns(df)
            model.fit(X, y)
            scores[(short_ma_length, long_ma_length)] = model.score(X, y)

    # Find best MA lengths based on grid search results
    best_combination = min(scores, key=scores.get)
    df['best_short_ma'] = df.index.map(lambda x: short for short in features['short_ma_length'] if (x, short) == best_combination)
    df['best_long_ma'] = df.index.map(lambda x: long for long in features['long_ma_length'] if (x, long) == best_combination)

    # Generate trading signals based on the best MA lengths
    df['signal'] = 0.5 * (df['close'].shift(1) > df['best_short_ma'].shift(1)) - 0.5
    df.loc[df['best_long_ma'] < df['close'], 'signal'] -= 1

    # Calculate daily returns based on trading signals
    df['return'] = df.groupby(df.index.floor('D'))['signal'].cumsum() * (df.close / df.close.shift(1) - 1)

    return df[['position', 'return']]
