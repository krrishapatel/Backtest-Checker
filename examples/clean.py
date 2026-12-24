def strategy(df):
    """Hold the stock while its 10-day average is above its 50-day average."""
    fast = df["close"].rolling(10).mean()
    slow = df["close"].rolling(50).mean()
    return (fast > slow).astype(int).shift(1)
