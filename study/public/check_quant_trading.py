"""Check the daily strategies in je-suis-tm/quant-trading. Run it in a sandbox.

Usage: python check_quant_trading.py path/to/quant-trading
The files are scripts that download prices and draw charts, so this loads only their functions.
"""

import ast
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from backtest_checker import check, random_prices

NAMES = ["Open", "High", "Low", "Close", "Volume"]


def load(path, **settings):
    tree = ast.parse(path.read_text())
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    space = {"np": np, "pd": pd, "copy": __import__("copy"), **settings}
    exec(compile(tree, str(path), "exec"), space)
    return space


def table(df, numbered=False):
    out = df.set_axis(NAMES, axis=1)
    out["Adj Close"] = out["Close"]
    return out.reset_index(drop=True) if numbered else out.rename_axis("Date")


def strategies(repo):
    f = load(repo / "MACD Oscillator backtest.py", ma1=12, ma2=26)
    yield "MACD Oscillator", lambda d, f=f: f["signal_generation"](table(d), f["macd"])["positions"]
    g = load(repo / "Awesome Oscillator backtest.py")
    yield "Awesome Oscillator", lambda d: g["awesome_signal_generation"](
        table(d), g["awesome_ma"])["cumsum"].to_numpy()
    h = load(repo / "Heikin-Ashi backtest.py")
    yield "Heikin-Ashi", lambda d: h["signal_generation"](
        table(d), h["heikin_ashi"], 3)["signals"].to_numpy()
    p = load(repo / "Parabolic SAR backtest.py")
    yield "Parabolic SAR", lambda d: p["signal_generation"](
        table(d, True), p["parabolic_sar"])["positions"].to_numpy()
    r = load(repo / "RSI Pattern Recognition backtest.py")
    yield "RSI", lambda d: np.concatenate(
        [np.zeros(14), r["signal_generation"](table(d, True), r["rsi"])["positions"]])
    b = load(repo / "Bollinger Bands Pattern Recognition backtest.py")
    yield "Bollinger Bands", lambda d: b["signal_generation"](
        d.rename(columns={"close": "price"}).reset_index(drop=True),
        b["bollinger_bands"])["signals"].to_numpy()
    s = load(repo / "Shooting Star backtest.py")

    def shooting_star(d):
        # The exit loop reads up to 7 rows past the end of the file, so look at entries only.
        t = s["shooting_star"](table(d, True), 0.2, 0.5)
        return -t[[f"condition{i}" for i in range(1, 9)]].prod(axis=1).to_numpy()
    yield "Shooting Star", shooting_star


def trending(rows, seed):
    """Rising prices with long upper wicks, which the Shooting Star pattern needs."""
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.004, 0.01, rows)))
    open_ = close * np.exp(rng.normal(-0.004, 0.006, rows))
    high = np.maximum(open_, close) * np.exp(rng.exponential(0.01, rows))
    low = np.minimum(open_, close) * np.exp(-rng.exponential(0.0005, rows))
    index = pd.bdate_range("2021-01-04", periods=rows, name="date")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close,
                         "volume": 1e6}, index=index)


def main(repo):
    warnings.simplefilter("ignore")
    pd.options.mode.chained_assignment = None
    for seed in (1, 2, 3):
        prices = random_prices(500 if seed < 3 else 700, seed=seed, vol=0.02)
        for name, strategy in strategies(Path(repo)):
            if name == "Shooting Star":
                prices = trending(3000, seed)
            r = check(strategy, prices, timing="signal", explain=False, max_seconds=60)
            print(json.dumps({"name": name, "seed": seed, "verdict": r.verdict, "runs": r.runs,
                              "signals": int(np.count_nonzero(r.positions))
                              if r.positions is not None else 0, "days_ahead": r.reach,
                              "whole_file": r.whole_file, "message": r.message[:120]}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
