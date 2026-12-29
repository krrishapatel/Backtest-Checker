"""Price data: loading a CSV, making random prices, and rewriting the future."""

from __future__ import annotations

import numpy as np
import pandas as pd

PRICES = ("open", "high", "low", "close")


def load_csv(path) -> pd.DataFrame:
    """Read a price file with a date column and at least a close column."""
    df = pd.read_csv(path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    for name in ("date", "datetime", "timestamp", "time"):
        if name in df.columns:
            df[name] = pd.to_datetime(df[name])
            df = df.set_index(name)
            break
    if "close" not in df.columns:
        raise ValueError(f"{path} needs a 'close' column, found: {', '.join(df.columns)}")
    if not df.index.is_monotonic_increasing:
        df = df.sort_index()
    if not df.index.is_unique:
        raise ValueError(f"{path} has repeated dates; this checks one instrument at a time")
    if (df["close"] <= 0).any() or df["close"].isna().any():
        raise ValueError(f"{path} has missing, zero or negative closes")
    return df


def random_prices(days: int = 750, seed: int = 7, vol: float = 0.015) -> pd.DataFrame:
    """Daily prices with nothing to predict: every return is independent noise."""
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(-vol**2 / 2, vol, days)))
    prev = np.concatenate([[100.0], close[:-1]])
    open_ = prev * np.exp(rng.normal(0, vol / 4, days))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, vol / 3, days)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, vol / 3, days)))
    volume = np.round(1e6 * np.exp(rng.normal(0, 0.4, days)))
    index = pd.bdate_range("2021-01-04", periods=days, name="date")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=index
    )


def rewrite_future(df: pd.DataFrame, cut: int, kind: str, seed: int, timing: str) -> pd.DataFrame:
    """Copy df with every row after `cut` changed. Rows up to `cut` stay identical.

    With timing="open" only the open of row `cut` is known, so the rest of that row changes too.
    """
    out = df.copy()
    n = len(df)
    rng = np.random.default_rng(seed)
    first = cut if timing == "open" else cut + 1
    if first >= n:
        return out
    m = n - first
    if kind == "up":
        factor = np.full(m, 1.35)
    elif kind == "down":
        factor = np.full(m, 0.65)
    elif kind == "flat":
        factor = np.ones(m)
    else:
        step = max(float(df["close"].pct_change().std()), 1e-4) * 3
        factor = np.exp(np.cumsum(rng.normal(0, step, m)))

    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_bool_dtype(df[col]):
            continue
        old = df[col].to_numpy(dtype=float, copy=True)
        if col in PRICES or col == "adj close":
            new = old[first:] * factor
            if kind == "flat":  # trading stops: every later price equals the last known close
                new = np.full(m, float(df["open" if timing == "open" else "close"].iloc[cut]))
            elif kind == "walk" and col in ("open", "high", "low"):  # days of a new shape
                new = new * np.exp(rng.normal(0, 2 * step, m))
        elif col == "volume":
            new = old[first:] * np.exp(rng.normal(0, 1, m)) if kind != "flat" else np.zeros(m)
            new = np.round(new)
        else:
            spread = float(np.nanstd(old)) or 1.0
            new = old[first:] + rng.normal(0, 2 * spread, m)
        if timing == "open" and col == "open":
            new[0] = old[cut]
        old[first:] = new
        out[col] = old
    # Keep every rewritten day possible: the high is the highest price, the low the lowest.
    have = [c for c in PRICES if c in out.columns]
    later = out[have].iloc[first:].to_numpy(dtype=float)
    for col, pick in (("high", np.max), ("low", np.min)):
        if col in have:
            values = out[col].to_numpy(dtype=float, copy=True)
            values[first:] = pick(later, axis=1)
            out[col] = values
    return out
