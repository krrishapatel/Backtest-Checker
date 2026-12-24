import pandas as pd
from sklearn.linear_model import LinearRegression

def strategy(df):
    # Calculate daily returns
    df['return'] = df['close'].pct_change()

    # Resample to get a slope of the last 20 closes
    df_resampled = df.rolling(window=20, min_periods=1).last()
    df_resampled.columns = ['slope']

    # Fit linear regression model for slope
    X = df_resampled['close'].values.reshape(-1, 1)
    y = df_resampled['slope']
    model = LinearRegression().fit(X, y)

    # Predict slopes and get positions
    predicted_slopes = model.predict(df_resampled['close'].values.reshape(-1, 1))
    df['position'] = (df['return'].cumsum() > predicted_slopes).astype(int)
    df['position'] = df['position'].fillna(0)

    # Calculate position value
    df['value'] = df['position'] * (df['close'] / df['close'].shift())

    return df[['position', 'value']]
