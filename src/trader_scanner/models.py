"""Validated, provider-neutral market data models."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum


class AssetClass(str, Enum):
    EQUITY = "equity"
    CRYPTO = "crypto"


@dataclass(frozen=True, slots=True)
class Candle:
    symbol: str
    timestamp: datetime
    timeframe: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    is_closed: bool = True

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("symbol must not be empty")
        if self.timestamp.tzinfo is None:
            raise ValueError("timestamp must be timezone-aware")
        if not self.timeframe.strip():
            raise ValueError("timeframe must not be empty")
        values = (self.open, self.high, self.low, self.close, self.volume)
        if any(v < 0 for v in values):
            raise ValueError("OHLCV values must be non-negative")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be >= open, close, and low")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be <= open, close, and high")


@dataclass(frozen=True, slots=True)
class MarketSnapshot:
    provider: str
    fetched_at: datetime
    candles: tuple[Candle, ...]
    delayed: bool = True

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError("provider must be identified")
        if self.fetched_at.tzinfo is None:
            raise ValueError("fetched_at must be timezone-aware")
        if self.fetched_at > datetime.now(timezone.utc):
            raise ValueError("fetched_at cannot be in the future")
