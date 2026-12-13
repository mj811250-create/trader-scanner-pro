import unittest
from trader_scanner.webapp import _validate_query


class DashboardValidationTests(unittest.TestCase):
    def test_default_watchlist_and_interval(self):
        symbols, interval = _validate_query("")
        self.assertEqual(symbols[0], "BTCUSDT")
        self.assertEqual(interval, "1h")

    def test_deduplicates_symbols(self):
        symbols, _ = _validate_query("symbols=btcusdt,BTCUSDT,ethusdt&interval=4h")
        self.assertEqual(symbols, ("BTCUSDT", "ETHUSDT"))

    def test_rejects_invalid_symbol(self):
        with self.assertRaises(ValueError):
            _validate_query("symbols=BTC%2FUSDT")

    def test_rejects_too_many_symbols(self):
        with self.assertRaises(ValueError):
            _validate_query("symbols=" + ",".join("COIN"+str(i) for i in range(21)))


if __name__ == "__main__":
    unittest.main()
