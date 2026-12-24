# Public code

The checker, run on trading code people share on GitHub.

- `check_freqtrade.py` checks a [Freqtrade](https://github.com/freqtrade/freqtrade) strategy file. Larger candles are built from the same prices, and every entry and exit signal is compared.
- `check_quant_trading.py` checks the daily strategies in [je-suis-tm/quant-trading](https://github.com/je-suis-tm/quant-trading).
- `check_indicators.py` checks every indicator in five libraries.
- `results_strategies.json` and `results_indicators.json` hold every result, with the repo and commit.

Prices are random, and strategies that rarely traded were tested again on calmer and wilder ones. Everything ran in a sandbox with no network and no write access.

Verdicts: `LEAK` uses future data, `CLEAN` doesn't, `IDLE` never traded on these prices, `ERROR` doesn't run on current libraries. An indicator marked `LEAK` can be meant that way: Ichimoku's Chikou line is today's price drawn 26 days back, for charts.
