"""The website runs a copy of the checker. These tests keep the copy and its report right."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
WEB = ROOT / "web"
sys.path.insert(0, str(WEB / "py"))

from web_check import web_check  # noqa: E402


def test_the_copy_is_up_to_date():
    for file in (ROOT / "src" / "backtest_checker").glob("*.py"):
        copy = WEB / "py" / "backtest_checker" / file.name
        assert copy.read_text() == file.read_text(), "run web/sync.sh"


def test_a_leak_comes_back_with_its_line_and_charts():
    r = json.loads(web_check((ROOT / "examples" / "missing_shift.py").read_text()))
    assert (r["verdict"], r["cause"]["line"]) == ("LEAK", 4)
    assert round(r["backtest"]["return"], 2) == 1.96
    assert round(r["replayed"]["return"], 2) == -0.15
    chart = r["proof_chart"]
    cut = chart["cut"]
    assert chart["real"][: cut + 1] == chart["rewritten"][: cut + 1]
    assert chart["real"][cut + 1 :] != chart["rewritten"][cut + 1 :]


@pytest.mark.parametrize(
    "code, words",
    [
        ("def strategy(df:\n  x", "never closed"),
        ("x = 1", "needs a function called strategy"),
        ("import nope\ndef strategy(df): return 1", "No module named 'nope'"),
        ("def strategy(df): return 1", "one position per day"),
    ],
)
def test_bad_code_gets_a_reason(code, words):
    r = json.loads(web_check(code))
    assert r["verdict"] == "ERROR"
    assert words in r["message"]
    assert "/tmp" not in r["message"]


def test_a_bad_price_file_gets_a_plain_reason():
    r = json.loads(web_check("def strategy(df): return df.close * 0 + 1", prices="hello\nworld"))
    assert r["message"] == "Your price file needs a 'close' column, found: hello"


def test_page_examples_do_what_their_place_in_the_list_says():
    text = (WEB / "examples.js").read_text()
    found = re.findall(r"(\w+): \{\s+label: .*?code: `(.*?)`", text, re.S)
    verdicts = {name: json.loads(web_check(code))["verdict"] for name, code in found}
    assert verdicts == {
        "missing_shift": "LEAK",
        "whole_file_average": "LEAK",
        "weekly_trend": "LEAK",
        "clean": "CLEAN",
    }
