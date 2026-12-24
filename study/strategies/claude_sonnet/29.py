import numpy as np
import pandas as pd


def strategy(df, top_n=6, min_years=3):
    returns = df["close"].pct_change().fillna(0)
    position = pd.Series(0.0, index=df.index)

    # each year, pick the best months using earlier years only
    for year in np.unique(df.index.year):
        past = returns[df.index.year < year]
        if past.index.year.nunique() < min_years:
            continue
        monthly = past.groupby([past.index.year, past.index.month]).apply(lambda r: (1 + r).prod() - 1)
        best = monthly.groupby(level=1).mean().nlargest(top_n).index
        position[(df.index.year == year) & df.index.month.isin(best)] = 1.0

    return position
