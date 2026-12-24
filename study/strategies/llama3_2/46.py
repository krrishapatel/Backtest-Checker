import pandas as pd
from sklearn import svm
from sklearn.preprocessing import MinMaxScaler

def strategy(df):
    # Calculate scaled indicators
    df['scaled_close'] = (df['close'] - df['close'].min()) / (df['close'].max() - df['close'].min())
    df['scaled_volume'] = df['volume'] / df['volume'].sum()

    # Scale indicators using MinMaxScaler
    scaler = MinMaxScaler()
    df[['scaled_close', 'scaled_volume']] = scaler.fit_transform(df[['scaled_close', 'scaled_volume']])

    # Create feature matrix for SVM classifier
    X = df[['scaled_close', 'scaled_volume']]
    y = pd.Series([0]*len(df), index=df.index)

    # Train SVM classifier on training data (first 30 days)
    train_X, train_y = X[:30], y[:30]
    clf = svm.SVC(gamma='scale')
    clf.fit(train_X, train_y)

    # Predict positions for remaining days
    predictions = []
    for i in range(30, len(df)):
        new_X = pd.DataFrame([{'scaled_close': df['scaled_close'].iloc[i], 'scaled_volume': df['scaled_volume'].iloc[i]}])
        prediction = clf.predict(new_X)
        predictions.append(prediction[0])

    # Calculate daily returns
    positions = []
    for i in range(len(predictions)):
        pos = 1 if predictions[i] == 1 else -1 if predictions[i] == -1 else 0
        positions.append(pos)

        if i > 0:
            prev_pos = positions[-2]
            return_pos = (df['close'].iloc[i] / df['close'].iloc[i-1]) - 1
            positions.append(prev_pos + return_pos)

    # Convert positions to pandas Series
    positions = pd.Series(positions, index=df.index)
    
    return positions
