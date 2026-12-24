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
        self.functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        self.parent: dict[ast.AST, ast.AST] = {
            child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)
        }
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
    """First statement at which each variable's known rows differ, in execution order.

    Both maps are keyed by (function, variable, column).
    """
    rows, numbers = {}, {}
    for key, at in sorted(one.order.items(), key=lambda kv: kv[1]):
        pairs = [(one.first.get((*key, i)), two.first.get((*key, i))) for i in range(KEEP_FIRST)]
        pairs.append((one.last.get(key), two.last.get(key)))
        for a, b in pairs:
            if a is None or b is None:
                continue
            for label in a.keys() & b.keys():
                if _differs(a[label], b[label]):
                    found = numbers if label[1] == "scalar" else rows
                    found.setdefault((key[0], *label), (at, key[1]))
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


def _walk_back(src, rows, numbers, func, line, inside=()) -> list[int]:
    """Follow changed variables from `line` back to the first statement that changed one."""
    trail = [line]
    while True:
        names, labels = src.uses(trail[-1])
        for found in (rows, numbers):
            options = [
                (at, where, name)
                for (f, name, col), (at, where) in found.items()
                if f == func and name in names and where not in trail
                and (found is numbers or col is None or col in labels or col.isdigit())
            ]
            if options:
                break
        if options:
            _, where, name = max([o for o in options if o[1] < trail[-1]] or options)
            where = _inside_loop(src, where, name)
            if where not in trail:
                trail.append(where)
                continue
        fitted = _fitted_before(src, names, trail[-1])
        if fitted and fitted not in trail:
            trail.append(fitted)
        break

    # The line may only be calling a helper in the same file. Look inside it.
    names, _ = src.uses(trail[-1])
    for helper in names & src.functions.keys():
        hit = rows.get((helper, "return", None))
        if hit and helper not in (func, *inside) and hit[1] not in trail:
            trail += _walk_back(src, rows, numbers, helper, hit[1], (func, *inside))
            break
    trail[-1] = _enclosing_test(src, trail[-1])
    return trail


def _place(node: ast.AST) -> tuple[str, str | None] | None:
    """`x` is ("x", None). `df["a"]`, `df.a` and `df.loc[rows, "a"]` are ("df", "a")."""
    col = None
    while isinstance(node, (ast.Subscript, ast.Attribute)):
        if isinstance(node, ast.Subscript):
            labels = [
                n.value for n in (node.slice, *getattr(node.slice, "elts", ()))
                if isinstance(n, ast.Constant) and isinstance(n.value, str)
            ]
            chosen = [x for x in labels if x.lower().startswith(("position", "signal"))]
            col = (chosen or labels or [col])[-1]
        elif node.attr not in ("loc", "iloc", "at", "iat", "values"):
            col = col or node.attr
        node = node.value
    return (node.id, col) if isinstance(node, ast.Name) else None


def _writes(node: ast.stmt, name: str, col: str | None = None) -> bool:
    """Whether a statement assigns to `name` (or its column), writes into it, or appends to it."""
    places = []
    if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            places += [_place(t) for t in getattr(target, "elts", [target])]
    elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        f = node.value.func
        if isinstance(f, ast.Attribute) and f.attr in ("append", "extend"):
            places.append(_place(f.value))
    return any(p and p[0] == name and (not col or not p[1] or p[1] == col) for p in places)


def _reads(node: ast.stmt) -> set[tuple[str, str | None]]:
    """The variables and columns whose values a statement uses."""
    found, inner = set(), set()
    for sub in ast.walk(node):
        if isinstance(sub, (ast.Subscript, ast.Attribute)) and sub not in inner:
            place = _place(sub)
            if place:
                found.add(place)
                part = sub
                while isinstance(part, (ast.Subscript, ast.Attribute)):
                    part = part.value
                    inner.add(part)
        elif isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load) and sub not in inner:
            found.add((sub.id, None))
    return found


def _inside_loop(src: _Source, line: int, name: str) -> int:
    """A change noticed at a loop header was made by a statement in its body."""
    node = src.owner.get(line)
    if isinstance(node, (ast.For, ast.While)):
        inside = [n.lineno for n in ast.walk(node) if isinstance(n, ast.stmt) and _writes(n, name)]
        if inside:
            return max(inside)
    return line


def _enclosing_test(src: _Source, line: int) -> int:
    """`pos[i] = 1` under an `if` isn't the mistake; the test that allowed it is."""
    node = src.owner.get(line)
    value = getattr(node, "value", None)
    if value is None or isinstance(node, ast.Return):
        return line
    if isinstance(value, ast.Call) and isinstance(node, ast.Expr):
        value = value.args[0] if value.args else value
    if any(isinstance(n, (ast.Name, ast.Subscript)) for n in ast.walk(value)):
        return line
    while node in src.parent:
        node = src.parent[node]
        if isinstance(node, ast.If):
            return node.lineno
        if isinstance(node, ast.FunctionDef):
            break
    return line


DECIDES = (ast.Compare, ast.BinOp, ast.BoolOp, ast.IfExp)
DECIDING_CALLS = {"where", "select", "sign", "predict", "diff", "pct_change", "clip", "tanh"}


def _decision(src: _Source, line: int) -> int:
    """Walk back from the return to the statement that actually picks the position."""
    seen = {line}
    while True:
        node = src.owner.get(line)
        body = getattr(node, "value", None)
        parts = list(ast.walk(body)) if body is not None else []
        masks = [
            p for t in getattr(node, "targets", ()) for p in ast.walk(t)
            if isinstance(p, (ast.Compare, ast.BoolOp))
        ]
        if masks or any(
            isinstance(p, DECIDES)
            or (isinstance(p, ast.Call) and getattr(p.func, "attr", "") in DECIDING_CALLS)
            for p in parts
        ):
            return line
        reads = _reads(body) if body is not None else set()
        before = [
            n.lineno
            for n in {id(v): v for v in src.owner.values()}.values()
            if n.lineno < line and any(_writes(n, *place) for place in reads)
        ]
        inside = src.functions.values()
        home = next((f for f in inside if f.lineno <= line <= f.end_lineno), None)
        before = [b for b in before if home is None or b > home.lineno]
        if not before or max(before) in seen:
            return _enclosing_test(src, line)
        line = max(before)
        seen.add(line)
        test = _enclosing_test(src, line)
        if test != line:
            return test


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

    entry = inspect.unwrap(strategy).__name__
    ends = [k[1] for k in one.order if k[0] == entry and src.code(k[1]).startswith("return")]
    if not ends:
        return None
    end = ends[-1]
    rows, numbers = _changes(one, two)
    trail = _walk_back(src, rows, numbers, entry, end)

    if len(trail) == 1 and (entry, "return", None) not in rows:
        why, fix = SAME_DAY.get(timing, ("uses data from later days", "only use earlier rows"))
        line = _decision(src, end)
        return Cause(line, src.code(line), why, fix, [(line, src.code(line))])

    line = trail[-1]
    code = src.code(line)
    why, fix = next(
        ((why, fix) for pattern, why, fix in PATTERNS if re.search(pattern, code)),
        ("lets later rows change earlier ones", "only use rows up to each day"),
    )
    return Cause(line, code, why, fix, [(i, src.code(i)) for i in sorted(set(trail))])
