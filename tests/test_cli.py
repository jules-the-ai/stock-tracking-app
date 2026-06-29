import unittest
from datetime import date

from stock_tracker.cli import render_stock_details, render_watchlist
from stock_tracker.market_data import HistoricalBar, StockQuote


class CliRenderTests(unittest.TestCase):
    def test_render_watchlist_shows_symbols_and_empty_state(self):
        self.assertIn("No stocks", render_watchlist([]))
        text = render_watchlist(["AAPL", "MSFT"])
        self.assertIn("AAPL", text)
        self.assertIn("MSFT", text)

    def test_render_stock_details_includes_quote_and_historical_summary(self):
        quote = StockQuote("AAPL", "Apple Inc.", 200, 198, 2, 1.01, 1000, 3_000_000_000_000, 250, 150, 30, "USD", "NMS")
        bars = [
            HistoricalBar(date(2024, 1, 1), 10, 11, 9, 10, 100),
            HistoricalBar(date(2024, 1, 2), 10, 12, 8, 11, 200),
        ]

        text = render_stock_details("AAPL", quote, bars)

        self.assertIn("Apple Inc.", text)
        self.assertIn("Market Cap", text)
        self.assertIn("52 Week High", text)
        self.assertIn("Historical range", text)
        self.assertIn("Latest close", text)


if __name__ == "__main__":
    unittest.main()
