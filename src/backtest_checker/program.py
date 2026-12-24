"""Strategies written in Java, C++ or anything else that can read text and print numbers.

The program gets the prices as CSV on standard input and prints one position per day.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from .check import StrategyError

LANGUAGES = {".java": "Java", ".cpp": "C++", ".cc": "C++"}


def is_program(file: Path) -> bool:
    return file.suffix in LANGUAGES or (file.suffix != ".py" and os.access(file, os.X_OK))


def load_program(file: Path, max_seconds: float = 30.0):
    """Compile the file if it needs it, and wrap it as a strategy function."""
    command = compile_source(file) if file.suffix in LANGUAGES else [str(file.resolve())]

    def strategy(df: pd.DataFrame) -> list[float]:
        try:
            p = subprocess.run(command, input=df.to_csv(), capture_output=True, text=True,
                               timeout=max_seconds)
        except subprocess.TimeoutExpired as e:
            raise StrategyError(f"took longer than {max_seconds:g} seconds") from e
        if p.returncode:
            lines = p.stderr.strip().splitlines() or [f"exit code {p.returncode}"]
            raise StrategyError(lines[0])
        try:
            return [float(x) for x in p.stdout.split()]
        except ValueError as e:
            raise StrategyError(f"printed something that is not a number: {e}") from e

    strategy.is_program = True
    return strategy


def compile_source(file: Path) -> list[str]:
    build = tempfile.TemporaryDirectory(prefix="backtest-checker-")
    _builds.append(build)  # deleted when Python exits
    if file.suffix == ".java":
        tool, compiler = "javac", ["javac", "-d", build.name, str(file)]
        command = ["java", "-Xshare:auto", "-XX:TieredStopAtLevel=1", "-cp", build.name, file.stem]
    else:
        tool = os.environ.get("CXX", "c++")
        program = str(Path(build.name) / "strategy")
        compiler = [tool, "-std=c++17", "-O2", "-o", program, str(file)]
        command = [program]
    if not shutil.which(tool):
        raise ValueError(f"{file} needs {tool} installed")
    p = subprocess.run(compiler, capture_output=True, text=True)
    if p.returncode:
        raise ValueError(f"{file} doesn't compile:\n{p.stderr.strip()}")
    return command


_builds: list[tempfile.TemporaryDirectory] = []
