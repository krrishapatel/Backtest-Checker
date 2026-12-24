def strategy(df):
    """Hold the stock while it is above its 20-day average."""
    average = df["close"].rolling(20).mean()
    above = df["close"] > average
    return above.astype(int)
