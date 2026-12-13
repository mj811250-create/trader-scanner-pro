"""Read-only market-data provider adapters."""

from .binance_spot import BinanceSpotProvider, MarketDataError

__all__ = ["BinanceSpotProvider", "MarketDataError"]
