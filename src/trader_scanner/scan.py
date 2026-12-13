"""Watchlist scanning orchestration with isolated per-symbol failures."""
from __future__ import annotations

from dataclasses import dataclass
from .analysis import TechnicalAnalysis, analyze_snapshot
from .providers.binance_spot import BinanceSpotProvider, MarketDataError


@dataclass(frozen=True, slots=True)
class ScanFailure:
    symbol: str
    error: str


@dataclass(frozen=True, slots=True)
class ScanReport:
    results: tuple[TechnicalAnalysis, ...]
    failures: tuple[ScanFailure, ...]


def scan_crypto(
    symbols: tuple[str, ...] = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT"),
    *,
    interval: str = "1h",
    limit: int = 250,
    provider: BinanceSpotProvider | None = None,
) -> ScanReport:
    """Scan symbols sequentially to keep request behavior conservative."""
    if not symbols:
        raise ValueError("at least one symbol is required")
    source = provider or BinanceSpotProvider()
    results: list[TechnicalAnalysis] = []
    failures: list[ScanFailure] = []
    for symbol in symbols:
        try:
            snapshot = source.fetch_klines(symbol, interval=interval, limit=limit)
            results.append(analyze_snapshot(snapshot))
        except (ValueError, MarketDataError) as exc:
            failures.append(ScanFailure(symbol=symbol, error=str(exc)))
    results.sort(key=lambda item: (item.score, item.symbol), reverse=True)
    return ScanReport(tuple(results), tuple(failures))


def scan_equities(
    symbols: tuple[str, ...] = ("AAPL", "MSFT", "NVDA", "AMZN", "GOOGL"),
    *,
    provider=None,
) -> ScanReport:
    """Scan daily equity candles using Alpha Vantage's free EOD endpoint."""
    from .providers.alphavantage import AlphaVantageDailyProvider
    if not symbols:
        raise ValueError("at least one symbol is required")
    try:
        source = provider or AlphaVantageDailyProvider()
    except MarketDataError as exc:
        return ScanReport((), tuple(ScanFailure(symbol, str(exc)) for symbol in symbols))
    results: list[TechnicalAnalysis] = []
    failures: list[ScanFailure] = []
    for symbol in symbols:
        try:
            snapshot = source.fetch_daily(symbol, limit=100)
            results.append(analyze_snapshot(snapshot))
        except (ValueError, MarketDataError) as exc:
            failures.append(ScanFailure(symbol=symbol, error=str(exc)))
    results.sort(key=lambda item: (item.score, item.symbol), reverse=True)
    return ScanReport(tuple(results), tuple(failures))
