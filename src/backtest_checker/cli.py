"""Command line: backtest-checker strategy.py --prices prices.csv"""

from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import sys
from pathlib import Path

from .check import TIMINGS, Result, check, moved
from .data import load_csv, random_prices
from .program import is_program, load_program
from .replay import replay, score

EXIT = {"CLEAN": 0, "LEAK": 1}


def load_strategy(path: str, name: str | None):
    file = Path(path)
    if not file.is_file():
        raise ValueError(f"no such file: {path}")
    if is_program(file):
        return load_program(file)
    spec = importlib.util.spec_from_file_location("user_strategy", file)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(file.parent.resolve()))
    try:
        spec.loader.exec_module(module)
    except Exception as e:
        raise ValueError(f"{path} doesn't load: {type(e).__name__}: {e}") from e
    if name:
        if not callable(getattr(module, name, None)):
            raise ValueError(f"{path} has no function called {name}")
        return getattr(module, name)
    if callable(getattr(module, "strategy", None)):
        return module.strategy
    own = [
        f for n, f in inspect.getmembers(module, inspect.isfunction)
        if f.__module__ == "user_strategy" and not n.startswith("_")
    ]
    if len(own) == 1:
        return own[0]
    raise ValueError(f"{path} needs a function called strategy, or pass --function")


def day(df, row: int) -> str:
    label = df.index[row]
    return label.strftime("%Y-%m-%d") if hasattr(label, "strftime") else f"row {label}"


def ahead(result: Result) -> str:
    if result.same_day:
        return "the same day's prices, before they were known"
    if result.whole_file:
        return "the whole file, right to the end"
    return "1 day ahead" if result.reach == 1 else f"at least {result.reach} days ahead"


def describe(result: Result, df, path: str, backtest, honest, differ: int = 0) -> str:
    out = []
    if result.leaked:
        leak = result.leaks[0]
        when = day(df, leak.cut) + (" open" if result.timing == "open" else "")
        out += [f"LEAK  {path} uses future data", "", f"  Sees      {ahead(result)}"]
        out.append(
            f"  Proof     changing prices after {when} "
            f"moved the {day(df, leak.row)} position from {leak.before:g} to {leak.after:g}"
        )
        if result.cause:
            c = result.cause
            out += ["", f"  Line {c.line}   {c.code}"]
            out += [f"  Why       {c.why}", f"  Fix       {c.fix}"]
    elif result.verdict == "CLEAN":
        out.append(f"CLEAN  {path}: no future data found in {result.runs} runs")
        if result.length_dependent:
            out += ["", "  Note      past positions depend on how long the file is. That's normal",
                    "            for a train/test split and worth a look otherwise."]
    else:
        out.append(f"{result.verdict}  {path} {result.message}")
    if result.message and result.verdict in ("CLEAN", "LEAK"):
        out += ["", f"  Note      {result.message}"]
    if result.verdict == "CLEAN" and not result.length_dependent and differ:
        out += ["", f"  Note      the replay below took a different position on {differ} days,",
                "            so check how the strategy treats its newest row"]
    if backtest and honest:
        out += [
            "",
            f"  {'':<22}{'return':>12}{'Sharpe':>9}",
            f"  {'As backtested':<22}{backtest.total:>+12.1%}{backtest.sharpe:>9.2f}",
            f"  {'Replayed day by day':<22}{honest.total:>+12.1%}{honest.sharpe:>9.2f}",
        ]
    return "\n".join(out)


def as_dict(result: Result, df, path, backtest, honest, differ: int = 0) -> dict:
    data = {
        "file": path,
        "verdict": result.verdict,
        "timing": result.timing,
        "runs": result.runs,
        "message": result.message,
        "same_day": result.same_day,
        "days_ahead": result.reach,
        "whole_file": result.whole_file,
        "depends_on_file_length": result.length_dependent,
    }
    if result.cause:
        c = result.cause
        data["cause"] = {"line": c.line, "code": c.code, "why": c.why, "fix": c.fix}
    if result.leaks:
        k = result.leaks[0]
        data["proof"] = {"prices_changed_after": day(df, k.cut),
                         "position_date": day(df, k.row), "before": k.before, "after": k.after}
    if backtest and honest:
        data["backtest"] = {"return": backtest.total, "sharpe": backtest.sharpe}
        data["days_replay_differs"] = differ
        data["replayed"] = {"return": honest.total, "sharpe": honest.sharpe}
    return data


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="backtest-checker",
        description="Finds trading strategies that accidentally use future prices, "
        "and shows which line of code to fix.",
        epilog="Runs the strategy's code, so only check files you trust. "
        "Exit code: 0 clean, 1 leak, 2 couldn't check.",
    )
    p.add_argument("strategies", nargs="+", metavar="strategy",
                   help="a .py, .java or .cpp file, or any program that reads prices as CSV "
                   "and prints one position per day")
    p.add_argument("--prices", help="CSV with date and close columns (default: random prices)")
    p.add_argument("--timing", choices=TIMINGS, default="held",
                   help="; ".join(f"{k}: {v}" for k, v in TIMINGS.items()))
    p.add_argument("--function", help="name of the strategy function (default: strategy)")
    p.add_argument("--no-replay", action="store_true", help="skip the day-by-day replay")
    p.add_argument("--max-seconds", type=float, default=60.0,
                   help="time limit for the check, and again for the replay (default: 60)")
    p.add_argument("--cost", type=float, default=0.0, help="trading cost in basis points")
    p.add_argument("--json", action="store_true", help="print results as JSON")
    args = p.parse_args(argv)

    try:
        df = load_csv(args.prices) if args.prices else random_prices()
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    code, report = 0, []
    for path in args.strategies:
        try:
            strategy = load_strategy(path, args.function)
            result = check(strategy, df, args.timing, max_seconds=args.max_seconds)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            code = 2
            continue
        backtest = honest = None
        differ = 0
        if not args.no_replay and result.verdict in ("LEAK", "CLEAN"):
            positions = replay(strategy, df, args.timing, args.max_seconds)
            if positions is None:
                result.message = result.message or (
                    "replay skipped, it needs longer: try --max-seconds 300")
            else:
                backtest = score(result.positions, df, args.timing, args.cost)
                honest = score(positions, df, args.timing, args.cost)
                differ = len(moved(result.positions, positions, len(df)))
        if args.json:
            report.append(as_dict(result, df, path, backtest, honest, differ))
        else:
            print(describe(result, df, path, backtest, honest, differ), end="\n\n")
        code = max(code, EXIT.get(result.verdict, 2))
    if args.json:
        print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
