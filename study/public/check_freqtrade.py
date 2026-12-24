"""Check one public Freqtrade strategy file. Prints one line of JSON for each strategy in it.

Usage: python check_freqtrade.py path/to/Strategy.py [rows] [seed] [volatility]
Run it in a sandbox: it executes the strategy's code.
"""

import importlib.util
import json
import logging
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from freqtrade.enums import CandleType, RunMode, TradingMode
from freqtrade.strategy import IStrategy

from backtest_checker import check, random_prices
from backtest_checker.data import rewrite_future

# Names older strategies use that newer NumPy removed.
np.lib.math, np.NAN, np.NaN = math, np.nan, np.nan
PAIR = "BTC/USDT"
CONFIG = {
    "stake_currency": "USDT", "stake_amount": 100, "max_open_trades": 3, "dry_run": True,
    "dry_run_wallet": 1000, "trading_mode": TradingMode.SPOT, "candle_type_def": CandleType.SPOT,
    "runmode": RunMode.BACKTEST, "exchange": {"name": "binance", "pair_whitelist": [PAIR]},
}


def candles(rows: int, seed: int, minutes: int, vol: float) -> pd.DataFrame:
    df = random_prices(rows, seed=seed, vol=vol).reset_index(drop=True)
    dates = pd.date_range("2024-01-01", periods=rows, freq=f"{minutes}min", tz="UTC")
    df.insert(0, "date", dates)
    return df


class Prices:
    """Stands in for Freqtrade's data provider: larger candles built from the same prices."""

    runmode = RunMode.BACKTEST

    def __init__(self, timeframe):
        self.df, self.timeframe = None, timeframe

    def get_pair_dataframe(self, pair=None, timeframe=None, candle_type=""):
        if not timeframe or timeframe == self.timeframe:
            return self.df[["date", "open", "high", "low", "close", "volume"]].copy()
        size = timeframe.replace("m", "min") if timeframe.endswith("m") else timeframe
        size = size.replace("w", "W-MON")
        bars = self.df.resample(size, on="date", label="left", closed="left")
        return bars.agg({"open": "first", "high": "max", "low": "min", "close": "last",
                         "volume": "sum"}).dropna().reset_index()

    historic_ohlcv = get_pair_dataframe

    def current_whitelist(self):
        return [PAIR]

    def market(self, pair):
        return {"base": "BTC", "quote": "USDT"}


def run_all(cls, timeframe, df):
    """The strategy's table after its indicators, entry and exit steps."""
    s = cls({**CONFIG, "timeframe": timeframe})
    s.dp = Prices(timeframe)
    s.dp.df = df.copy()
    s.ft_bot_start()
    out = s.advise_indicators(df.copy(), {"pair": PAIR})
    return s.advise_exit(s.advise_entry(out, {"pair": PAIR}), {"pair": PAIR})


def changed_columns(cls, timeframe, df):
    """Columns whose past values move when later candles change, in the order they were made."""
    real, found = run_all(cls, timeframe, df), {}
    for cut in (len(df) // 3, len(df) // 2, len(df) * 4 // 5):
        for kind in ("up", "down", "walk"):
            other = run_all(cls, timeframe, rewrite_future(df, cut, kind, cut, "signal"))
            for col in real.columns:
                if col not in other or not pd.api.types.is_numeric_dtype(real[col]):
                    continue
                a = real[col].iloc[: cut + 1].astype(float).to_numpy()
                b = pd.to_numeric(other[col], errors="coerce").iloc[: cut + 1].astype(float)
                rows = np.flatnonzero(~np.isclose(a, b.to_numpy(), rtol=1e-6, atol=1e-9,
                                                  equal_nan=True))
                if len(rows):
                    found[col] = max(found.get(col, 0), int(cut - rows[0]))
    return {c: found[c] for c in real.columns if c in found}


def as_function(cls, timeframe):
    def strategy(df):
        out = run_all(cls, timeframe, df)
        if len(out) != len(df):
            raise ValueError(f"returned {len(out)} rows for {len(df)} candles")
        total = np.zeros(len(df))  # one number per candle that changes if any signal changes
        for weight, name in ((1, "enter_long"), (2, "enter_short"), (4, "exit_long"),
                             (8, "exit_short")):
            if name in out:
                total += weight * pd.to_numeric(out[name], errors="coerce").fillna(0).to_numpy()
        return total
    return strategy


def main(path, rows=1500, seed=1, vol=0.01):
    logging.disable(logging.CRITICAL)
    file = Path(path)
    sys.path.insert(0, str(file.parent))
    try:
        spec = importlib.util.spec_from_file_location("public_strategy", file)
        module = importlib.util.module_from_spec(spec)
        sys.modules["public_strategy"] = module
        spec.loader.exec_module(module)
    except Exception as e:
        print(json.dumps({"name": file.stem, "verdict": "ERROR",
                          "message": f"doesn't load: {type(e).__name__}: {e}"[:200]}))
        return
    for name, cls in vars(module).items():
        if not (isinstance(cls, type) and issubclass(cls, IStrategy)
                and cls.__module__ == "public_strategy"):
            continue
        frame = getattr(cls, "timeframe", None) or getattr(cls, "ticker_interval", None) or "5m"
        minutes = int(frame[:-1]) * {"m": 1, "h": 60, "d": 1440, "w": 10080}[frame[-1]]
        r = check(as_function(cls, frame), candles(rows, seed, minutes, vol), timing="signal",
                  explain=False, max_seconds=100)
        row = {"name": name, "timeframe": frame, "verdict": r.verdict, "runs": r.runs,
               "message": r.message[:200], "reach": r.reach, "whole_file": r.whole_file,
               "signals": int(np.count_nonzero(r.positions)) if r.positions is not None else 0}
        if r.verdict != "ERROR":
            cols = changed_columns(cls, frame, candles(rows, seed, minutes, vol))
            row |= {"columns": dict(list(cols.items())[:12]), "columns_changed": len(cols)}
        if r.leaks:
            k = r.leaks[0]
            row["proof"] = [k.kind, k.cut, k.row, k.before, k.after]
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]) if len(a) > 2 else 1500, int(a[3]) if len(a) > 3 else 1,
         float(a[4]) if len(a) > 4 else 0.01)
