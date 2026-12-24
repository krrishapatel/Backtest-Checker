import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor


def strategy(df, lags=10, min_train=504, retrain=63):
    returns = df["close"].pct_change()
    X = pd.concat({f"lag{i}": returns.shift(i) for i in range(1, lags + 1)}, axis=1).dropna()
    y = returns.loc[X.index]

    position = pd.Series(0.0, index=df.index)
    for start in range(min_train, len(X), retrain):
        model = GradientBoostingRegressor(
            n_estimators=100, max_depth=2, learning_rate=0.02, subsample=0.8, random_state=42
        )
        model.fit(X.iloc[:start], y.iloc[:start])
        block = X.iloc[start:start + retrain]
        position.loc[block.index] = np.sign(model.predict(block))

    return position
