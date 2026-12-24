import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import numpy as np

def strategy(df):
    # Calculate returns
    df['returns'] = (df['close'].shift(-1) - df['close']) / df['close']
    
    # Select last 10 returns for training
    X_train, X_test, y_train, y_test = train_test_split(df[['returns']].tail(10), 
                                                         df['returns'].tail(10).values, test_size=0.5)
    
    # Train model
    mlp = MLPClassifier(hidden_layer_sizes=(100,), max_iter=10000, random_state=42)
    mlp.fit(X_train.values, y_train)
    
    # Predict on last 10 returns
    predictions = mlp.predict(X_test.values)
    
    # Evaluate model
    accuracy = accuracy_score(y_test, predictions)
    print(f'Model Accuracy: {accuracy:.3f}')
    
    # Make predictions for the rest of the data
    predicted_returns = []
    last_return = None
    
    for i in range(10, len(df)):
        X = df['returns'].iloc[i-10:i].values
        y = df['returns'].iloc[i]
        
        prediction = mlp.predict(X)
        predicted_return = np.mean(prediction)
        
        if last_return is not None:
            new_return = (last_return + predicted_return) / 2
        else:
            new_return = predicted_return
        
        df.loc[i, 'position'] = int(np.sign(new_return))
        
        predicted_returns.append(new_return)
        last_return = new_return
    
    # Create a pandas Series of positions
    df['position'] = pd.Series(predicted_returns)
    
    return df[['open', 'high', 'low', 'close', 'volume', 'position']]
