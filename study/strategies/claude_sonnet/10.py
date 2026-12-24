import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression


def strategy(df, lags=5, min_train=252, retrain=21):
    returns = df["close"].pct_change()
    X = pd.concat({f"lag{i}": returns.shift(i) for i in range(1, lags + 1)}, axis=1)
    y = (returns > 0).astype(int)

    data = X.dropna()
    target = y.loc[data.index]
    position = pd.Series(0.0, index=df.index)

    # walk forward: train only on days before the block being predicted
    for start in range(min_train, len(data), retrain):
        model = LogisticRegression()
        train_y = target.iloc[:start]
        if train_y.nunique() < 2:
            continue
        model.fit(data.iloc[:start], train_y)
        block = data.iloc[start:start + retrain]
        prob = model.predict_proba(block)[:, 1]
        position.loc[block.index] = np.where(prob > 0.5, 1.0, 0.0)

    return position
