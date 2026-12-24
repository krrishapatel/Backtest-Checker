import numpy as np
import pandas as pd


def strategy(df, train_window=504, retrain=63):
    close = df["close"]
    returns = close.pct_change().fillna(0)

    signals = {}
    for fast in [5, 10, 20, 30]:
        for slow in [50, 100, 150, 200]:
            sig = close.rolling(fast).mean() > close.rolling(slow).mean()
            signals[(fast, slow)] = sig.astype(float).shift(1).fillna(0)

    position = pd.Series(0.0, index=df.index)
    # choose the best pair on past data, then trade it on the next block
    for start in range(train_window, len(df), retrain):
        def sharpe(pair):
            pnl = (signals[pair] * returns).iloc[start - train_window:start]
            std = pnl.std()
            return pnl.mean() / std if std > 0 else -np.inf

        best = max(signals, key=sharpe)
        position.iloc[start:start + retrain] = signals[best].iloc[start:start + retrain]

    return position
