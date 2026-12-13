# Running Trader Scanner Pro

## What this release does
A read-only, command-line cryptocurrency scanner using Binance Spot's public market-data endpoint. It downloads OHLCV candles, ignores the still-open candle, calculates EMA20, EMA50 and RSI14, and emits a transparent technical observation for each symbol.

## Requirements
- Python 3.11+
- No third-party Python packages
- Internet access for live market scans

## Run
From the repository root:

```bash
PYTHONPATH=src python -m trader_scanner
PYTHONPATH=src python -m trader_scanner --symbols BTCUSDT,ETHUSDT,SOLUSDT --interval 4h
PYTHONPATH=src python -m trader_scanner --format json --output scan.json
PYTHONPATH=src python -m trader_scanner --format csv --output scan.csv
```

The scanner is sequential and deliberately conservative. The default watchlist is BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT and BNBUSDT. Invalid/unavailable symbols are reported separately without hiding successful results.

## Interpretation
- EMA20 above EMA50: bullish trend structure; below: bearish; equal: flat.
- RSI14 >= 60: strong momentum label; RSI14 <= 40: weak momentum label.
- Score combines price-vs-EMA20, EMA20-vs-EMA50, and RSI threshold observations.
- bullish_setup / bearish_setup / mixed are technical classifications, not trade instructions or predictions.
- Every result includes provider and UTC timestamps. Data is conservatively labelled delayed/not certified real-time.

## Safety
No exchange keys, account endpoints, balances, broker connections, order placement, or automatic trading. Never interpret this scanner as a guarantee. Verify exchange symbol availability and data quality independently. Backtests and paper trading are not enabled as live execution.

## Tests
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
Tests use deterministic fixtures and mocked providers; they do not call the network.
