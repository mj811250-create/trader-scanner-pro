"""Pure technical indicators; no network access or external dependencies."""
from __future__ import annotations
from decimal import Decimal
from typing import Sequence


def sma(values: Sequence[Decimal], period: int) -> Decimal:
    if period <= 0 or len(values) < period:
        raise ValueError("period must be positive and enough values must be supplied")
    return sum(values[-period:], Decimal("0")) / Decimal(period)


def ema(values: Sequence[Decimal], period: int) -> Decimal:
    if period <= 0 or len(values) < period:
        raise ValueError("period must be positive and enough values must be supplied")
    alpha = Decimal("2") / Decimal(period + 1)
    result = sum(values[:period], Decimal("0")) / Decimal(period)
    for value in values[period:]:
        result = (value * alpha) + (result * (Decimal("1") - alpha))
    return result


def rsi(values: Sequence[Decimal], period: int = 14) -> Decimal:
    if period <= 0 or len(values) < period + 1:
        raise ValueError("RSI requires at least period + 1 values")
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(change, Decimal("0")) for change in changes]
    losses = [max(-change, Decimal("0")) for change in changes]
    avg_gain = sum(gains[:period], Decimal("0")) / Decimal(period)
    avg_loss = sum(losses[:period], Decimal("0")) / Decimal(period)
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = ((avg_gain * (period - 1)) + gain) / Decimal(period)
        avg_loss = ((avg_loss * (period - 1)) + loss) / Decimal(period)
    if avg_loss == 0:
        return Decimal("100") if avg_gain > 0 else Decimal("50")
    rs = avg_gain / avg_loss
    return Decimal("100") - (Decimal("100") / (Decimal("1") + rs))
