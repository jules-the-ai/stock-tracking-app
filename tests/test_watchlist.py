import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from stock_tracker.watchlist import Watchlist


class WatchlistTests(unittest.TestCase):
    def test_watchlist_adds_uppercase_symbols_without_duplicates(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "watchlist.json"
            watchlist = Watchlist(path)

            self.assertTrue(watchlist.add("aapl"))
            self.assertFalse(watchlist.add(" AAPL "))
            self.assertTrue(watchlist.add("msft"))

            self.assertEqual(watchlist.list(), ["AAPL", "MSFT"])
            self.assertEqual(json.loads(path.read_text()), ["AAPL", "MSFT"])

    def test_watchlist_removes_existing_symbol(self):
        with TemporaryDirectory() as tmp:
            watchlist = Watchlist(Path(tmp) / "watchlist.json")
            watchlist.add("AAPL")
            watchlist.add("MSFT")

            self.assertTrue(watchlist.remove("aapl"))
            self.assertFalse(watchlist.remove("goog"))
            self.assertEqual(watchlist.list(), ["MSFT"])


if __name__ == "__main__":
    unittest.main()
