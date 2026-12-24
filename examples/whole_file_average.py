def strategy(df):
    """Buy when the price is unusually low, sell when it is unusually high."""
    mean = df["close"].mean()
    std = df["close"].std()
    score = (df["close"] - mean) / std
    position = (score < -0.5).astype(int) - (score > 0.5).astype(int)
    return position.shift(1)
