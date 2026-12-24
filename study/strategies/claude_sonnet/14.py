import pandas as pd


def strategy(df, entry=55, exit=20):
    high_entry = df["high"].rolling(entry).max().shift(1)
    low_entry = df["low"].rolling(entry).min().shift(1)
    high_exit = df["high"].rolling(exit).max().shift(1)
    low_exit = df["low"].rolling(exit).min().shift(1)

    position = 0
    positions = []
    for c, he, le, hx, lx in zip(df["close"], high_entry, low_entry, high_exit, low_exit):
        if position == 1 and c < lx:
            position = 0
        elif position == -1 and c > hx:
            position = 0
        if position == 0:
            if c > he:
                position = 1
            elif c < le:
                position = -1
        positions.append(position)

    return pd.Series(positions, index=df.index, dtype=float).shift(1).fillna(0)
