"""Draw the README chart from the missing_shift example."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backtest_checker import check, random_prices
from backtest_checker.cli import load_strategy
from backtest_checker.replay import replay, score

here = Path(__file__).parent
df = random_prices()
strategy = load_strategy(str(here.parent / "examples" / "missing_shift.py"), None)
fake = score(check(strategy, df, explain=False).positions, df, "held")
real = score(replay(strategy, df), df, "held")

fig, ax = plt.subplots(figsize=(8, 4), dpi=160)
lines = ((fake, "#b8bcc4", "as backtested"), (real, "#2563eb", "replayed day by day"))
for s, color, name in lines:
    ax.plot(df.index, s.curve * 100 - 100, color=color, lw=2)
    ax.annotate(f"{name}\n{s.total:+.0%}", (df.index[-1], s.curve[-1] * 100 - 100),
                xytext=(8, 0), textcoords="offset points", va="center", fontsize=10,
                color="#5b616e" if color == "#b8bcc4" else color)
ax.axhline(0, color="#d5d8de", lw=0.8, zorder=0)
ax.set_title("Same strategy, same random prices", loc="left", fontsize=12)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(df.index[0], df.index[-1])
fig.subplots_adjust(right=0.79, left=0.08, bottom=0.09, top=0.9)
fig.savefig(here / "chart.png")
