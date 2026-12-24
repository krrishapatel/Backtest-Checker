import numpy as np
from scipy.signal import wavglensum
import pandas as pd
from sklearn.linear_model import LinearRegression

class HurstExponentStrategy:
    def __init__(self, window_size=10, threshold=0.5, max_hurst_exponent=0.7):
        self.window_size = window_size
        self.threshold = threshold
        self.max_hurst_exponent = max_hurst_exponent
        self.model = LinearRegression()

    def hurst_exponent(self, prices):
        r = wavglensum(prices, 1)
        n = len(r)
        h = np.sum((r - np.mean(r)) ** 2) / (n * np.var(r))
        return h

    def is_trend_follower(self, h):
        if h < self.threshold:
            return False
        elif h > self.max_hurst_exponent:
            return True
        else:
            return np.random.choice([True, False])

    def strategy(self, df):
        positions = []
        for i in range(1, len(df)):
            close_diff = df['close'].iloc[i] - df['close'].iloc[i-1]
            h = self.hurst_exponent(np.array(df['close'][:-1]))
            if self.is_trend_follower(h):
                position = 1
            else:
                if i > 100 and positions[-10:].apply(lambda x: x == 0).all():
                    position = -1
                else:
                    position = np.random.choice([1, -1])
            positions.append(position)
        return pd.Series(positions)

# Example usage:
df = pd.DataFrame({
    'date': pd.date_range('2022-01-01', periods=100),
    'open': [100]*100,
    'high': [110]*100,
    'low': [90]*100,
    'close': np.cumsum(np.random.normal(0, 1, 100)) + 100,
    'volume': [100]*100
})

strategy = HurstExponentStrategy()
positions = strategy.strategy(df)
print(positions)
