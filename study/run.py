"""Check every AI-written strategy and save what was found to results.json."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
HERE = Path(__file__).parent
SANDBOX = (
    "(version 1)(allow default)(deny network*)(deny file-write*)"
    "(allow file-write* (literal \"/dev/null\"))"
)
SEEDS = (11, 12, 13)

ONE = """
import json, sys
from backtest_checker import check, random_prices
from backtest_checker.check import moved
from backtest_checker.cli import load_strategy, as_dict
from backtest_checker.replay import replay, score
path, seed = sys.argv[1], int(sys.argv[2])
df = random_prices(500, seed=seed)
try:
    f = load_strategy(path, None)
except ValueError as e:
    print(json.dumps({"verdict": "ERROR", "message": str(e)})); sys.exit()
r = check(f, df, "held", max_seconds=120)
a = b = None
n = 0
if r.verdict in ("LEAK", "CLEAN"):
    p = replay(f, df, "held", max_seconds=60)
    if p is not None:
        a, b = score(r.positions, df, "held"), score(p, df, "held")
        n = len(moved(r.positions, p, len(df)))
d = as_dict(r, df, "", a, b, n)
print("\\n@@" + json.dumps(d))
"""


def one(job):
    file, seed = job
    cmd = [sys.executable, "-B", "-c", ONE, str(file), str(seed)]
    if sys.platform == "darwin":  # AI-written code: no network, no writing files
        cmd = ["sandbox-exec", "-p", SANDBOX, *cmd]
    base = {"model": file.parent.name, "strategy": file.stem, "seed": seed}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        text = p.stdout.split("@@")[-1].strip().replace(f"{HERE.parent}/", "")
        return base | json.loads(text)
    except subprocess.TimeoutExpired:
        return base | {"verdict": "ERROR", "message": "took too long"}
    except json.JSONDecodeError:
        return base | {"verdict": "ERROR", "message": p.stderr.strip()[-200:]}


def main():
    model = sys.argv[1]
    files = sorted((HERE / "strategies" / model).glob("*.py"))
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(one, [(f, s) for f in files for s in SEEDS]))
    (HERE / f"results_{model}.json").write_text(json.dumps(rows, indent=1) + "\n")
    for f in files:
        mine = [r for r in rows if r["strategy"] == f.stem]
        verdicts = [r["verdict"] for r in mine]
        hit = next((r for r in mine if r["verdict"] == "LEAK"), None)
        if hit:
            why = hit.get("cause") or {}
            note = f"line {why.get('line')}: {why.get('code', '')[:70]} | {why.get('why', '')}"
        else:
            note = mine[0].get("message", "")[:90]
        print(f.stem, "/".join(verdicts), note)


main()
