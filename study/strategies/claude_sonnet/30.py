import pandas as pd


def strategy(df, top_n=2, min_history=252):
    returns = df["close"].pct_change()
    weekday = pd.Series(df.index.dayofweek, index=df.index)

    # average return of each weekday using only earlier days
    averages = pd.DataFrame({
        day: returns.where(weekday == day).expanding().mean().shift(1)
        for day in range(5)
    }).ffill()
    ranks = averages.rank(axis=1, ascending=False)

    position = pd.Series(0.0, index=df.index)
    for day in range(5):
        chosen = (weekday == day) & (ranks[day] <= top_n) & (averages[day] > 0)
        position[chosen] = 1.0
    position.iloc[:min_history] = 0.0
    return position
