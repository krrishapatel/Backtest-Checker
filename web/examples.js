// The three examples from the repository's examples folder, plus one with a rarer mistake.
export const EXAMPLES = {
  missing_shift: {
    label: "20-day average",
    code: `def strategy(df):
    """Hold the stock while it is above its 20-day average."""
    average = df["close"].rolling(20).mean()
    above = df["close"] > average
    return above.astype(int)
`,
  },
  whole_file_average: {
    label: "Buy low, sell high",
    code: `def strategy(df):
    """Buy when the price is unusually low, sell when it is unusually high."""
    mean = df["close"].mean()
    std = df["close"].std()
    score = (df["close"] - mean) / std
    position = (score < -0.5).astype(int) - (score > 0.5).astype(int)
    return position.shift(1)
`,
  },
  weekly_trend: {
    label: "Weekly trend",
    code: `def strategy(df):
    """Hold the stock during weeks that close higher than the week before."""
    weekly = df["close"].resample("W").last()
    rising = (weekly > weekly.shift(1)).astype(int)
    daily = rising.reindex(df.index, method="bfill")
    return daily.shift(1)
`,
  },
  clean: {
    label: "Two averages",
    code: `def strategy(df):
    """Hold the stock while its 10-day average is above its 50-day average."""
    fast = df["close"].rolling(10).mean()
    slow = df["close"].rolling(50).mean()
    return (fast > slow).astype(int).shift(1)
`,
  },
};
