# Trader Scanner Pro

A free, read-only market scanner. The current runnable MVP scans Binance Spot crypto markets; US equities are not yet connected because a suitable no-cost data source with acceptable usage rights and reliability has not been approved.

## Quick start

Requires Python 3.11+ and internet access for live scans. No third-party runtime packages or API keys are required.

```bash
PYTHONPATH=src python -m trader_scanner
PYTHONPATH=src python -m trader_scanner --symbols BTCUSDT,ETHUSDT,SOLUSDT --interval 4h
PYTHONPATH=src python -m trader_scanner --format json --output scan.json
PYTHONPATH=src python -m trader_scanner --format csv --output scan.csv
PYTHONPATH=src python -m trader_scanner.webapp  # local dashboard at http://127.0.0.1:8765
```

The default watchlist is BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT and BNBUSDT. Supported intervals include 1m through 1w (see CLI help). Requests are sequential to reduce unnecessary load.

## Analysis
- EMA20 and EMA50 trend structure.
- RSI14 momentum context.
- Transparent score and labels: `bullish_setup`, `bearish_setup`, or `mixed`.
- Open/incomplete candles are excluded from calculations.
- Each result includes provider and UTC timestamps.
- Failed symbols are reported separately; a failed request is never converted to a zero price.

These labels are technical observations, not trade instructions, predictions, or guarantees.

## Data source
Uses Binance's documented public Spot market-data-only REST host and the public `GET /api/v3/klines` endpoint. No account data, API keys, signatures, private endpoints, or order endpoints are used. Snapshots are conservatively marked as not certified real-time; always verify freshness and availability for your use case.

See [Binance adapter notes](docs/BINANCE_MARKET_DATA.md) and [user guide](docs/USER_GUIDE.md).

## Safety boundary
- No broker connection or live order execution.
- No secrets or credentials are needed or stored.
- No automated trading, leverage, or account access.
- Risk sizing utilities are calculations only and are not personalized investment recommendations.
- TradingView is a chart-viewing destination only; its pages/data are not scraped or used as machine inputs.
- Historical simulation, news ingestion, push alerts, UI hosting, and the equities adapter remain future phases.

## Test offline
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
All unit tests use fixtures/mocks and do not contact live exchanges.

## Repository structure
- `src/trader_scanner/providers/`: market data adapters
- `src/trader_scanner/analysis.py`: technical snapshot analysis
- `src/trader_scanner/scan.py`: watchlist orchestration
- `src/trader_scanner/cli.py`: terminal interface
- `tests/`: offline deterministic tests
- `docs/`: integration and operating notes
