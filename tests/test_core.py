import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
from trader_scanner.models import AssetClass, Candle
from trader_scanner.indicators import sma, ema, rsi
from trader_scanner.risk import position_size
from trader_scanner.scanner import scan_sma_cross


class IndicatorTests(unittest.TestCase):
    def test_sma(self):
        self.assertEqual(sma([D(1), D(2), D(3)], 2), D("2.5"))

    def test_ema(self):
        self.assertEqual(ema([D(1), D(2), D(3)], 2), D("2.5"))

    def test_rsi_all_gains(self):
        self.assertEqual(rsi([D(1), D(2), D(3)], 2), D("100"))

    def test_invalid_period(self):
        with self.assertRaises(ValueError):
            sma([D(1)], 0)


class RiskTests(unittest.TestCase):
    def test_equity_default_risk(self):
        self.assertEqual(position_size(equity=D(10000), entry=D(100), stop=D(95), asset_class=AssetClass.EQUITY), D(20))

    def test_crypto_has_lower_default_cap(self):
        qty = position_size(equity=D(10000), entry=D(100), stop=D(90), asset_class=AssetClass.CRYPTO)
        self.assertEqual(qty, D(5))

    def test_rejects_over_cap(self):
        with self.assertRaises(ValueError):
            position_size(equity=D(10000), entry=D(100), stop=D(95), asset_class=AssetClass.CRYPTO, risk_fraction=D("0.02"))


class ScannerTests(unittest.TestCase):
    def candle(self, close, minute, is_closed=True):
        close = D(close)
        return Candle("TEST", datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=minute), "1m", close, close, close, close, D(100), is_closed)

    def test_scans_closed_candles_only(self):
        candles = [self.candle("10", 0), self.candle("12", 1), self.candle("999", 2, False)]
        signal = scan_sma_cross(candles, 2)
        self.assertEqual(signal.close, D("12"))
        self.assertEqual(signal.direction, "above_sma")

    def test_insufficient_history(self):
        self.assertIsNone(scan_sma_cross([self.candle("10", 0)], 2))

    def test_invalid_candle_ohlc(self):
        with self.assertRaises(ValueError):
            Candle("X", datetime.now(timezone.utc), "1m", D(5), D(4), D(1), D(5), D(1))


if __name__ == "__main__":
    unittest.main()
