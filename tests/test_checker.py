import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
import planted
import pytest
from scoreboard import guilty_line

from backtest_checker import check, load_csv, random_prices
from backtest_checker.cli import load_strategy
from backtest_checker.data import rewrite_future
from backtest_checker.replay import as_known, day_returns, replay, score

ROOT = Path(__file__).parent.parent
PRICES = random_prices(300, seed=1)


@pytest.mark.parametrize("name", [n for n in planted.ALL if n.startswith("leaky")])
def test_mistake_is_caught_at_the_right_line(name):
    result = check(planted.ALL[name], PRICES)
    assert result.verdict == "LEAK"
    assert result.cause.line == guilty_line(name), result.cause


@pytest.mark.parametrize("name", [n for n in planted.ALL if n.startswith("clean")])
def test_clean_strategy_passes(name):
    assert check(planted.ALL[name], PRICES).verdict == "CLEAN"


@pytest.mark.parametrize("timing", ["held", "open", "signal"])
@pytest.mark.parametrize("kind", ["up", "down", "walk"])
def test_rewriting_the_future_leaves_the_past_alone(timing, kind):
    new = rewrite_future(PRICES, 100, kind, 0, timing)
    last = 100 if timing == "open" else 101
    pd.testing.assert_frame_equal(new.iloc[:last], PRICES.iloc[:last])
    assert (new["close"].iloc[101:] != PRICES["close"].iloc[101:]).all()
    assert new["open"].iloc[100] == PRICES["open"].iloc[100]
    assert (new["high"] >= new[["open", "close"]].max(axis=1) - 1e-9).all()
    assert (new["low"] <= new[["open", "close"]].min(axis=1) + 1e-9).all()


def same_day(df):
    return (df["close"] > df["close"].shift(1)).astype(int)


def test_timing_decides_what_counts_as_the_future():
    assert check(same_day, PRICES, "signal").verdict == "CLEAN"
    assert check(same_day, PRICES, "held").same_day
    assert check(same_day, PRICES, "open").same_day


def test_todays_open_is_allowed_only_at_the_open():
    def gap(df):
        return (df["open"] > df["close"].shift(1)).astype(int)

    assert check(gap, PRICES, "open").verdict == "CLEAN"
    assert check(gap, PRICES, "held").verdict == "LEAK"


def test_reports_how_far_ahead_it_sees():
    def peek(df, days):
        return np.sign(df["close"].shift(-days) - df["close"]).fillna(0)

    near = check(lambda df: peek(df, 1), PRICES, "signal")
    far = check(lambda df: peek(df, 20), PRICES, "signal")
    assert near.reach == 1 and not near.whole_file
    assert far.reach >= 10 and not far.whole_file
    assert check(planted.leaky_whole_file_max, PRICES).whole_file


def test_strategies_that_cannot_be_judged():
    assert check(lambda df: np.zeros(len(df)), PRICES).verdict == "IDLE"
    assert check(lambda df: [1, 2, 3], PRICES).verdict == "ERROR"
    assert check(lambda df: df["nope"], PRICES).verdict == "ERROR"
    fresh = np.random.default_rng()
    assert check(lambda df: fresh.random(len(df)), PRICES).verdict == "UNSTABLE"


def test_running_out_of_time_is_not_a_pass():
    result = check(planted.clean_moving_average, PRICES, max_seconds=0)
    assert result.verdict == "UNFINISHED" and "1 of" in result.message


def test_train_test_split_is_a_note_not_a_leak():
    result = check(planted.clean_train_test_split, PRICES)
    assert result.verdict == "CLEAN" and result.length_dependent


def test_input_is_never_modified():
    before = PRICES.copy()
    check(planted.leaky_negative_shift_column, PRICES)
    pd.testing.assert_frame_equal(PRICES, before)


@pytest.mark.parametrize("name", ["clean_moving_average", "clean_breakout", "clean_rsi"])
def test_replay_matches_backtest_when_clean(name):
    f = planted.ALL[name]
    np.testing.assert_allclose(replay(f, PRICES), check(f, PRICES).positions)


def test_replay_removes_the_profit_of_a_perfect_peek():
    f = planted.leaky_negative_shift
    honest = score(replay(f, PRICES), PRICES, "held")
    cheat = score(check(f, PRICES).positions, PRICES, "held")
    assert cheat.sharpe > 5 > honest.sharpe


@pytest.mark.parametrize("timing", ["held", "open", "signal"])
def test_known_table_hides_the_day_itself(timing):
    seen, real = as_known(PRICES.astype(float), 50, timing), PRICES.iloc[50]
    assert len(seen) == 51
    assert (seen["close"].iloc[-1] == real["close"]) == (timing == "signal")
    assert (seen["open"].iloc[-1] == real["open"]) == (timing != "held")


def test_day_returns_and_costs():
    df = pd.DataFrame({"open": [10.0, 20, 10], "close": [10.0, 11, 22]})
    np.testing.assert_allclose(day_returns(df, "held"), [0, 0.1, 1.0])
    np.testing.assert_allclose(day_returns(df, "signal"), [0.1, 1.0, 0])
    np.testing.assert_allclose(day_returns(df, "open"), [1.0, -0.5, 0])
    held = score(np.array([0.0, 1, 1]), df, "held", cost_bps=100)
    np.testing.assert_allclose(held.curve, [1, 1.09, 2.18])


def test_csv_loading(tmp_path):
    good = tmp_path / "p.csv"
    good.write_text("Date,Close\n2024-01-03,11\n2024-01-02,10\n")
    assert load_csv(good)["close"].tolist() == [10, 11]
    for text in ("Date,Price\n2024-01-02,1\n", "Date,Close\n2024-01-02,0\n",
                 "Date,Close\n2024-01-02,1\n2024-01-02,2\n"):
        bad = tmp_path / "bad.csv"
        bad.write_text(text)
        with pytest.raises(ValueError):
            load_csv(bad)


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "backtest_checker.cli", *args],
        capture_output=True, text=True, cwd=ROOT,
    )


def test_command_line():
    bad = cli("examples/missing_shift.py", "--no-replay")
    assert bad.returncode == 1 and "Line 4" in bad.stdout
    good = cli("examples/clean.py", "--json")
    assert good.returncode == 0
    data = json.loads(good.stdout)[0]
    assert data["verdict"] == "CLEAN" and data["backtest"] == data["replayed"]
    missing = cli("examples/nothing.py")
    assert missing.returncode == 2 and "no such file" in missing.stderr


def java_works():
    return shutil.which("javac") and not subprocess.run(
        ["javac", "-version"], capture_output=True).returncode


@pytest.mark.skipif(not java_works(), reason="needs Java")
def test_java_gives_the_same_answer_as_python():
    prices = random_prices(120)
    java = load_strategy(str(ROOT / "examples" / "MissingShift.java"), None)
    python = load_strategy(str(ROOT / "examples" / "missing_shift.py"), None)
    assert java(prices) == list(python(prices))
    result = check(java, prices)
    assert result.leaked and result.same_day


@pytest.mark.skipif(not shutil.which("c++"), reason="needs a C++ compiler")
def test_cpp_strategies(tmp_path):
    prices = random_prices(120)
    clean = load_strategy(str(ROOT / "examples" / "clean.cpp"), None)
    python = load_strategy(str(ROOT / "examples" / "missing_shift.py"), None)
    assert clean(prices)[1:] == list(python(prices))[:-1]
    assert check(clean, prices).verdict == "CLEAN"
    broken = tmp_path / "broken.cpp"
    broken.write_text("int main() { return nothing; }")
    with pytest.raises(ValueError, match="doesn't compile"):
        load_strategy(str(broken), None)


@pytest.mark.skipif(not java_works(), reason="needs Java")
def test_java_crossover():
    prices = random_prices(300)
    java = load_strategy(str(ROOT / "examples" / "Crossover.java"), None)
    close = prices["close"]
    want = (close.rolling(10).mean() > close.rolling(50).mean()).astype(int).shift(1, fill_value=0)
    assert java(prices) == list(want) and 0 < want.sum() < 300


@pytest.mark.skipif(not shutil.which("c++"), reason="needs a C++ compiler")
def test_cpp_rsi():
    prices = random_prices(500)
    cpp = load_strategy(str(ROOT / "examples" / "rsi.cpp"), None)
    move = prices["close"].diff().to_numpy()[1:]
    up, down = np.maximum(move, 0), np.maximum(-move, 0)
    gain, loss, holding, want = up[:14].mean(), down[:14].mean(), 0, [0] * 15
    for i in range(14, len(move) + 1):  # i moves are known, so choose day i + 1
        rsi = 100 - 100 / (1 + gain / loss)
        holding = 1 if rsi < 30 else 0 if rsi > 70 else holding
        if i < len(move):
            want.append(holding)
            gain, loss = (gain * 13 + up[i]) / 14, (loss * 13 + down[i]) / 14
    assert cpp(prices) == want and 0 < sum(want) < 500


def test_any_program_that_prints_positions(tmp_path):
    script = tmp_path / "strategy.sh"
    script.write_text("#!/bin/sh\ntail -n +2 | sed 's/.*/1/'\n")
    script.chmod(0o755)
    assert check(load_strategy(str(script), None), random_prices(80)).verdict == "CLEAN"
    script.write_text("#!/bin/sh\ncat > /dev/null; echo hello\n")
    result = check(load_strategy(str(script), None), random_prices(80))
    assert result.verdict == "ERROR" and "not a number" in result.message


def test_a_strategy_that_mostly_crashes_is_not_called_clean():
    def strategy(df):
        move = df["close"].pct_change()
        if move.abs().max() > 0.2:
            raise ValueError("bad tick")
        return 1 - (move.shift(-1).abs() > 0.2).astype(int)

    result = check(strategy, random_prices(300))
    assert result.verdict == "UNFINISHED"
    assert "crashed on" in result.message
