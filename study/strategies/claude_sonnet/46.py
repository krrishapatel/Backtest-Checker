import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def strategy(df, min_train=504, retrain=63):
    close = df["close"]
    returns = close.pct_change()
    features = pd.DataFrame({
        "ret1": returns,
        "ret5": close.pct_change(5),
        "ma_ratio": close / close.rolling(20).mean() - 1,
        "volatility": returns.rolling(20).std(),
        "range": (df["high"] - df["low"]) / close,
    }).shift(1).dropna()
    target = (returns > 0).astype(int).loc[features.index]

    position = pd.Series(0.0, index=df.index)
    for start in range(min_train, len(features), retrain):
        if target.iloc[:start].nunique() < 2:
            continue
        model = make_pipeline(StandardScaler(), SVC(C=0.5, gamma="scale"))
        model.fit(features.iloc[:start], target.iloc[:start])
        block = features.iloc[start:start + retrain]
        position.loc[block.index] = model.predict(block)

    return position
