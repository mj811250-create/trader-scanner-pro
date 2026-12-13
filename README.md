# Trader Scanner Pro

A free, read-only market-scanning foundation for US equities and crypto. This starter release focuses on deterministic calculations, explicit data provenance, asset-aware risk sizing, and offline tests.

## Safety boundary
- No live order execution, broker integration, or trading credentials.
- No API keys or secrets belong in source control.
- Data providers may return delayed, incomplete, or rate-limited data. Always display provider, timestamp, and timeframe in a live UI.
- Signals are observations, not predictions or investment recommendations.
- Equity and crypto risk settings must remain separate and explicit.

## Requirements
- Python 3.11+
- Runtime dependencies: Python standard library only

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Current capabilities
- Normalized OHLCV candles with validation.
- Simple moving average, exponential moving average, and RSI calculations.
- Closed-candle-only scan signal generation.
- Position sizing with asset-class-specific risk caps and explicit stop distance.
- Paper portfolio ledger only; no exchange or broker connectivity.

## Project status
This is a safe starter core. Live market-data adapters, news ingestion, alerts, UI, and imported third-party skills are not enabled. They require separate provider review and tests.
