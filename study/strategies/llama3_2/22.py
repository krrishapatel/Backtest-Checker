import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split
import numpy as np

def strategy(df):
    # Create lagged features
    df_lagged = df.copy()
    for i in range(1, 10): 
        df_lagged[f'l_{i}'] = df.shift(i)

    # Drop first row and column due to NaN values
    df_lagged.drop(df_lagged.iloc[0], inplace=True)
    df_lagged = df_lagged.drop('open', axis=1)

    # Define target variable
    y = df['close'].pct_change()

    # Create features
    X = df_lagged

    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Train gradient boosting model
    gbm = GradientBoostingRegressor(n_estimators=100, learning_rate=0.1)
    gbm.fit(X_train, y_train)

    # Make predictions on training and testing sets
    y_pred_train = gbm.predict(X_train)
    y_pred_test = gbm.predict(X_test)

    # Evaluate model performance
    score_train = np.mean((y_pred_train - y_train) ** 2)
    score_test = np.mean((y_pred_test - y_test) ** 2)

    print(f'Training score: {score_train:.3f}')
    print(f'Testing score: {score_test:.3f}')

    # Make predictions on original dataframe
    predictions = gbm.predict(df_lagged)
    df['position'] = np.where(predictions > 0, 1, np.where(predictions < 0, -1, 0))

    return df['position']
