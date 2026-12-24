import pandas as pd
from scipy.signal import medfilt

def strategy(df):
    # Calculate daily returns
    df['ret'] = df['close'].pct_change()

    # Apply moving average filter to smooth out noise
    window_size = 20
    df['moving_avg'] = df['close'].rolling(window=window_size).mean()
    df['diff'] = df['close'] - df['moving_avg']

    # Calculate slope using a Savitzky-Golay filter for smoother results than a simple rolling mean
    window_size_savgol = 11
    df['slope'] = pd.Series(
        medfilt(df['diff'].values, kernel_size=window_size_savgol)[1:],
        index=df.index[1:]
    )

    # Calculate the Kalman filter estimate of the trend (mean)
    Q = 0.01
    R = 0.1
    x_est, P = kalman_filter(df['slope'], Q, R)

    # Determine position based on slope and trend
    df['position'] = np.where(x_est > 0, 1, np.where(x_est < 0, -1, 0))

    # Adjust for fractional positions
    df['adjusted_position'] = df['position'].apply(lambda x: int(x * (df['close'].iloc[-1] / df['open'].iloc[0]) if x != 0 else 0))

    return df['adjusted_position']
def kalman_filter(data, Q, R):
    n = len(data)
    x_est = np.zeros(n)
    P = np.eye(n)

    for i in range(1, n):
        K = P / (P + Q / data[i-1]**2)
        x_pred = x_est[i-1] + K * data[i]
        P_pred = P - K * (P + Q / data[i-1]**2)

        # Kalman Gain to update estimates
        K = P_pred / (P_pred + R)
        x_est_update = x_pred + K * (data[i] - x_pred)
        P_update = P_pred - K * (R)

        x_est[i] = x_est_update
        P[i] = P_update

    return x_est, P
