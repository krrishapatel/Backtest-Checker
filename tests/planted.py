"""Strategies with a known answer. A leaky one marks the guilty line with `# LEAK`.

All are written for timing "held": the position on a day must be chosen before that day.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------- leaky


def leaky_no_shift(df):
    fast = df["close"].rolling(5).mean()
    slow = df["close"].rolling(30).mean()
    pos = np.where(fast > slow, 1, -1)  # LEAK
    return pd.Series(pos, index=df.index)


def leaky_no_shift_returned(df):
    ret = df["close"].pct_change()
    return (ret > 0).astype(int)  # LEAK


def leaky_negative_shift(df):
    tomorrow = df["close"].shift(-1)  # LEAK
    signal = (tomorrow > df["close"]).astype(int)
    return signal.shift(1)


def leaky_negative_shift_column(df):
    df["ma"] = df["close"].rolling(10).mean()
    df["next"] = df["close"].shift(-5)  # LEAK
    df["position"] = 0
    df.loc[df["next"] > df["ma"], "position"] = 1
    return df["position"]


def leaky_negative_pct_change(df):
    forward = -df["close"].pct_change(-3)  # LEAK
    return np.sign(forward).shift(1)


def leaky_whole_file_zscore(df):
    z = (df["close"] - df["close"].mean()) / df["close"].std()  # LEAK
    return (z < -0.5).astype(int).shift(1)


def leaky_whole_file_scalar(df):
    ret = df["close"].pct_change()
    cutoff = ret.quantile(0.8)  # LEAK
    big = ret > cutoff
    return big.astype(int).shift(1)


def leaky_whole_file_max(df):
    top = df["close"].max()  # LEAK
    drop = df["close"] / top - 1
    return (drop < -0.2).astype(int).shift(1)


def leaky_whole_file_vol(df):
    ret = df["close"].pct_change()
    vol = ret.std()  # LEAK
    momentum = df["close"].pct_change(20)
    size = momentum / (vol * np.sqrt(20))
    return size.clip(-1, 1).shift(1)


def leaky_centered_window(df):
    smooth = df["close"].rolling(11, center=True).mean()  # LEAK
    return (smooth.diff() > 0).astype(int).shift(1)


def leaky_backfill(df):
    ma = df["close"].rolling(50).mean().bfill()  # LEAK
    return (df["close"] > ma).astype(int).shift(1)


def leaky_interpolate(df):
    weekly = df["close"].where(np.arange(len(df)) % 5 == 0)
    smooth = weekly.interpolate()  # LEAK
    return (smooth.diff() > 0).astype(int).shift(1)


def leaky_reversed(df):
    back = df["close"][::-1].rolling(10).mean()[::-1]  # LEAK
    return (back > df["close"]).astype(int).shift(1)


def leaky_rank(df):
    rank = df["close"].rank(pct=True)  # LEAK
    return (rank < 0.3).astype(int).shift(1)


def leaky_scaler(df):
    x = df[["close", "volume"]].pct_change().fillna(0)
    scaled = StandardScaler().fit_transform(x)  # LEAK
    return pd.Series(np.where(scaled[:, 0] > 0.5, 1, 0), index=df.index).shift(1)


def leaky_fit_everything(df):
    ret = df["close"].pct_change()
    x = pd.DataFrame({"a": ret.shift(1), "b": ret.shift(2)}).fillna(0)
    y = (ret > 0).astype(int)
    model = LogisticRegression()
    model.fit(x, y)  # LEAK
    prob = model.predict_proba(x)[:, 1]
    return pd.Series(np.where(prob > 0.5, 1, -1), index=df.index)


def leaky_forest_in_sample(df):
    ret = df["close"].pct_change()
    x = pd.DataFrame({"a": ret.shift(1), "b": ret.rolling(5).mean().shift(1)}).fillna(0)
    y = (ret > 0).astype(int)
    model = RandomForestClassifier(n_estimators=10, random_state=0).fit(x, y)  # LEAK
    return pd.Series(model.predict(x), index=df.index)


def leaky_trend_line(df):
    t = np.arange(len(df))
    slope, start = np.polyfit(t, df["close"], 1)  # LEAK
    line = slope * t + start
    return (df["close"] < line).astype(int).shift(1)


def leaky_loop_next_bar(df):
    close = df["close"].values
    pos = np.zeros(len(df))
    for i in range(1, len(df) - 1):
        if close[i + 1] > close[i]:  # LEAK
            pos[i] = 1
    return pd.Series(pos, index=df.index)


def leaky_loop_same_day(df):
    out = []
    for i in range(len(df)):
        window = df["close"].iloc[max(0, i - 9) : i + 1]
        out.append(1 if df["close"].iloc[i] > window.mean() else 0)  # LEAK
    return pd.Series(out, index=df.index)


def leaky_loop_peek_window(df):
    close = df["close"].to_numpy()
    out = np.zeros(len(df))
    for i in range(10, len(df)):
        out[i] = 1 if close[i] == close[i - 10 : i + 11].min() else out[i - 1]  # LEAK
    return out


def leaky_group_by_month(df):
    month = df.index.to_period("M")
    high = df.groupby(month)["high"].transform("max")  # LEAK
    return (df["close"] < 0.95 * high).astype(int).shift(1)


def leaky_convolve(df):
    smooth = np.convolve(df["close"], np.ones(9) / 9, mode="same")  # LEAK
    return pd.Series(np.gradient(smooth) > 0, index=df.index).astype(int).shift(1)


def leaky_final_price(df):
    end = df["close"].iloc[-1]  # LEAK
    return (df["close"] < end).astype(int).shift(1)


def leaky_todays_high(df):
    breakout = df["high"] > df["high"].shift(1).rolling(20).max()  # LEAK
    return breakout.astype(int)


def _smooth(prices, width):
    return prices.rolling(width, center=True).mean()  # LEAK


def leaky_in_helper(df):
    level = _smooth(df["close"], 7)
    signal = df["close"] < level
    return signal.astype(int).shift(1)


def leaky_label_with_clean_decoy(df):
    label = (df["close"].shift(-1) > df["close"]).astype(int)
    ret = df["close"].pct_change().fillna(0).to_numpy().reshape(-1, 1)
    half = len(df) // 2
    LogisticRegression().fit(ret[: half - 1], label.iloc[: half - 1])
    top = df["close"].max()  # LEAK
    return (df["close"] > 0.8 * top).astype(int).shift(1)


def leaky_weekly_bar(df):
    weekly = df["close"].resample("W").last()
    trend = (weekly > weekly.shift(1)).astype(int)
    daily = trend.reindex(df.index, method="bfill")  # LEAK
    return daily.shift(1)


def leaky_todays_range(df):
    width = (df["high"] - df["low"]) / df["close"]
    wide = width > width.shift(1).rolling(20).mean()  # LEAK
    return wide.astype(int)


def leaky_mask_assignment(df):
    df["change"] = df["close"].diff()
    df["usual"] = df["change"].abs().rolling(20).mean() * 2
    pos = pd.Series(0, index=df.index)
    pos[df["change"] < 0] = 1  # LEAK
    return pos


def leaky_other_column_written_later(df):
    before = df["close"].shift(1)
    df["position"] = np.where(df["close"] > before, 1, 0)  # LEAK
    df["earned"] = df["position"].shift(1) * (df["close"] / before - 1)
    return df["position"]


def leaky_returns_a_table(df):
    df["position"] = np.where(df["close"] > df["open"], 1, 0)  # LEAK
    df["return"] = df["close"].pct_change()
    return df[["position", "return"]].dropna()


# ---------------------------------------------------------------- clean


def clean_moving_average(df):
    fast, slow = df["close"].rolling(5).mean(), df["close"].rolling(30).mean()
    return pd.Series(np.where(fast > slow, 1, -1), index=df.index).shift(1)


def clean_expanding_zscore(df):
    past = df["close"].expanding(20)
    z = (df["close"] - past.mean()) / past.std()
    return (z < -0.5).astype(int).shift(1)


def clean_rsi(df):
    move = df["close"].diff()
    up = move.clip(lower=0).ewm(alpha=1 / 14).mean()
    down = (-move.clip(upper=0)).ewm(alpha=1 / 14).mean()
    rsi = 100 - 100 / (1 + up / down)
    pos = pd.Series(np.nan, index=df.index)
    pos[rsi < 35] = 1
    pos[rsi > 65] = 0
    return pos.ffill().fillna(0).shift(1)


def clean_loop_with_stop(df):
    close = df["close"].to_numpy()
    out, holding, entry = np.zeros(len(df)), False, 0.0
    for i in range(21, len(df)):
        out[i] = float(holding)
        if holding and close[i] < 0.95 * entry:
            holding = False
        elif not holding and close[i] > close[i - 20 : i].max():
            holding, entry = True, close[i]
        out[i] = out[i]
    return out


def clean_train_test_split(df):
    ret = df["close"].pct_change()
    x = pd.DataFrame({"a": ret.shift(1), "b": ret.shift(2)}).fillna(0)
    y = (ret > 0).astype(int)
    split = int(len(df) * 0.6)
    model = LogisticRegression().fit(x.iloc[:split], y.iloc[:split])
    pos = pd.Series(0, index=df.index)
    pos.iloc[split:] = np.where(model.predict_proba(x.iloc[split:])[:, 1] > 0.5, 1, -1)
    return pos


def clean_walk_forward(df):
    ret = df["close"].pct_change().fillna(0)
    x = pd.concat([ret.shift(1), ret.shift(2)], axis=1).fillna(0).to_numpy()
    y = ret.to_numpy()
    out = np.zeros(len(df))
    for start in range(120, len(df), 40):
        model = LinearRegression().fit(x[:start], y[:start])
        out[start : start + 40] = np.sign(model.predict(x[start : start + 40]))
    return out


def clean_label_in_training_only(df):
    label = (df["close"].shift(-1) > df["close"]).astype(int)
    x = df["close"].pct_change().fillna(0).to_numpy().reshape(-1, 1)
    out = np.zeros(len(df))
    for i in range(100, len(df) - 1, 25):
        model = LogisticRegression().fit(x[: i - 1], label.iloc[: i - 1])
        out[i + 1 : i + 26] = model.predict(x[i : i + 25])[: len(out[i + 1 : i + 26])]
    return out


def clean_breakout(df):
    top = df["high"].rolling(20).max().shift(1)
    bottom = df["low"].rolling(20).min().shift(1)
    raw = pd.Series(np.nan, index=df.index)
    raw[df["close"] > top] = 1
    raw[df["close"] < bottom] = -1
    return raw.ffill().fillna(0).shift(1)


def clean_vol_target(df):
    ret = df["close"].pct_change()
    size = 0.01 / ret.rolling(20).std()
    return size.clip(0, 2).shift(1)


def clean_weekly_bar(df):
    weekly = df["close"].resample("W").last()
    trend = (weekly > weekly.shift(1)).astype(int).shift(1)
    return trend.reindex(df.index, method="ffill").shift(1)


def clean_dropna(df):
    df["ma"] = df["close"].rolling(40).mean()
    df = df.dropna()
    return (df["close"] > df["ma"]).astype(int).shift(1).fillna(0)


def clean_volume_spike(df):
    usual = df["volume"].rolling(20).median()
    return ((df["volume"] > 1.5 * usual) & (df["close"] > df["open"])).astype(int).shift(1)


def clean_unused_future_column(df):
    df["tomorrow"] = df["close"].shift(-1)
    df["average"] = df["close"].mean()
    return (df["close"].diff(3) > 0).astype(int).shift(1)


def clean_calendar(df):
    return pd.Series((df.index.dayofweek == 0).astype(int), index=df.index)


def clean_seeded_noise(df):
    rng = np.random.default_rng(3)
    return pd.Series(rng.choice([-1, 1], len(df)), index=df.index)


def clean_buy_and_hold(df):
    return np.ones(len(df))


def clean_filled_gaps(df):
    weekly = df["close"].where(np.arange(len(df)) % 5 == 0).ffill()
    return (weekly.diff(5) > 0).astype(int).shift(1)


def clean_expanding_forest(df):
    ret = df["close"].pct_change().fillna(0)
    x = ret.shift(1).fillna(0).to_numpy().reshape(-1, 1)
    y = (ret > 0).astype(int).to_numpy()
    out = np.zeros(len(df))
    for start in range(200, len(df), 150):
        model = RandomForestClassifier(n_estimators=5).fit(x[:start], y[:start])
        out[start : start + 150] = model.predict(x[start : start + 150])
    return out


ALL = {k: v for k, v in list(globals().items()) if k.startswith(("leaky_", "clean_"))}
