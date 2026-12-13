"""Minimal closed-candle scanner primitives."""
from dataclasses import dataclass
from decimal import Decimal
from collections.abc import Sequence
from .models import Candle
from .indicators import sma


@dataclass(frozen=True, slots=True)
class ScanSignal:
    symbol: str
    timeframe: str
    close: Decimal
    moving_average: Decimal
    direction: str
    candle_timestamp: str


def scan_sma_cross(candles: Sequence[Candle], period: int = 20) -> ScanSignal | None:
    """Return a simple above/below-SMA observation using completed candles only."""
    closed = [c for c in candles if c.is_closed]
    if len(closed) < period:
        return None
    last = closed[-1]
    if any(c.symbol != last.symbol or c.timeframe != last.timeframe for c in closed[-period:]):
        raise ValueError("candles must share symbol and timeframe")
    average = sma([c.close for c in closed], period)
    direction = "above_sma" if last.close > average else "below_sma" if last.close < average else "at_sma"
    return ScanSignal(last.symbol, last.timeframe, last.close, average, direction, last.timestamp.isoformat())
