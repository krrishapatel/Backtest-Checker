import numpy as np
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler


def strategy(df, lags=10, min_train=504, retrain=63):
    returns = df["close"].pct_change()
    X = pd.concat({f"lag{i}": returns.shift(i) for i in range(1, lags + 1)}, axis=1).dropna()
    y = (returns > 0).astype(int).loc[X.index]

    position = pd.Series(0.0, index=df.index)
    for start in range(min_train, len(X), retrain):
        if y.iloc[:start].nunique() < 2:
            continue
        scaler = StandardScaler().fit(X.iloc[:start])
        model = MLPClassifier(hidden_layer_sizes=(16, 8), alpha=0.01, max_iter=500, random_state=42)
        model.fit(scaler.transform(X.iloc[:start]), y.iloc[:start])
        block = X.iloc[start:start + retrain]
        position.loc[block.index] = model.predict(scaler.transform(block))

    return position
