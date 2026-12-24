import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def strategy(df, n_clusters=3, min_train=504, retrain=63):
    returns = df["close"].pct_change()
    features = pd.DataFrame({
        "momentum": df["close"].pct_change(20),
        "volatility": returns.rolling(20).std(),
    }).dropna()
    next_return = returns.shift(-1).loc[features.index]

    position = pd.Series(0.0, index=df.index)
    for start in range(min_train, len(features), retrain):
        scaler = StandardScaler().fit(features.iloc[:start])
        model = KMeans(n_clusters=n_clusters, n_init=10, random_state=42)
        labels = model.fit_predict(scaler.transform(features.iloc[:start]))

        # the last training day's next return is not known yet, so drop it
        past = next_return.iloc[:start - 1]
        best = past.groupby(labels[:-1]).mean().idxmax()

        block = features.iloc[start - 1:start - 1 + retrain]
        in_best = model.predict(scaler.transform(block)) == best
        position.loc[block.index] = in_best.astype(float)

    return position.shift(1).fillna(0)
