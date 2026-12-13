"""Read-only Binance Spot public market-data adapter.

This adapter uses Binance's documented market-data-only REST host. It never
requests account data, signs requests, or submits orders.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from trader_scanner.models import Candle, MarketSnapshot


class MarketDataError(RuntimeError):
    """Raised when a market-data provider cannot return valid data."""


class BinanceSpotProvider:
    """Fetch public Spot klines and normalize them to provider-neutral candles."""

    name = "binance_spot_public"

    def __init__(
        self,
        *,
        base_url: str = "https://data-api.binance.vision",
        timeout: float = 10.0,
        opener: Callable = urlopen,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._opener = opener

    def fetch_klines(
        self, symbol: str, interval: str = "1h", limit: int = 200
    ) -> MarketSnapshot:
        """Fetch up to 1000 candles. The latest candle may still be open."""
        normalized_symbol = symbol.strip().upper()
        if not normalized_symbol or not normalized_symbol.isalnum():
            raise ValueError("symbol must contain only letters and digits")
        if interval not in {
            "1s", "1m", "3m", "5m", "15m", "30m", "1h", "2h",
            "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M",
        }:
            raise ValueError("unsupported Binance Spot kline interval")
        if isinstance(limit, bool) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")

        query = urlencode({"symbol": normalized_symbol, "interval": interval, "limit": limit})
        request = Request(
            f"{self.base_url}/api/v3/klines?{query}",
            headers={"Accept": "application/json", "User-Agent": "TraderScannerPro/0.2"},
            method="GET",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    raise MarketDataError(f"Binance returned HTTP {status}")
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise MarketDataError(f"Binance HTTP error: {exc.code}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise MarketDataError(f"Binance request failed: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise MarketDataError("Binance returned invalid JSON") from exc

        if not isinstance(payload, list):
            raise MarketDataError("Unexpected Binance kline response")
        fetched_at = datetime.now(timezone.utc)
        now_ms = int(fetched_at.timestamp() * 1000)
        candles: list[Candle] = []
        try:
            for row in payload:
                if not isinstance(row, list) or len(row) < 7:
                    raise ValueError("malformed kline row")
                open_ms, open_, high, low, close, volume, close_ms = row[:7]
                candles.append(
                    Candle(
                        symbol=normalized_symbol,
                        timestamp=datetime.fromtimestamp(int(open_ms) / 1000, tz=timezone.utc),
                        timeframe=interval,
                        open=Decimal(str(open_)),
                        high=Decimal(str(high)),
                        low=Decimal(str(low)),
                        close=Decimal(str(close)),
                        volume=Decimal(str(volume)),
                        is_closed=int(close_ms) < now_ms,
                    )
                )
        except (ValueError, TypeError, InvalidOperation, OverflowError) as exc:
            raise MarketDataError(f"Invalid kline data: {exc}") from exc

        if any(a.timestamp >= b.timestamp for a, b in zip(candles, candles[1:])):
            raise MarketDataError("Kline timestamps must be strictly increasing")

        # Conservative label: REST snapshots are not certified as exchange-grade
        # real-time feeds for every deployment or downstream use.
        return MarketSnapshot(
            provider=self.name,
            fetched_at=fetched_at,
            candles=tuple(candles),
            delayed=True,
        )
