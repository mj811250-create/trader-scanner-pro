import json
import unittest
from datetime import datetime, timezone, timedelta

from trader_scanner.providers.alphavantage import AlphaVantageDailyProvider
from trader_scanner.providers.binance_spot import MarketDataError


class FakeResponse:
    status = 200
    def __init__(self, payload): self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.payload


class AlphaVantageTests(unittest.TestCase):
    def test_requires_key(self):
        with self.assertRaises(MarketDataError):
            AlphaVantageDailyProvider(api_key="")

    def test_normalizes_daily_bars(self):
        series = {}
        start = datetime(2026, 1, 1)
        for i in range(55):
            day = (start + timedelta(days=i)).strftime("%Y-%m-%d")
            series[day] = {"1. open":"100","2. high":str(200+i),"3. low":"99",
                           "4. close":str(100+i),"5. volume":"1234"}
        provider = AlphaVantageDailyProvider(api_key="test-key",
            opener=lambda *a, **k: FakeResponse({"Time Series (Daily)":series}))
        snap = provider.fetch_daily("aapl", 50)
        self.assertEqual(snap.provider, "alphavantage_daily_eod")
        self.assertEqual(len(snap.candles), 50)
        self.assertEqual(snap.candles[-1].symbol, "AAPL")
        self.assertTrue(all(c.is_closed for c in snap.candles))
        self.assertEqual(snap.candles[-1].timeframe, "1d")

    def test_surfaces_quota_message(self):
        provider = AlphaVantageDailyProvider(api_key="test-key",
            opener=lambda *a, **k: FakeResponse({"Note":"API call frequency exceeded"}))
        with self.assertRaisesRegex(MarketDataError, "frequency"):
            provider.fetch_daily("AAPL", 50)


if __name__ == "__main__":
    unittest.main()
