"""Find the line that lets the future in.

Run the strategy twice, on the real prices and on a rewritten future, and record every variable
after every statement. The first place an old row differs is where the future got in. From the
returned positions we then walk back through the variables each line uses.
"""

from __future__ import annotations

import ast
import inspect
import random
import re
import sys
import textwrap
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .data import rewrite_future

KEEP_FIRST = 2  # snapshots kept per statement, plus the latest one


@dataclass
class Cause:
    line: int
    code: str
    why: str
    fix: str
    trail: list[tuple[int, str]] = field(default_factory=list)


# Checked in order against the source of the line that let the future in.
PATTERNS = [
    (r"shift\(\s*(periods\s*=\s*)?-", "shifts later rows back onto earlier days",
     "use a positive shift, or keep this column out of the decision"),
    (r"(pct_change|diff)\(\s*(periods\s*=\s*)?-", "measures a change that hasn't happened yet",
     "use a positive number of periods"),
    (r"center\s*=\s*True", "uses a centered window, so half of it is in the future",
     "remove center=True"),
    (r"bfill|backfill|limit_direction\s*=\s*['\"]b", "fills gaps with later values",
     "use ffill, or leave the gap empty"),
    (r"\.interpolate\(", "fills gaps using the next known value", "use ffill"),
    (r"\[\s*::\s*-1\s*\]", "works through the data backwards", "work forwards in time"),
    (r"fit_transform|\.fit\(|polyfit|lstsq", "fits on rows that come after the decision",
     "fit only on rows before each decision, and refit as you go"),
    (r"filtfilt|savgol|find_peaks|argrel|np\.gradient|convolve|fft",
     "uses a filter that looks at both sides of each day", "use a filter that only looks back"),
    (r"q?cut\(|\.rank\(|quantile\(|percentile\(|median\(|mean\(|std\(|var\(|max\(|min\(|sum\(",
     "takes a statistic over the whole file, including later days",
     "use rolling() or expanding() so each day only sees the past"),
    (r"resample\(|groupby\(", "groups days together, so early days get the group's later values",
     "shift the grouped values by one group before using them"),
    (r"iloc\[\s*[A-Za-z_]\w*\s*\+|\[\s*[A-Za-z_]\w*\s*\+\s*\w+\s*\]|\+\s*\d+\s*\]",
     "reads a later row by position", "only read rows up to the current one"),
    (r"iloc\[\s*-", "reads the last row of the file", "only read rows up to the current one"),
]
SAME_DAY = {
    "held": ("uses the day's own prices to choose the position held during that day",
             "add .shift(1) so today's position comes from yesterday's data"),
    "open": ("uses the day's high, low, close or volume, which aren't known at the open",
             "use yesterday's values, and only today's open"),
}


class _Source:
    """The strategy's file, split into statements."""

    def __init__(self, func):
        func = inspect.unwrap(func)
        self.file = func.__code__.co_filename
        try:
            lines, _ = inspect.findsource(func)
            text = "".join(lines)
            tree = ast.parse(textwrap.dedent(text))
        except (OSError, TypeError, SyntaxError) as e:
            raise LookupError("source not available") from e
        self.lines = text.splitlines()
        self.owner: dict[int, ast.stmt] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.stmt):
                last = node.end_lineno
                body = getattr(node, "body", None)
                if isinstance(body, list) and body:
                    last = max(node.lineno, body[0].lineno - 1)
                for i in range(node.lineno, last + 1):
                    held = self.owner.get(i)
                    if held is None or node.lineno >= held.lineno:
                        self.owner[i] = node

    def start(self, line: int) -> int:
        node = self.owner.get(line)
        return node.lineno if node else line

    def code(self, line: int) -> str:
        node = self.owner.get(line)
        last = line
        if node is not None:
            body = getattr(node, "body", None)
            last = body[0].lineno - 1 if isinstance(body, list) and body else node.end_lineno
        part = self.lines[line - 1 : max(line, last)]
        return " ".join(re.sub(r"\s+", " ", p.strip()) for p in part)

    def uses(self, line: int) -> tuple[set[str], set[str]]:
        """Names a statement reads, and column labels it mentions."""
        node = self.owner.get(line)
        names, labels = set(), set()
        if node is None:
            return names, labels
        roots = [node]
        if isinstance(getattr(node, "body", None), list):
            roots = [
                getattr(node, a) for a in ("test", "iter", "items") if hasattr(node, a)
            ]
            roots = [r for r in roots if isinstance(r, ast.AST)]
        for root in roots:
            for sub in ast.walk(root):
                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                    names.add(sub.id)
                elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    labels.add(sub.value)
                elif isinstance(sub, ast.Attribute):
                    labels.add(sub.attr)
        return names, labels


def _parts(name, value, n):
    """Break a variable into comparable columns of row-dated values."""
    if isinstance(value, pd.DataFrame):
        if len(value) and value.shape[1] <= 60:
            for i, col in enumerate(value.columns):
                yield (name, str(col)), value.iloc[:, i]
    elif isinstance(value, pd.Series):
        if len(value):
            yield (name, None), value
    elif isinstance(value, np.ndarray):
        if value.ndim == 1 and len(value) == n:
            yield (name, None), value
        elif value.ndim == 2 and len(value) == n and value.shape[1] <= 60:
            for i in range(value.shape[1]):
                yield (name, str(i)), value[:, i]
    elif isinstance(value, list) and len(value) <= n and value:
        if isinstance(value[0], (int, float, np.number)):
            yield (name, None), value
    elif isinstance(value, (int, float, np.number)) and not isinstance(value, bool):
        yield (name, "scalar"), value


class _Recorder:
    def __init__(self, src: _Source, index, known: int, n: int):
        self.src, self.index, self.known, self.n = src, index, known, n
        self.cut_label = index[known - 1]
        self.first: dict = {}
        self.last: dict = {}
        self.count: dict = {}
        self.order: dict = {}

    def freeze(self, value):
        """Keep only rows dated within what the strategy was allowed to know."""
        if isinstance(value, pd.Series):
            if type(value.index) is type(self.index):
                try:
                    value = value[value.index <= self.cut_label]
                except TypeError:
                    return None
            elif len(value) == self.n:
                value = value.iloc[: self.known]
            else:
                return None
            if isinstance(value.dtype, pd.CategoricalDtype):
                value = value.cat.codes
            arr = pd.to_numeric(value, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
            return arr.copy()
        if isinstance(value, (np.ndarray, list)):
            try:
                return np.array(value[: self.known], dtype=float)
            except (TypeError, ValueError):
                return None
        return float(value)

    def note(self, func, line, local):
        key = (func, line)
        seen = self.count.get(key, 0)
        self.count[key] = seen + 1
        self.order.setdefault(key, len(self.order))
        snap = {}
        for name, value in local.items():
            try:
                for label, part in _parts(name, value, self.n):
                    snap[label] = self.freeze(part)
            except Exception:  # an odd object must not break the strategy
                continue
        if seen < KEEP_FIRST:
            self.first[(*key, seen)] = snap
        else:
            self.last[key] = snap

    def trace(self, frame, event, arg):
        if frame.f_code.co_filename != self.src.file:
            return None
        func, prev = frame.f_code.co_name, [None]
        if func.startswith("<") and func != "<lambda>":
            return None

        def local(frame, event, arg):
            line = self.src.start(frame.f_lineno)
            if prev[0] is not None and (line != prev[0] or event == "return"):
                self.note(func, prev[0], frame.f_locals)
            if event == "return" and arg is not None:
                self.note(func, line, {**frame.f_locals, "return": arg})
            prev[0] = line
            return local

        return local


def _record(strategy, df, src, known) -> _Recorder:
    rec = _Recorder(src, df.index, known, len(df))
    random.seed(0)
    np.random.seed(0)
    old = sys.gettrace()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sys.settrace(rec.trace)
        try:
            strategy(df.copy())
        finally:
            sys.settrace(old)
    return rec


def _differs(a, b) -> bool:
    if a is None or b is None:
        return False
    a, b = np.atleast_1d(a), np.atleast_1d(b)
    if a.shape != b.shape:
        return False
    return not np.allclose(a, b, rtol=1e-6, atol=1e-8, equal_nan=True)


def _changes(one: _Recorder, two: _Recorder):
    """First statement at which each variable's known rows differ, in execution order."""
    rows, numbers = {}, {}
    for key, at in sorted(one.order.items(), key=lambda kv: kv[1]):
        pairs = [
            (one.first.get((*key, i)), two.first.get((*key, i))) for i in range(KEEP_FIRST)
        ]
        pairs.append((one.last.get(key), two.last.get(key)))
        for a, b in pairs:
            if a is None or b is None:
                continue
            for label in a.keys() & b.keys():
                if _differs(a[label], b[label]):
                    (numbers if label[1] == "scalar" else rows).setdefault(label, (at, key[1]))
    return rows, numbers


def _fitted_before(src: _Source, names: set[str], line: int) -> int | None:
    """If the line uses a fitted model, the line that fitted it."""
    for i in range(line, 0, -1):
        if src.start(i) != i:
            continue
        code = src.code(i)
        for name in names:
            if re.search(rf"\b{re.escape(name)}\b[^=]*\.fit(_transform)?\(", code) or re.search(
                rf"\b{re.escape(name)}\b.*=.*(\.fit\(|polyfit|lstsq)", code
            ):
                return i
    return None


def _walk_back(src, rows, numbers, line) -> list[int]:
    trail = [line]
    while True:
        names, labels = src.uses(trail[-1])
        options = []
        for (name, col), (at, where) in rows.items():
            if name in names and (col is None or col in labels or col.isdigit()):
                if where not in trail:
                    options.append((at, where))
        if not options:
            for (name, _), (at, where) in numbers.items():
                if name in names and where not in trail:
                    options.append((at, where))
        if not options:
            fitted = _fitted_before(src, names, trail[-1])
            if fitted and fitted not in trail:
                trail.append(fitted)
            return trail
        earlier = [o for o in options if o[1] < trail[-1]] or options
        trail.append(max(earlier)[1])


def find_cause(strategy, df: pd.DataFrame, result) -> Cause | None:
    """Best guess at the line that let the future in, or None if the source can't be read."""
    try:
        src = _Source(strategy)
    except LookupError:
        return None
    timing = result.timing
    # A leak that moves older rows says more than one that only moves the newest.
    leak = max(result.leaks, key=lambda x: (x.cut - x.row, x.cut))
    known = leak.cut if timing == "open" else leak.cut + 1
    if known < 1:
        return None
    try:
        one = _record(strategy, df, src, known)
        two = _record(
            strategy, rewrite_future(df, leak.cut, leak.kind, leak.cut, timing), src, known
        )
    except Exception:
        return None

    rows, numbers = _changes(one, two)
    entry = inspect.unwrap(strategy).__name__
    outputs = [k[1] for k in one.order if k[0] == entry and "return" in src.code(k[1])]
    if not outputs:
        return None
    end = outputs[-1]

    if result.same_day or not rows:
        why, fix = SAME_DAY.get(timing, ("uses data from later days", "only use earlier rows"))
        names, _ = src.uses(end)
        line = _last_assignment(src, names, end)
        return Cause(line, src.code(line), why, fix)

    trail = _walk_back(src, rows, numbers, end)
    line = trail[-1]
    code = src.code(line)
    for pattern, why, fix in PATTERNS:
        if re.search(pattern, code):
            break
    else:
        why, fix = "lets later rows change earlier ones", "only use rows up to each day"
    return Cause(line, code, why, fix, [(i, src.code(i)) for i in sorted(set(trail))])


def _last_assignment(src: _Source, names: set[str], end: int) -> int:
    """For a missing shift, point at the line that builds the returned positions."""
    if re.search(r"[(\[]", src.code(end).replace("return", "", 1)):
        code = src.code(end)
        if not re.fullmatch(r"return \w+(\[['\"]\w+['\"]\]|\.\w+\(.*\))*", code):
            return end
    for i in range(end - 1, 0, -1):
        node = src.owner.get(i)
        if node is None or node.lineno != i:
            continue
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Name) and sub.id in names:
                        return i
        elif isinstance(node, ast.FunctionDef):
            break
    return end
