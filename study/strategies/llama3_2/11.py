import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import numpy as np

def strategy(df):
    # Calculate indicators
    df['MA_50'] = df['close'].rolling(window=50).mean()
    df['MA_200'] = df['close'].rolling(window=200).mean()
    df['RSI'] = df['high'].diff().ewm(span=14, adjust=False).mean() * 100 / (df['low'].diff().ewm(span=14, adjust=False).abs())
    df['MACD'] = df['MA_50'].rolling(window=26).mean() - df['MA_200'].rolling(window=9).mean()
    
    # Create target column
    df['target'] = np.where(df['close'].diff().ewm(span=3, adjust=False) > 0, 1,
                           np.where(df['close'].diff().ewm(span=3, adjust=False) < 0, -1, 0))

    # Define features and target
    X = df[['RSI', 'MACD']]
    y = df['target']

    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Train random forest model
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    # Make predictions
    predictions = model.predict(X_test)

    # Calculate position based on prediction
    df['position'] = np.where(predictions == 1, 1,
                             np.where(predictions == -1, -1, 0))

    # Calculate daily returns
    df['return'] = (df['close'] - df['close'].shift(1)) / df['close'].shift(1) * df['position']

    return df[['position', 'return']]
