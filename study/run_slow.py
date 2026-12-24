"""Finish the strategies that need more history or more time than run.py gives them."""

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from backtest_checker import check, random_prices
from backtest_checker.cli import as_dict, load_strategy

HERE = Path(__file__).parent


def one(job):
    model, name = job
    df = random_prices(900, seed=11)
    start = time.time()
    strategy = load_strategy(str(HERE / "strategies" / model / f"{name}.py"), None)
    row = {"model": model, "strategy": name, "seed": 11, "days": 900}
    result = check(strategy, df, max_seconds=1500)
    if result.verdict == "IDLE":  # some only trade on big moves, so try wilder prices
        df = random_prices(900, seed=11, vol=0.05)
        result = check(strategy, df, max_seconds=1500)
    return row | as_dict(result, df, "", None, None) | {"seconds": round(time.time() - start)}


if __name__ == "__main__":
    model, names = sys.argv[1], sys.argv[2:]
    with ProcessPoolExecutor(4) as pool:
        rows = []
        for row in pool.map(one, [(model, n) for n in names]):
            rows.append(row)
            print(row["strategy"], row["verdict"], row["runs"], row["seconds"], row["message"],
                  flush=True)
    (HERE / f"results_{model}_slow.json").write_text(json.dumps(rows, indent=1) + "\n")
