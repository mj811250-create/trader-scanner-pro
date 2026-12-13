"""Alpha Vantage free-tier daily US/global equity data adapter.

Requires ALPHAVANTAGE_API_KEY in the environment. Never logs or stores the key.
The free daily endpoint is end-of-day, not an intraday/realtime feed.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from trader_scanner.models import Candle, MarketSnapshot
from .binance_spot import MarketDataError


class AlphaVantageDailyProvider:
    name = "alphavantage_daily_eod"

    def __init__(self, *, api_key: str | None = None, timeout: float = 15.0,
                 opener: Callable = urlopen) -> None:
        self.api_key = api_key or os.environ.get("ALPHAVANTAGE_API_KEY")
        if not self.api_key:
            raise MarketDataError("Set ALPHAVANTAGE_API_KEY to enable the equities data provider")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.timeout = timeout
        self._opener = opener

    def fetch_daily(self, symbol: str, limit: int = 100) -> MarketSnapshot:
        normalized = symbol.strip().upper()
        if not normalized or len(normalized) > 20 or not all(c.isalnum() or c in ".-" for c in normalized):
            raise ValueError("invalid equity ticker")
        if isinstance(limit, bool) or not 50 <= limit <= 100:
            raise ValueError("Alpha Vantage free daily output supports 50..100 candles here")
        params = urlencode({
            "function": "TIME_SERIES_DAILY", "symbol": normalized,
            "outputsize": "compact", "apikey": self.api_key,
        })
        request = Request("https://www.alphavantage.co/query?" + params,
                          headers={"Accept": "application/json", "User-Agent": "TraderScannerPro/0.3"},
                          method="GET")
        try:
            with self._opener(request, timeout=self.timeout) as response:
                if getattr(response, "status", 200) != 200:
                    raise MarketDataError("Alpha Vantage returned a non-200 response")
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise MarketDataError(f"Alpha Vantage HTTP error: {exc.code}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise MarketDataError(f"Alpha Vantage request failed: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise MarketDataError("Alpha Vantage returned invalid JSON") from exc

        series = payload.get("Time Series (Daily)") if isinstance(payload, dict) else None
        if not isinstance(series, dict):
            # Provider quota and entitlement messages can be returned with HTTP 200.
            message = payload.get("Note") or payload.get("Information") or payload.get("Error Message") if isinstance(payload, dict) else None
            raise MarketDataError(str(message or "No daily time-series data returned"))
        candles = []
        try:
            for date_text, values in sorted(series.items())[-limit:]:
                day = datetime.strptime(date_text, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                candles.append(Candle(
                    symbol=normalized, timestamp=day, timeframe="1d",
                    open=Decimal(values["1. open"]), high=Decimal(values["2. high"]),
                    low=Decimal(values["3. low"]), close=Decimal(values["4. close"]),
                    volume=Decimal(values["5. volume"]), is_closed=True,
                ))
        except (KeyError, ValueError, TypeError, InvalidOperation) as exc:
            raise MarketDataError(f"Invalid daily equity data: {exc}") from exc
        if len(candles) < 50:
            raise MarketDataError("At least 50 daily candles are required for analysis")
        return MarketSnapshot(self.name, datetime.now(timezone.utc), tuple(candles), delayed=True)
