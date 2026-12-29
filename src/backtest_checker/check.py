"""The check: change the future, rerun the strategy, and see if the past moved."""

from __future__ import annotations

import random
import time
import warnings
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .data import rewrite_future

TIMINGS = {
    "held": "position held during the day, chosen before the day starts",
    "open": "position chosen at the open, once the open price is known",
    "signal": "position chosen at the close, earning the next day's return",
}
FUTURES = ("up", "down", "walk", "flat")

Strategy = Callable[[pd.DataFrame], object]


class StrategyError(Exception):
    """The strategy crashed or returned something that is not one position per day."""


@dataclass
class Leak:
    cut: int  # last row the strategy was allowed to know
    kind: str  # which rewritten future exposed it
    row: int  # a protected row whose position moved
    before: float
    after: float


@dataclass
class Result:
    verdict: str  # LEAK, CLEAN, UNFINISHED, IDLE, UNSTABLE, ERROR
    timing: str
    runs: int = 0
    leaks: list[Leak] = field(default_factory=list)
    reach: int | None = None  # how many days ahead it sees
    whole_file: bool = False
    same_day: bool = False  # only the day's own prices leak, nothing later
    length_dependent: bool = False
    message: str = ""
    positions: np.ndarray | None = None
    cause: object | None = None  # blame.Cause

    @property
    def leaked(self) -> bool:
        return self.verdict == "LEAK"


def as_positions(out: object, df: pd.DataFrame) -> np.ndarray:
    """Turn whatever the strategy returned into one float per row. Missing means flat."""
    if isinstance(out, pd.DataFrame):
        lower = {str(c).lower(): c for c in out.columns}
        for name in ("position", "positions", "signal", "signals"):
            if name in lower:
                out = out[lower[name]]
                break
        else:
            if out.shape[1] != 1:
                raise StrategyError("returned a table without a 'position' column")
            out = out.iloc[:, 0]
    if isinstance(out, pd.Series):
        if not out.index.equals(df.index):
            if out.index.isin(df.index).all() and out.index.is_unique:
                out = out.reindex(df.index)
            elif len(out) != len(df):
                raise StrategyError(f"returned {len(out)} positions for {len(df)} days")
        arr = pd.to_numeric(out, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
    elif out is None:
        raise StrategyError("returned nothing")
    else:
        try:
            arr = np.asarray(out, dtype=float)
        except (TypeError, ValueError) as e:
            raise StrategyError(f"returned {type(out).__name__}, not positions") from e
        if arr.ndim == 2 and arr.shape[1] == 1:
            arr = arr[:, 0]
        if arr.ndim != 1:
            raise StrategyError("returned something that is not one position per day")
        if len(arr) != len(df):
            raise StrategyError(f"returned {len(arr)} positions for {len(df)} days")
    return np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)


def run(strategy: Strategy, df: pd.DataFrame) -> np.ndarray:
    """One clean run: own copy of the data, same random seed every time."""
    random.seed(0)
    np.random.seed(0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            out = strategy(df.copy())
        except Exception as e:
            raise StrategyError(f"{type(e).__name__}: {e}") from e
    return as_positions(out, df)


def protected(cut: int, timing: str) -> int:
    """How many leading positions must not move when rows after `cut` change."""
    return cut + 2 if timing == "held" else cut + 1


def moved(a: np.ndarray, b: np.ndarray, upto: int) -> np.ndarray:
    m = min(upto, len(a), len(b))
    return np.flatnonzero(~np.isclose(a[:m], b[:m], rtol=1e-6, atol=1e-8))


def choose_cuts(base: np.ndarray, n: int, even: int = 8, busy: int = 12) -> list[int]:
    """Evenly spaced days, plus days next to a trade, where decisions are easiest to tip."""
    lo, hi = 5, n - 3
    cuts = set(np.linspace(n // 8, hi, even).astype(int).tolist())
    cuts.update(c for c in (10, 25, 45) if c < hi)  # warm-up days, where gaps get filled
    trades = np.flatnonzero(np.diff(base)) + 1
    trades = trades[(trades > lo) & (trades < hi)]
    if len(trades):
        picks = trades[np.linspace(0, len(trades) - 1, min(busy // 2, len(trades))).astype(int)]
        for t in picks.tolist():
            cuts.update((t - 1, t))
    return sorted(cuts)


def try_futures(strategy, df, cut, timing):
    """The strategy's positions under each rewritten future. None where it crashed."""

    def attempt(kind):
        try:
            return run(strategy, rewrite_future(df, cut, kind, cut, timing))
        except StrategyError:
            return None

    if getattr(strategy, "is_program", False):  # its own process, so run all four at once
        with ThreadPoolExecutor(len(FUTURES)) as pool:
            return list(zip(FUTURES, pool.map(attempt, FUTURES), strict=True))
    return ((kind, attempt(kind)) for kind in FUTURES)


def measure_reach(strategy, df, base, leaks, timing) -> tuple[int, bool, bool, int]:
    """Leave the next h-1 days alone and change the rest. The largest h that still moves
    the past is how far ahead the strategy sees."""
    n, best, whole, runs = len(df), 1, False, 0
    for leak in leaks[:4]:
        room = n - 1 - leak.cut
        steps = [h for h in (2, 3, 5, 10, 20, 40, 80, 160, 320, 640) if h < room]
        for h in steps:
            if h <= best:
                continue
            future = rewrite_future(df, leak.cut + h - 1, leak.kind, leak.cut, "signal")
            runs += 1
            try:
                hit = len(moved(base, run(strategy, future), protected(leak.cut, timing)))
            except StrategyError:
                break
            if not hit:
                break
            best = h
        whole = whole or (len(steps) > 3 and best >= steps[-1])
    return best, whole, best == 1 and only_same_day(strategy, df, base, leaks, timing), runs


def only_same_day(strategy, df, base, leaks, timing) -> bool:
    """True when the strategy uses the day's own prices but nothing after that day."""
    if timing == "held":
        return all(leak.row == leak.cut + 1 for leak in leaks)
    if timing == "open":
        for leak in leaks[:6]:
            later = rewrite_future(df, leak.cut, leak.kind, leak.cut, "signal")
            try:
                if len(moved(base, run(strategy, later), leak.cut + 1)):
                    return False
            except StrategyError:
                continue
        return True
    return False


def check(
    strategy: Strategy,
    df: pd.DataFrame,
    timing: str = "held",
    explain: bool = True,
    max_seconds: float = 60.0,
) -> Result:
    """Check one strategy against one price history."""
    if timing not in TIMINGS:
        raise ValueError(f"timing must be one of {', '.join(TIMINGS)}")
    if len(df) < 60:
        raise ValueError("need at least 60 rows of prices")
    if timing == "open" and "open" not in df.columns:
        raise ValueError("timing 'open' needs an open column")

    start = time.monotonic()
    result = Result("CLEAN", timing)
    try:
        base = run(strategy, df)
        again = run(strategy, df)
    except StrategyError as e:
        return Result("ERROR", timing, runs=1, message=str(e))
    result.runs, result.positions = 2, base
    if len(moved(base, again, len(df))):
        result.verdict = "UNSTABLE"
        result.message = "gives different positions on the same data, so it can't be checked"
        return result

    n, crashed, done = len(df), 0, 0
    cuts = choose_cuts(base, n)
    # Spread the order so that running out of time still covers the whole history.
    order = cuts[::3] + cuts[1::3] + cuts[2::3]
    for i, cut in enumerate(order):
        if i and time.monotonic() - start > max_seconds:
            result.message = f"stopped at the time limit after {i} of {len(order)} dates"
            break
        done += 1
        for kind, alt in try_futures(strategy, df, cut, timing):
            result.runs += 1
            if alt is None:
                crashed += 1
                continue
            rows = moved(base, alt, protected(cut, timing))
            if len(rows):
                r = int(rows[0])
                result.leaks.append(Leak(cut, kind, r, float(base[r]), float(alt[r])))

    if result.leaks:
        result.verdict = "LEAK"
        result.reach, result.whole_file, result.same_day, extra = measure_reach(
            strategy, df, base, result.leaks, timing
        )
        result.runs += extra
        if explain and not getattr(strategy, "is_program", False):
            from .blame import find_cause

            result.cause = find_cause(strategy, df, result)
        return result

    if crashed == len(FUTURES) * done:
        result.verdict = "ERROR"
        result.message = "crashed on every rewritten future"
        return result
    tried = len(FUTURES) * done
    if crashed > tried / 3:  # too little of the check ran to call it clean
        result.verdict = "UNFINISHED"
        result.message = f"crashed on {crashed} of {tried} rewritten futures, too many to clear it"
        return result
    if not np.any(base):
        result.verdict = "IDLE"
        result.message = "never takes a position on these prices, so there is nothing to check"
        return result

    if done < len(order):
        result.verdict = "UNFINISHED"  # no leak so far, but too little tested to call it clean
        return result

    if crashed:
        result.message = f"crashed on {crashed} of {tried} rewritten futures, which were skipped"

    # Same past, shorter file. This is usually a train/test split, so it's a note, not a leak.
    for cut in cuts[len(cuts) // 3 :: 3]:
        result.runs += 1
        try:
            short = run(strategy, df.iloc[: cut + 1])
        except StrategyError:
            continue
        if len(moved(base, short, cut + 1)):
            result.length_dependent = True
            break
    return result
