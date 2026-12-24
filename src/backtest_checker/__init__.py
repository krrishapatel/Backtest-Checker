"""Finds trading strategies that use future data, and the line that does it."""

from .check import Leak, Result, StrategyError, check
from .data import load_csv, random_prices

__all__ = ["Leak", "Result", "StrategyError", "check", "load_csv", "random_prices"]
