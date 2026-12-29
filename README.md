# Backtest Checker

Finds trading strategies that accidentally use future prices, and shows which line of code to fix.

A backtest replays a strategy on old prices. If the code uses a price before that day had happened, the results look great and mean nothing. One missing `.shift(1)` is enough. Here is a simple strategy with that mistake, run on random prices that nobody could predict:

![The backtest shows +196%. The same strategy replayed day by day loses 15%.](docs/chart.png)

## Try it

```bash
git clone https://github.com/krrishapatel/Backtest-Checker
cd Backtest-Checker
pip install -e .
backtest-checker examples/missing_shift.py
```

```
LEAK  examples/missing_shift.py uses future data

  Sees      the same day's prices, before they were known
  Proof     changing prices after 2021-03-11 moved the 2021-03-12 position from 1 to 0

  Line 4   above = df["close"] > average
  Why       uses the day's own prices to choose the position held during that day
  Fix       add .shift(1) so today's position comes from yesterday's data

                              return   Sharpe
  As backtested              +195.9%     3.01
  Replayed day by day         -14.8%    -0.37
```

## Check your own strategy

Write a function called `strategy` that takes a table of daily prices and returns one position per day. 1 is long, 0 is flat, -1 is short.

```python
def strategy(df):
    fast = df["close"].rolling(10).mean()
    slow = df["close"].rolling(50).mean()
    return (fast > slow).astype(int).shift(1)
```

```bash
backtest-checker my_strategy.py --prices prices.csv
```

The CSV needs a date column and a close column. Open, high, low, volume and any other number columns are used if they are there. Without `--prices` it uses random prices.

Tell it when your strategy trades, because that decides what counts as the future:

| `--timing` | When the position is chosen | What it can know |
|---|---|---|
| `held` (default) | before the day starts | everything up to yesterday |
| `open` | at the open | yesterday, plus today's open |
| `signal` | at the close, for the next day | everything up to today |

`--json` prints results for scripts. The exit code is 0 for clean, 1 for a leak and 2 if it couldn't be checked, so it works in CI. It runs your strategy's code, so only check files you trust.

### Java, C++ and other languages

Pass a `.java` or `.cpp` file and it gets compiled for you. Any other program works too, as long as you can run it. It reads the prices as CSV from standard input and prints one position per day.

```bash
backtest-checker examples/MissingShift.java examples/clean.cpp
```

You get the same check, proof and replay. Naming the exact line works for Python. Java takes a moment to start, so its replay needs `--max-seconds 300`.

From Python:

```python
from backtest_checker import check, load_csv

result = check(strategy, load_csv("prices.csv"), timing="held")
assert not result.leaked, result.cause
```

## In the browser

**[krrishapatel.github.io/Backtest-Checker](https://krrishapatel.github.io/Backtest-Checker/)** is the same checker as a page (the code is in `web/`): paste a strategy, see the verdict, the line and the charts. Python runs inside the page, so there is no server and your code and prices stay on your computer unless you use the assistant. To run it yourself:

```bash
python3 -m http.server 8000 --directory web
```

Strategies run in a sandboxed frame that can't read the page or its storage, and can only download Python and its packages. Each check starts with a new copy of Python. Code written to fool the checker can still fake its own result, but not the next one's.

The page has an assistant that writes a trading idea as code, checks it and repairs it. It uses your own AI key. Two agents share the work: one talks to you and runs the checks, the other only writes code. The verdict always comes from the checker.

Other sites' assistants can ask it to check a strategy too, using the [agentic web spec](https://github.com/cognizant-ai-labs/agentic-web). The network is `strategy_desk` and the shared tool is `check_strategy`. The page in `web/runtime` that runs the agents comes from that project (Apache 2.0).

## How it works

1. **Change the future.** Run the strategy, then pick a day and rewrite every price after it. Prices jump, crash, wander or stop moving. Run it again. If a position from before that day changed, the strategy used the future. This repeats for up to 23 days across the history, including days next to a trade, where decisions are easiest to tip.
2. **Find the line.** Run both versions while recording every variable after every line. Start from the positions that changed and follow the variables back to the first line where an old value moved.
3. **Replay honestly.** Run the strategy once per day with only the data known that day. This shows what it would really have earned.

It tests what the code does, so it works on loops, helper functions, pandas, NumPy and scikit-learn models.

## Results

**Planted mistakes.** `tests/planted.py` has 32 strategies with one known mistake each and 18 clean ones, including walk-forward models and train/test splits. I ran each on three price histories.

| | |
|---|---|
| Mistakes caught | 96 of 96 |
| Exact line named | 96 of 96 |
| False alarms on clean strategies | 0 of 54 |

**AI-written strategies.** I asked two models for the same 50 strategies, from moving averages to neural networks, using [one prompt](study/prompt.txt) that says when each position is held. Sonnet wrote all 50 in one session and Llama wrote them one at a time. Llama's code ran on pandas 2, which it was written for.

| | Claude Sonnet | Llama 3.2 (3B, on my laptop) |
|---|---|---|
| Crashed or never traded | 0 | 31 |
| Used future data | **0 of 50** | **17 of 19** |

Llama's most common mistake, 13 of the 17, was using a day's own prices to choose that day's position. Its weekly trend strategy showed a Sharpe ratio of 7.1 on random prices. Replayed day by day, it was -1.3.

**Strategies people share on GitHub.** I ran 139 strategies from 7 public repos, and 121 of them traded enough to judge. Freqtrade keeps four strategies in a folder labelled as using future data, as a puzzle for readers. The checker flagged all four and pointed at the cause each time. It also found a new one in a repo with over 11,000 stars.

**Indicator libraries.** I checked 523 indicators from 5 libraries and found bugs in three of them. A common one: `iloc[i - 2]` on the second row means row -1, which Python reads as the last day in the file.

[Scripts and every result](study/public)

```bash
python tests/scoreboard.py          # planted mistakes
python study/run.py claude_sonnet   # AI-written strategies
python study/run_slow.py claude_sonnet 11 17 22 23 29 46 49 50   # the ones that need more history
```

## What it covers

It checks one stock or asset at a time, with one row per day. A clean result means none of the rewritten futures moved a past position. It is strong evidence, and it covers future data only: a clean strategy can still be overfit or lose money.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT, except `web/runtime`, which has its own.
