from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Iterable

from .market_data import HistoricalBar, StockQuote, fetch_history, fetch_quote, summarize_history
from .watchlist import Watchlist, normalize_symbol


def default_watchlist_path() -> Path:
    base = os.environ.get("STOCK_TRACKER_HOME")
    if base:
        return Path(base) / "watchlist.json"
    return Path.home() / ".stock-tracking-app" / "watchlist.json"


def format_money(value: float | int | None, currency: str | None = None) -> str:
    if value is None:
        return "n/a"
    prefix = "$" if currency in {None, "USD"} else ""
    suffix = "" if currency in {None, "USD"} else f" {currency}"
    return f"{prefix}{value:,.2f}{suffix}"


def format_number(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:,.0f}" if isinstance(value, int) or float(value).is_integer() else f"{value:,.2f}"


def format_market_cap(value: int | None) -> str:
    if value is None:
        return "n/a"
    units = [(1_000_000_000_000, "T"), (1_000_000_000, "B"), (1_000_000, "M")]
    for factor, suffix in units:
        if abs(value) >= factor:
            return f"${value / factor:,.2f}{suffix}"
    return f"${value:,.0f}"


def render_watchlist(symbols: Iterable[str]) -> str:
    symbols = list(symbols)
    if not symbols:
        return "No stocks in your watchlist yet. Add one with: stock-tracker add AAPL"
    lines = ["Tracked stocks:"]
    lines.extend(f"  {idx}. {symbol}" for idx, symbol in enumerate(symbols, start=1))
    return "\n".join(lines)


def render_stock_details(symbol: str, quote: StockQuote | None, bars: list[HistoricalBar]) -> str:
    summary = summarize_history(bars)
    currency = quote.currency if quote else "USD"
    title = f"{normalize_symbol(symbol)}"
    if quote and quote.name:
        title += f" — {quote.name}"
    lines = [title, "=" * len(title)]

    if quote:
        lines.extend([
            f"Exchange:          {quote.exchange or 'n/a'}",
            f"Currency:          {quote.currency or 'n/a'}",
            f"Sector:            {quote.sector or 'n/a'}",
            f"Industry:          {quote.industry or 'n/a'}",
            f"Current Price:     {format_money(quote.price, currency)}",
            f"Previous Close:    {format_money(quote.previous_close, currency)}",
            f"Change:            {format_money(quote.change, currency)} ({quote.change_percent:.2f}% )" if quote.change_percent is not None else "Change:            n/a",
            f"Volume:            {format_number(quote.volume)}",
            f"Market Cap:        {format_market_cap(quote.market_cap)}",
            f"52 Week High:      {format_money(quote.fifty_two_week_high, currency)}",
            f"52 Week Low:       {format_money(quote.fifty_two_week_low, currency)}",
            f"P/E Ratio:         {format_number(quote.pe_ratio)}",
            f"1Y Target:         {format_money(quote.one_year_target, currency)}",
            f"Dividend Yield:    {quote.dividend_yield:.2f}%" if quote.dividend_yield is not None else "Dividend Yield:    n/a",
            "",
        ])
    else:
        lines.extend(["Quote details:     unavailable from quote endpoint", ""])

    lines.extend([
        f"Historical range:  {summary['first_date']} to {summary['last_date']} ({summary['bars']} bars)",
        f"Latest close:      {format_money(summary['latest_close'], currency)}",
        f"Previous close:    {format_money(summary['previous_close'], currency)}",
        f"Period change:     {format_money(summary['change'], currency)} ({summary['change_percent']:.2f}% )" if summary['change_percent'] is not None else "Period change:     n/a",
        f"Period high:       {format_money(summary['period_high'], currency)}",
        f"Period low:        {format_money(summary['period_low'], currency)}",
        f"Latest volume:     {format_number(summary['latest_volume'])}",
        f"Average volume:    {format_number(summary['average_volume'])}",
    ])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stock-tracker", description="Track stocks and view quote plus historical OHLCV data from free APIs.")
    parser.add_argument("--watchlist", type=Path, default=default_watchlist_path(), help="Path to watchlist JSON file")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Add a stock symbol to the watchlist")
    add.add_argument("symbol")

    remove = sub.add_parser("remove", help="Remove a stock symbol from the watchlist")
    remove.add_argument("symbol")

    sub.add_parser("list", help="List tracked stock symbols")

    info = sub.add_parser("info", help="Show quote and historical data for a symbol")
    info.add_argument("symbol")
    info.add_argument("--interval", choices=["d", "w", "m"], default="d", help="Historical interval: daily, weekly, or monthly")
    info.add_argument("--no-quote", action="store_true", help="Skip Yahoo quote lookup and only use Stooq historical data")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    watchlist = Watchlist(args.watchlist)

    if args.command == "add":
        added = watchlist.add(args.symbol)
        print(f"{'Added' if added else 'Already tracking'} {normalize_symbol(args.symbol)}")
        return 0
    if args.command == "remove":
        removed = watchlist.remove(args.symbol)
        print(f"{'Removed' if removed else 'Not in watchlist'} {normalize_symbol(args.symbol)}")
        return 0
    if args.command == "list":
        print(render_watchlist(watchlist.list()))
        return 0
    if args.command == "info":
        symbol = normalize_symbol(args.symbol)
        quote = None
        if not args.no_quote:
            try:
                quote = fetch_quote(symbol)
            except Exception as exc:  # quote endpoint is best effort
                print(f"Warning: quote endpoint unavailable ({exc}); showing historical data only.")
        bars = fetch_history(symbol, args.interval)
        print(render_stock_details(symbol, quote, bars))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
