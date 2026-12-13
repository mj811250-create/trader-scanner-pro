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


## Local dashboard

Start from the repository root:

```bash
PYTHONPATH=src python -m trader_scanner.webapp
```

Open `http://127.0.0.1:8765` in a browser on the same device. The responsive dashboard exposes a local JSON scan endpoint at `/api/scan`. It binds to localhost by default and has no login because it is intended for local use only. Do not expose it directly to the public internet. If you deliberately bind to a LAN interface, do so only on a trusted private network and understand that the endpoint is unauthenticated.

The dashboard does not store user data or run scans in the background. Click Scan market to request a new scan.


## US equities data (optional)

The equities adapter uses Alpha Vantage's official `TIME_SERIES_DAILY` endpoint. It is daily end-of-day data, not intraday or real-time data. The free API tier is limited to 25 requests per day, so a five-symbol scan can consume five requests. Create a free API key with Alpha Vantage and set it as an environment variable named `ALPHAVANTAGE_API_KEY`; do not paste it into source files or chat.

Examples:

```bash
export ALPHAVANTAGE_API_KEY="your-key"
PYTHONPATH=src python -m trader_scanner --market equities
PYTHONPATH=src python -m trader_scanner --market equities --symbols AAPL,MSFT --format json
```

Alpha Vantage's free daily endpoint returns the latest 100 data points in compact mode. The adapter therefore requires at least 50 completed daily bars and marks the feed as delayed/not certified real-time. The free tier is suitable for personal testing; verify current provider terms and quotas before wider or commercial use.
