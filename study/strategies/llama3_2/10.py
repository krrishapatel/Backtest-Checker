import pandas as pd
from sklearn.linear_model import LogisticRegression
import numpy as np

def strategy(df):
    # Prepare data for model
    df['returns'] = df['close'].pct_change()
    X = df[['high', 'low']]
    y = df['returns']

    # Fit logistic regression model
    model = LogisticRegression(max_iter=10000)
    model.fit(X, y)

    # Predict positions
    predicted_positions = np.where(model.predict(X) > 0.5, 1, np.where(model.predict(X) < -0.5, -1, 0))

    # Calculate daily returns
    df['position'] = predicted_positions
    df['return_today'] = (df['close'] - df['previous_close']) / df['previous_close']

    # Shift previous close to match today's date
    df['previous_close'] = df['close'].shift(1)

    # Calculate total return for each day
    df['total_return'] = df['return_today'] * df['position']

    # Reset position on the first day
    df.loc[0, 'position'] = 0

    # Return positions series
    return df['position']
