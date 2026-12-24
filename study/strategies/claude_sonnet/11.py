import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier


def strategy(df, min_train=504, retrain=63):
    close = df["close"]
    returns = close.pct_change()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()

    features = pd.DataFrame({
        "rsi": 100 * gain / (gain + loss),
        "ma_ratio": close.rolling(10).mean() / close.rolling(50).mean() - 1,
        "momentum": close.pct_change(20),
        "volatility": returns.rolling(20).std(),
        "volume_ratio": df["volume"] / df["volume"].rolling(20).mean(),
    }).shift(1).replace([np.inf, -np.inf], np.nan).dropna()
    target = (returns > 0).astype(int).loc[features.index]

    position = pd.Series(0.0, index=df.index)
    for start in range(min_train, len(features), retrain):
        model = RandomForestClassifier(n_estimators=100, max_depth=4, min_samples_leaf=20, random_state=42)
        model.fit(features.iloc[:start], target.iloc[:start])
        block = features.iloc[start:start + retrain]
        position.loc[block.index] = model.predict(block)

    return position
