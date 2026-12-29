#!/bin/sh
# Copy the checker into the website. tests/test_web.py fails if the copies are out of date.
cd "$(dirname "$0")/.." || exit 1
mkdir -p web/py/backtest_checker
cp src/backtest_checker/*.py web/py/backtest_checker/
