"""Check every indicator in popular indicator libraries for past values that depend on the future.

Usage: python check_indicators.py ft-pandas-ta pandas-ta-classic ta finta technical
"""

import importlib
import inspect
import json
import sys
import warnings

import numpy as np
import pandas as pd

from backtest_checker import random_prices
from backtest_checker.data import rewrite_future

PRICES = {"open_": "open", "open": "open", "high": "high", "low": "low", "close": "close",
          "volume": "volume", "source": "close", "series": "close"}


def pandas_ta(module):
    ta = importlib.import_module(module)
    names = sorted({n for group in ta.Category.values() for n in group})
    for name in names:
        f = getattr(ta, name, None)
        if callable(f):
            yield name, f


def functions(*modules):
    for module in modules:
        m = importlib.import_module(module)
        for name, f in inspect.getmembers(m, inspect.isfunction):
            if not name.startswith("_") and f.__module__ == module:
                yield f"{module}.{name}", f


def finta():
    TA = importlib.import_module("finta").TA
    for name, f in inspect.getmembers(TA, callable):
        if name.isupper():
            yield name, f


LIBRARIES = {
    "ft-pandas-ta": lambda: pandas_ta("pandas_ta"),
    "pandas-ta-classic": lambda: pandas_ta("pandas_ta_classic"),
    "ta": lambda: functions("ta.trend", "ta.momentum", "ta.volatility", "ta.volume", "ta.others"),
    "technical": lambda: functions("technical.indicators.indicators", "technical.trendline",
                                   "technical.qtpylib"),
    "finta": finta,
}


def call(f, df):
    args = {}
    for name, p in inspect.signature(f).parameters.items():
        if name in ("ohlc", "ohlcv", "df", "dataframe", "bars"):
            args[name] = df.copy()
        elif name in PRICES:
            args[name] = df[PRICES[name]].copy()
        elif p.default is p.empty and p.kind == p.POSITIONAL_OR_KEYWORD:
            raise TypeError(f"needs {name}")
    first, *rest = args  # some libraries insist on the first one by position
    out = f(args[first], **{k: args[k] for k in rest})
    parts = out if isinstance(out, tuple) else (out,)
    columns = {}
    for i, part in enumerate(parts):
        if isinstance(part, pd.Series):
            columns[str(part.name or i)] = part
        elif isinstance(part, pd.DataFrame):
            columns.update({str(c): part[c] for c in part})
    return columns


def past(values, df, cut):
    values = values[values.index.isin(df.index[: cut + 1])]
    return pd.to_numeric(values, errors="coerce").to_numpy(dtype=float, na_value=np.nan)


def check(f, df):
    real, bad = call(f, df), {}
    if not real:
        raise TypeError("returned nothing")
    for cut in (120, 300, 450):
        for kind in ("up", "down", "walk"):
            other = call(f, rewrite_future(df, cut, kind, cut, "signal"))
            for col in real.keys() & other.keys():
                a, b = past(real[col], df, cut), past(other[col], df, cut)
                if len(a) != len(b):
                    continue
                size = np.nanstd(a) or 1.0
                rows = np.flatnonzero(~np.isclose(a, b, rtol=1e-6, atol=1e-6 * size,
                                                  equal_nan=True))
                if len(rows):
                    hit = bad.setdefault(col, {"first_row": len(df), "last_row": 0,
                                               "furthest_back": 0})
                    hit["first_row"] = min(hit["first_row"], int(rows[0]))
                    hit["last_row"] = max(hit["last_row"], int(rows[-1]))
                    hit["furthest_back"] = max(hit["furthest_back"], int(cut - rows[0]))
    return bad


def main(names):
    warnings.simplefilter("ignore")
    df = random_prices(600, seed=1).reset_index(drop=True)
    for library in names:
        for name, f in LIBRARIES[library]():
            row = {"library": library, "indicator": name}
            try:
                bad = check(f, df)
                row |= {"verdict": "LEAK" if bad else "CLEAN", "columns": bad}
            except Exception as e:
                row |= {"verdict": "SKIPPED", "message": f"{type(e).__name__}: {e}"[:120]}
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
