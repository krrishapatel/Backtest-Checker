"""Run one check for the website and return everything the page draws, as JSON."""

import io
import itertools
import json
import math
import os
import re
import sys

import numpy as np

from backtest_checker import check, load_csv, random_prices
from backtest_checker.check import moved
from backtest_checker.cli import ahead, as_dict, day, load_strategy
from backtest_checker.data import rewrite_future
from backtest_checker.replay import replay, score

FILES = itertools.count()  # a new file name each time, so Python never reuses an old version
AROUND = 30  # days drawn on each side of the change
MAX_ROWS = 3000


def _clean(value):
    """JSON has no NaN or infinity."""
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [_clean(v) for v in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return round(float(value), 6) if math.isfinite(value) else None
    return value


def _proof_chart(result, df):
    """The real prices next to the rewritten ones, around the day the future changed."""
    leak = result.leaks[0]
    fake = rewrite_future(df, leak.cut, leak.kind, leak.cut, result.timing)
    lo, hi = max(0, min(leak.cut, leak.row) - AROUND), min(len(df), leak.cut + AROUND)
    return {
        "dates": [day(df, i) for i in range(lo, hi)],
        "real": df["close"].iloc[lo:hi].to_numpy(),
        "rewritten": fake["close"].iloc[lo:hi].to_numpy(),
        "cut": leak.cut - lo,
        "row": leak.row - lo,
    }


def web_check(code, timing="held", prices=None, seconds=20.0, early=None):
    """`early` gets the verdict as soon as it is known. The replay can take much longer."""
    try:
        return _web_check(code, timing, prices, seconds, early)
    except (SystemExit, KeyboardInterrupt):
        return json.dumps({"verdict": "ERROR", "message": "This code quit while it was running."})


def _web_check(code, timing, prices, seconds, early):
    try:
        df = load_csv(io.StringIO(prices)) if prices else random_prices()
        if len(df) > MAX_ROWS:
            raise ValueError(f"this page checks up to {MAX_ROWS} days, and that file has {len(df)}")
        path = f"/tmp/strategy_{next(FILES)}.py"
        with open(path, "w") as f:
            f.write(code)
        try:
            strategy = load_strategy(path, None)
        except ValueError as e:
            text = str(e).replace(path, "This code").replace(", or pass --function", "")
            text = text.replace(f"{os.path.basename(path)}, ", "")
            raise ValueError(text) from e
        finally:
            sys.path[:] = [p for p in sys.path if p != "/tmp"]
        result = check(strategy, df, timing, max_seconds=seconds)
        os.remove(path)
    except (ValueError, KeyError, TypeError, SyntaxError) as e:
        text = re.sub(r"<_io\.StringIO object at \w+>", "Your price file", str(e))
        return json.dumps({"verdict": "ERROR", "message": text[:400]})

    if early and result.verdict in ("LEAK", "CLEAN"):
        early(json.dumps(_clean(_report(result, df, prices))))
    backtest = honest = None
    differ = 0
    if result.verdict in ("LEAK", "CLEAN"):
        positions = replay(strategy, df, timing, seconds)
        if positions is None:
            result.message = result.message or "the day-by-day replay would take too long here"
        else:
            backtest = score(result.positions, df, timing)
            honest = score(positions, df, timing)
            differ = len(moved(result.positions, positions, len(df)))
    return json.dumps(_clean(_report(result, df, prices, backtest, honest, differ)))


def _report(result, df, prices, backtest=None, honest=None, differ=0):
    data = as_dict(result, df, "", backtest, honest, differ)
    del data["file"]
    data["days"] = len(df)
    data["own_prices"] = bool(prices)
    data["message"] = data["message"][:400]
    if result.leaked:
        data["sees"] = ahead(result)
        data["proof_chart"] = _proof_chart(result, df)
    if backtest and honest:
        step = max(1, len(df) // 300)
        keep = sorted({*range(0, len(df), step), len(df) - 1})
        data["curves"] = {
            "dates": [day(df, i) for i in keep],
            "backtest": backtest.curve[keep] - 1,
            "replayed": honest.curve[keep] - 1,
        }
    return data
