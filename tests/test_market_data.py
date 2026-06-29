import unittest
from datetime import date

from stock_tracker.market_data import (
    HistoricalBar,
    StockQuote,
    parse_yahoo_chart,
    parse_yahoo_quote,
    summarize_history,
    stooq_symbol,
    parse_stooq_csv,
)


class MarketDataTests(unittest.TestCase):
    def test_stooq_symbol_defaults_to_us_market_suffix(self):
        self.assertEqual(stooq_symbol("aapl"), "aapl.us")
        self.assertEqual(stooq_symbol("BRK.B"), "brk.b.us")
        self.assertEqual(stooq_symbol("vod.l"), "vod.l")

    def test_parse_stooq_csv_returns_oldest_to_newest_bars(self):
        csv_text = "Date,Open,High,Low,Close,Volume\n2024-01-02,10,12,9,11,1000\n2024-01-03,11,13,10,12.5,2500\n"
        bars = parse_stooq_csv(csv_text)

        self.assertEqual(bars, [
            HistoricalBar(date(2024, 1, 2), 10.0, 12.0, 9.0, 11.0, 1000),
            HistoricalBar(date(2024, 1, 3), 11.0, 13.0, 10.0, 12.5, 2500),
        ])

    def test_parse_yahoo_chart_returns_quote_and_historical_bars(self):
        payload = {
            "chart": {"result": [{
                "meta": {
                    "symbol": "AAPL", "longName": "Apple Inc.", "currency": "USD",
                    "exchangeName": "NMS", "regularMarketPrice": 200.0,
                    "previousClose": 198.0, "regularMarketVolume": 12345,
                    "fiftyTwoWeekHigh": 250.0, "fiftyTwoWeekLow": 150.0,
                },
                "timestamp": [1704153600, 1704240000],
                "indicators": {"quote": [{
                    "open": [10.0, 11.0], "high": [12.0, 13.0],
                    "low": [9.0, 10.0], "close": [11.0, 12.0],
                    "volume": [1000, 2000],
                }]},
            }]}
        }

        quote, bars = parse_yahoo_chart(payload)

        self.assertEqual(quote.symbol, "AAPL")
        self.assertEqual(quote.name, "Apple Inc.")
        self.assertEqual(quote.price, 200.0)
        self.assertEqual(quote.previous_close, 198.0)
        self.assertEqual(quote.change, 2.0)
        self.assertEqual(quote.change_percent, 1.0101010101010102)
        self.assertEqual(quote.fifty_two_week_high, 250.0)
        self.assertEqual(bars, [
            HistoricalBar(date(2024, 1, 2), 10.0, 12.0, 9.0, 11.0, 1000),
            HistoricalBar(date(2024, 1, 3), 11.0, 13.0, 10.0, 12.0, 2000),
        ])

    def test_summarize_history_calculates_typical_stock_stats(self):
        bars = [
            HistoricalBar(date(2024, 1, 1), 10, 11, 9, 10, 100),
            HistoricalBar(date(2024, 1, 2), 10, 12, 8, 11, 200),
            HistoricalBar(date(2024, 1, 3), 11, 15, 10, 14, 300),
        ]

        summary = summarize_history(bars)

        self.assertEqual(summary["latest_close"], 14)
        self.assertEqual(summary["previous_close"], 11)
        self.assertEqual(round(summary["change"], 2), 3)
        self.assertEqual(round(summary["change_percent"], 2), 27.27)
        self.assertEqual(summary["period_high"], 15)
        self.assertEqual(summary["period_low"], 8)
        self.assertEqual(summary["average_volume"], 200)
        self.assertEqual(summary["first_date"], "2024-01-01")
        self.assertEqual(summary["last_date"], "2024-01-03")

    def test_parse_yahoo_quote_handles_common_quote_fields(self):
        payload = {
            "quoteResponse": {
                "result": [{
                    "symbol": "AAPL",
                    "shortName": "Apple Inc.",
                    "regularMarketPrice": 200.5,
                    "regularMarketPreviousClose": 198.0,
                    "regularMarketChange": 2.5,
                    "regularMarketChangePercent": 1.26,
                    "regularMarketVolume": 123456,
                    "marketCap": 3000000000000,
                    "fiftyTwoWeekHigh": 250.0,
                    "fiftyTwoWeekLow": 150.0,
                    "trailingPE": 31.2,
                    "currency": "USD",
                    "exchange": "NMS",
                }]
            }
        }

        quote = parse_yahoo_quote(payload)

        self.assertEqual(quote, StockQuote(
            symbol="AAPL",
            name="Apple Inc.",
            price=200.5,
            previous_close=198.0,
            change=2.5,
            change_percent=1.26,
            volume=123456,
            market_cap=3000000000000,
            fifty_two_week_high=250.0,
            fifty_two_week_low=150.0,
            pe_ratio=31.2,
            currency="USD",
            exchange="NMS",
        ))


if __name__ == "__main__":
    unittest.main()
