import numpy as np
from sklearn.cluster import KMeans
import pandas as pd

def strategy(df):
    # Calculate daily returns
    df['return'] = (df['close'].shift(-1) - df['close']) / df['close']
    
    # Create feature matrix for k-means clustering
    X = df[['open', 'high', 'low', 'volume']]
    
    # Perform k-means clustering on the last 20 days of data
    X_last_20_days = X[-20:]
    km = KMeans(n_clusters=3)  # assuming 3 regimes (not specified in problem)
    cluster_labels = km.fit_predict(X_last_20_days)
    
    # Predict cluster labels for the rest of the data
    cluster_pred = km.predict(X[:-20])
    
    # Create a mask to determine which days are in each regime
    regime_mask = [0 if label == 1 else 1 if label == 2 else -1 for label in cluster_pred]
    
    # Create the position series
    pos = np.where(df.index.get_level_values(0) >= pd.to_datetime('2023-01-01'), 
                  np.where(regime_mask == 1, 1, np.where(regime_mask == -1, -1, 0)), 
                  np.where(cluster_pred[-20:] == cluster_labels[-20:], 
                           1 if regime_mask[-20:] == 1 else -1, 0))
    
    # Calculate the position based on returns
    pos_return = (df['return'].shift(-1) * pos).cumsum()
    
    # Ensure non-negative positions and return values
    pos_return[pos_return < 0] = 0
    pos[pos_return < 0] = 0
    
    # Return the final position series with returns
    return pos_return
