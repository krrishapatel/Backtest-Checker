"""Replay a strategy one day at a time, so it can only see what was known that day."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .check import StrategyError, run


@dataclass
class Score:
    total: float  # total return, 0.10 means +10%
    sharpe: float  # yearly, from daily returns
    curve: np.ndarray


def day_returns(df: pd.DataFrame, timing: str) -> np.ndarray:
    """The return each day's position earns."""
    price = (df["open"] if timing == "open" else df["close"]).to_numpy(dtype=float)
    move = price[1:] / price[:-1] - 1
    if timing == "held":
        return np.concatenate([[0.0], move])
    return np.concatenate([move, [0.0]])


def score(positions: np.ndarray, df: pd.DataFrame, timing: str, cost_bps: float = 0.0) -> Score:
    pnl = positions * day_returns(df, timing)
    if cost_bps:
        pnl = pnl - np.abs(np.diff(positions, prepend=0.0)) * cost_bps / 1e4
    curve = np.cumprod(np.maximum(1 + pnl, 0))
    sd = pnl.std()
    return Score(float(curve[-1] - 1), float(pnl.mean() / sd * np.sqrt(252)) if sd else 0.0, curve)


def as_known(df: pd.DataFrame, day: int, timing: str) -> pd.DataFrame:
    """The table as it looked when day `day`'s position had to be chosen."""
    seen = df.iloc[: day + 1].copy()
    if timing == "signal" or day == 0:
        return seen
    # The day itself hasn't happened yet: fill its row with the last known price.
    last = float(df["close"].iloc[day - 1])
    if timing == "open":
        last = float(df["open"].iloc[day])
    for col in seen.columns:
        if col in ("open", "high", "low", "close"):
            value = last
        else:
            value = seen[col].iloc[day - 1]
        seen.iloc[day, seen.columns.get_loc(col)] = value
    return seen


def replay(
    strategy: Callable,
    df: pd.DataFrame,
    timing: str = "held",
    max_seconds: float = 60.0,
) -> np.ndarray | None:
    """Positions the strategy would really have taken. None if it would take too long."""
    df = df.copy()
    for col in df.select_dtypes("integer").columns:
        df[col] = df[col].astype(float)

    def position(day: int) -> float:
        try:
            return run(strategy, as_known(df, day, timing))[-1]
        except StrategyError:
            return 0.0  # not enough history yet

    def too_slow() -> bool:
        return (time.monotonic() - start) / 40 * len(df) > max_seconds

    start = time.monotonic()
    if getattr(strategy, "is_program", False):
        # Other programs run in their own process, so several days can be replayed at once.
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            out = list(pool.map(position, range(40)))
            if too_slow():
                return None
            out += pool.map(position, range(40, len(df)))
    else:  # no threads, so this also runs in a browser
        out = [position(day) for day in range(40)]
        if too_slow():
            return None
        out += [position(day) for day in range(40, len(df))]
    return np.array(out)
