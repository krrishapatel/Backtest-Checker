"""Finds trading strategies that accidentally use future prices.

Shows which line of code to fix.
"""

from .check import Leak, Result, StrategyError, check
from .data import load_csv, random_prices

__all__ = ["Leak", "Result", "StrategyError", "check", "load_csv", "random_prices"]
