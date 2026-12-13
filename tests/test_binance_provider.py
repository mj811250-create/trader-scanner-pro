import json
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

from trader_scanner.providers.binance_spot import BinanceSpotProvider, MarketDataError


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def row(open_ms, close_ms, close="101"):
    return [open_ms, "100", "105", "99", close, "12.5", close_ms,
            "0", 10, "0", "0", "0"]


class BinanceSpotProviderTests(unittest.TestCase):
    def test_normalizes_data_and_marks_closed_candle(self):
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        payload = [row(now_ms - 120000, now_ms - 60001)]
        provider = BinanceSpotProvider(opener=lambda *a, **k: FakeResponse(payload))
        snapshot = provider.fetch_klines("btcusdt", "1m", 1)
        self.assertEqual(snapshot.provider, "binance_spot_public")
        self.assertEqual(snapshot.candles[0].symbol, "BTCUSDT")
        self.assertTrue(snapshot.candles[0].is_closed)
        self.assertEqual(str(snapshot.candles[0].close), "101")
        self.assertTrue(snapshot.delayed)

    def test_marks_current_candle_open(self):
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        payload = [row(now_ms - 1000, now_ms + 59000)]
        provider = BinanceSpotProvider(opener=lambda *a, **k: FakeResponse(payload))
        snapshot = provider.fetch_klines("BTCUSDT", "1m", 1)
        self.assertFalse(snapshot.candles[0].is_closed)

    def test_rejects_invalid_inputs(self):
        provider = BinanceSpotProvider(opener=lambda *a, **k: FakeResponse([]))
        for args in [("", "1m", 1), ("BTC/USDT", "1m", 1), ("BTCUSDT", "2w", 1), ("BTCUSDT", "1m", 1001)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                provider.fetch_klines(*args)

    def test_rejects_malformed_payload(self):
        provider = BinanceSpotProvider(opener=lambda *a, **k: FakeResponse({"error": "bad"}))
        with self.assertRaises(MarketDataError):
            provider.fetch_klines("BTCUSDT", "1m", 1)

    def test_rejects_out_of_order_rows(self):
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        payload = [row(now_ms - 60000, now_ms - 1), row(now_ms - 120000, now_ms - 60001)]
        provider = BinanceSpotProvider(opener=lambda *a, **k: FakeResponse(payload))
        with self.assertRaises(MarketDataError):
            provider.fetch_klines("BTCUSDT", "1m", 2)


if __name__ == "__main__":
    unittest.main()
