import numpy as np
import pandas as pd


def strategy(df, window=20, min_train=252, retrain=63):
    close = df["close"]
    returns = close.pct_change().fillna(0)
    roc = close.pct_change(window)
    position = pd.Series(0.0, index=df.index)

    for start in range(min_train, len(df), retrain):
        past_roc = roc.iloc[:start]
        next_ret = returns.shift(-1).iloc[:start - 1]
        candidates = past_roc.quantile(np.linspace(0.1, 0.9, 17)).values

        def sharpe(threshold):
            pnl = next_ret * (past_roc.iloc[:-1] > threshold)
            std = pnl.std()
            return pnl.mean() / std if std > 0 else -np.inf

        best = max(candidates, key=sharpe)
        block = slice(start, start + retrain)
        # yesterday's ROC decides today's position
        position.iloc[block] = (roc.shift(1).iloc[block] > best).astype(float)

    return position
