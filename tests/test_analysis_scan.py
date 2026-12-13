import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D

from trader_scanner.analysis import analyze_snapshot
from trader_scanner.models import Candle, MarketSnapshot
from trader_scanner.scan import scan_crypto


def snapshot_for(closes, *, open_last=False):
    now = datetime.now(timezone.utc)
    candles = []
    for i, value in enumerate(closes):
        price = D(value)
        candles.append(Candle(
            symbol="BTCUSDT", timestamp=now - timedelta(hours=len(closes)-i),
            timeframe="1h", open=price, high=price, low=price, close=price,
            volume=D("10"), is_closed=not (open_last and i == len(closes)-1)))
    return MarketSnapshot("test-fixture", now, tuple(candles), delayed=True)


class AnalysisTests(unittest.TestCase):
    def test_analysis_uses_completed_candles_only(self):
        values = [str(100 + i) for i in range(51)]
        snapshot = snapshot_for(values, open_last=True)
        result = analyze_snapshot(snapshot)
        self.assertEqual(result.candles_used, 50)
        self.assertEqual(result.close, D("149"))
        self.assertEqual(result.observation, "bullish_setup")
        self.assertEqual(result.provider, "test-fixture")

    def test_requires_50_completed_candles(self):
        with self.assertRaises(ValueError):
            analyze_snapshot(snapshot_for([str(100+i) for i in range(49)]))

    def test_rejects_mixed_symbols(self):
        snap = snapshot_for([str(100+i) for i in range(50)])
        mixed = list(snap.candles)
        c = mixed[-1]
        mixed[-1] = Candle("ETHUSDT", c.timestamp, c.timeframe, c.open, c.high, c.low, c.close, c.volume)
        with self.assertRaises(ValueError):
            analyze_snapshot(MarketSnapshot("test", snap.fetched_at, tuple(mixed)))


class ScanOrchestrationTests(unittest.TestCase):
    def test_scans_and_keeps_per_symbol_failure(self):
        class FakeProvider:
            def fetch_klines(self, symbol, interval, limit):
                if symbol == "BAD":
                    raise ValueError("unknown symbol")
                return snapshot_for([str(100+i) for i in range(50)])
        report = scan_crypto(("BTCUSDT", "BAD"), provider=FakeProvider())
        self.assertEqual(len(report.results), 1)
        self.assertEqual(len(report.failures), 1)
        self.assertEqual(report.failures[0].symbol, "BAD")


    def test_equity_scan_reports_missing_api_key_without_crashing(self):
        from trader_scanner.scan import scan_equities
        report = scan_equities(("AAPL", "MSFT"), provider=None) if False else None
        # Supply an explicitly empty key by patching the provider constructor environment.
        from unittest.mock import patch
        with patch.dict("os.environ", {"ALPHAVANTAGE_API_KEY": ""}, clear=False):
            report = scan_equities(("AAPL", "MSFT"))
        self.assertEqual(len(report.results), 0)
        self.assertEqual(len(report.failures), 2)
        self.assertIn("ALPHAVANTAGE_API_KEY", report.failures[0].error)


if __name__ == "__main__":
    unittest.main()
