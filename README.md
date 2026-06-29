# Stock Tracking App

A small terminal app for maintaining a stock watchlist and viewing quote plus historical trading data using free, no-key data sources.

Data sources:

- Historical OHLCV and quote snapshot: Yahoo Finance chart endpoint (`query1.finance.yahoo.com/v8/finance/chart`)
- Supplemental stock profile fields: Nasdaq public quote summary endpoint (`api.nasdaq.com/api/quote/.../summary`)

No paid API keys are required. These are public, unofficial endpoints, so the app handles missing fields gracefully.

## Features

- Add/remove/list symbols in a persistent watchlist
- View common quote fields when available:
  - current price
  - previous close
  - change and percent change
  - volume
  - market cap
  - 52-week high/low
  - P/E ratio when available
  - exchange and currency
  - sector, industry, one-year target, and dividend yield when available
- View historical summary from OHLCV bars:
  - latest close
  - previous close
  - period change
  - period high/low
  - latest and average volume
  - historical date range and number of bars
- Daily, weekly, or monthly historical intervals
- Uses only the Python standard library

## Quick start

Run directly from the repo:

```bash
python3 -m stock_tracker.cli add AAPL
python3 -m stock_tracker.cli add MSFT
python3 -m stock_tracker.cli list
python3 -m stock_tracker.cli info AAPL
```

Or install the CLI command in editable mode:

```bash
python3 -m pip install -e .
stock-tracker add AAPL
stock-tracker info AAPL
```

## Commands

```bash
stock-tracker add AAPL
stock-tracker remove AAPL
stock-tracker list
stock-tracker info AAPL
stock-tracker info AAPL --interval w
stock-tracker info AAPL --interval m
stock-tracker info AAPL --no-quote
```

The `--no-quote` flag skips the quote/profile display and only shows historical OHLCV-derived data.

## Watchlist storage

By default, the watchlist is saved to:

```text
~/.stock-tracking-app/watchlist.json
```

You can override it:

```bash
stock-tracker --watchlist ./watchlist.json add NVDA
stock-tracker --watchlist ./watchlist.json list
```

Or set a home directory for app data:

```bash
STOCK_TRACKER_HOME=/tmp/stocks stock-tracker add AAPL
```

## Symbol notes

US tickers such as `AAPL`, `MSFT`, and `NVDA` work directly. Yahoo's chart endpoint also supports many international exchange suffixes, though symbol format varies by exchange.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Disclaimer

This is a personal tracking tool, not financial advice. Free public endpoints can change, throttle, or become unavailable; verify important data with your broker or another authoritative source.
