"""Score the checker on every planted strategy, over several price histories."""

import inspect
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).parent))
import planted

from backtest_checker import check, random_prices


def guilty_line(name):
    if name == "leaky_in_helper":
        func = planted._smooth
    else:
        func = planted.ALL[name]
    lines, start = inspect.getsourcelines(func)
    return next((start + i for i, text in enumerate(lines) if "# LEAK" in text), None)


def one(job):
    name, seed = job
    result = check(planted.ALL[name], random_prices(500, seed=seed))
    line = result.cause.line if result.cause else None
    return name, seed, result.verdict, line, result.reach, result.same_day, result.message


def main(seeds=(1, 2, 3)):
    jobs = [(n, s) for n in planted.ALL for s in seeds]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(one, jobs, chunksize=2))
    leaky = [r for r in rows if r[0].startswith("leaky")]
    clean = [r for r in rows if r[0].startswith("clean")]
    caught = [r for r in leaky if r[2] == "LEAK"]
    right = [r for r in caught if r[3] == guilty_line(r[0])]
    alarms = [r for r in clean if r[2] != "CLEAN"]
    for r in rows:
        want = guilty_line(r[0]) if r[0].startswith("leaky") else None
        if (r[0].startswith("leaky") and (r[2] != "LEAK" or r[3] != want)) or r in alarms:
            print("  look at", *r, "expected line", want)
    print(f"mistakes caught   {len(caught)}/{len(leaky)}")
    print(f"exact line named  {len(right)}/{len(caught)}")
    print(f"false alarms      {len(alarms)}/{len(clean)}")
    return len(caught) == len(leaky) and not alarms


if __name__ == "__main__":
    sys.exit(0 if main(tuple(int(a) for a in sys.argv[1:]) or (1, 2, 3)) else 1)
