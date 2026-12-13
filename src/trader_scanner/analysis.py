"""Deterministic technical snapshot analysis; signals are observations, not advice."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Sequence

from .indicators import ema, rsi
from .models import Candle, MarketSnapshot


@dataclass(frozen=True, slots=True)
class TechnicalAnalysis:
    symbol: str
    timeframe: str
    provider: str
    fetched_at: str
    last_candle_at: str
    close: Decimal
    ema20: Decimal
    ema50: Decimal
    rsi14: Decimal
    trend: str
    momentum: str
    score: int
    observation: str
    candles_used: int
    delayed: bool

    def to_dict(self) -> dict:
        result = asdict(self)
        for key, value in result.items():
            if isinstance(value, Decimal):
                result[key] = str(value)
        return result


def analyze_snapshot(snapshot: MarketSnapshot) -> TechnicalAnalysis:
    """Analyze completed candles only; require 50 observations for EMA50."""
    closed = [c for c in snapshot.candles if c.is_closed]
    if len(closed) < 50:
        raise ValueError("at least 50 completed candles are required")
    last = closed[-1]
    if any(c.symbol != last.symbol or c.timeframe != last.timeframe for c in closed):
        raise ValueError("snapshot must contain one symbol and timeframe")
    closes = [c.close for c in closed]
    e20, e50 = ema(closes, 20), ema(closes, 50)
    momentum_value = rsi(closes, 14)
    bullish_points = int(last.close > e20) + int(e20 > e50) + int(momentum_value >= 55)
    bearish_points = int(last.close < e20) + int(e20 < e50) + int(momentum_value <= 45)
    score = bullish_points - bearish_points
    trend = "bullish" if e20 > e50 else "bearish" if e20 < e50 else "flat"
    momentum = "strong" if momentum_value >= 60 else "weak" if momentum_value <= 40 else "neutral"
    if score >= 2:
        observation = "bullish_setup"
    elif score <= -2:
        observation = "bearish_setup"
    else:
        observation = "mixed"
    return TechnicalAnalysis(
        symbol=last.symbol,
        timeframe=last.timeframe,
        provider=snapshot.provider,
        fetched_at=snapshot.fetched_at.isoformat(),
        last_candle_at=last.timestamp.isoformat(),
        close=last.close,
        ema20=e20,
        ema50=e50,
        rsi14=momentum_value,
        trend=trend,
        momentum=momentum,
        score=score,
        observation=observation,
        candles_used=len(closed),
        delayed=snapshot.delayed,
    )
