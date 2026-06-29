from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from io import StringIO
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class HistoricalBar:
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass(frozen=True)
class StockQuote:
    symbol: str
    name: str | None
    price: float | None
    previous_close: float | None
    change: float | None
    change_percent: float | None
    volume: int | None
    market_cap: int | None
    fifty_two_week_high: float | None
    fifty_two_week_low: float | None
    pe_ratio: float | None
    currency: str | None
    exchange: str | None
    sector: str | None = None
    industry: str | None = None
    one_year_target: float | None = None
    dividend_yield: float | None = None


def stooq_symbol(symbol: str) -> str:
    cleaned = symbol.strip().lower()
    if "." not in cleaned:
        return f"{cleaned}.us"
    suffix = cleaned.rsplit(".", 1)[-1]
    if len(suffix) == 1 and suffix.isalpha() and suffix != "l":
        return f"{cleaned}.us"
    return cleaned


def parse_stooq_csv(csv_text: str) -> list[HistoricalBar]:
    rows = list(csv.DictReader(StringIO(csv_text)))
    bars: list[HistoricalBar] = []
    for row in rows:
        if not row or row.get("Date") in {None, "No data"}:
            continue
        bars.append(HistoricalBar(
            date=date.fromisoformat(row["Date"]),
            open=float(row["Open"]),
            high=float(row["High"]),
            low=float(row["Low"]),
            close=float(row["Close"]),
            volume=int(float(row.get("Volume") or 0)),
        ))
    return bars


def _get_chart_result(payload: dict[str, Any]) -> dict[str, Any]:
    chart = payload.get("chart", {})
    error = chart.get("error")
    if error:
        raise RuntimeError(error.get("description") or str(error))
    results = chart.get("result") or []
    if not results:
        raise RuntimeError("No chart data returned")
    return results[0]


def parse_yahoo_chart(payload: dict[str, Any]) -> tuple[StockQuote, list[HistoricalBar]]:
    result = _get_chart_result(payload)
    meta = result.get("meta", {})
    timestamps = result.get("timestamp") or []
    quote_blocks = result.get("indicators", {}).get("quote") or []
    quote_block = quote_blocks[0] if quote_blocks else {}
    opens = quote_block.get("open") or []
    highs = quote_block.get("high") or []
    lows = quote_block.get("low") or []
    closes = quote_block.get("close") or []
    volumes = quote_block.get("volume") or []

    bars: list[HistoricalBar] = []
    for ts, open_, high, low, close, volume in zip(timestamps, opens, highs, lows, closes, volumes):
        if None in {ts, open_, high, low, close}:
            continue
        bars.append(HistoricalBar(
            date=datetime.fromtimestamp(ts, tz=timezone.utc).date(),
            open=float(open_),
            high=float(high),
            low=float(low),
            close=float(close),
            volume=int(volume or 0),
        ))

    price = meta.get("regularMarketPrice")
    previous_close = meta.get("previousClose") or meta.get("chartPreviousClose")
    change = (price - previous_close) if price is not None and previous_close else None
    change_percent = (change / previous_close * 100) if change is not None and previous_close else None
    quote = StockQuote(
        symbol=meta.get("symbol"),
        name=meta.get("longName") or meta.get("shortName"),
        price=price,
        previous_close=previous_close,
        change=change,
        change_percent=change_percent,
        volume=meta.get("regularMarketVolume"),
        market_cap=meta.get("marketCap"),
        fifty_two_week_high=meta.get("fiftyTwoWeekHigh"),
        fifty_two_week_low=meta.get("fiftyTwoWeekLow"),
        pe_ratio=meta.get("trailingPE") or meta.get("forwardPE"),
        currency=meta.get("currency"),
        exchange=meta.get("exchangeName") or meta.get("fullExchangeName"),
    )
    if not bars:
        raise RuntimeError("No historical bars returned")
    return quote, bars


def fetch_chart(symbol: str, range_: str = "1y", interval: str = "1d") -> tuple[StockQuote, list[HistoricalBar]]:
    params = urlencode({"range": range_, "interval": interval, "includePrePost": "false"})
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol.upper()}?{params}"
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 stock-tracking-app/0.1"})
    with urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return parse_yahoo_chart(payload)


def fetch_history(symbol: str, interval: str = "d") -> list[HistoricalBar]:
    interval_map = {"d": "1d", "w": "1wk", "m": "1mo"}
    _, bars = fetch_chart(symbol, "1y", interval_map.get(interval, interval))
    return bars


def parse_yahoo_quote(payload: dict[str, Any]) -> StockQuote:
    results = payload.get("quoteResponse", {}).get("result", [])
    if not results:
        raise RuntimeError("No quote data returned")
    item = results[0]
    return StockQuote(
        symbol=item.get("symbol"),
        name=item.get("shortName") or item.get("longName"),
        price=item.get("regularMarketPrice"),
        previous_close=item.get("regularMarketPreviousClose"),
        change=item.get("regularMarketChange"),
        change_percent=item.get("regularMarketChangePercent"),
        volume=item.get("regularMarketVolume"),
        market_cap=item.get("marketCap"),
        fifty_two_week_high=item.get("fiftyTwoWeekHigh"),
        fifty_two_week_low=item.get("fiftyTwoWeekLow"),
        pe_ratio=item.get("trailingPE") or item.get("forwardPE"),
        currency=item.get("currency"),
        exchange=item.get("exchange"),
    )


def _parse_money(value: str | None) -> float | None:
    if not value or value in {"N/A", "--"}:
        return None
    cleaned = value.replace("$", "").replace(",", "").replace("%", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_int(value: str | None) -> int | None:
    parsed = _parse_money(value)
    return int(parsed) if parsed is not None else None


def fetch_nasdaq_summary(symbol: str) -> dict[str, Any]:
    url = f"https://api.nasdaq.com/api/quote/{symbol.upper()}/summary?assetclass=stocks"
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 stock-tracking-app/0.1",
        "Accept": "application/json",
        "Origin": "https://www.nasdaq.com",
        "Referer": "https://www.nasdaq.com/",
    })
    with urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    summary = payload.get("data", {}).get("summaryData", {})
    return {key: value.get("value") for key, value in summary.items() if isinstance(value, dict)}


def enrich_quote_with_nasdaq_summary(quote: StockQuote, summary: dict[str, Any]) -> StockQuote:
    high_low = summary.get("FiftTwoWeekHighLow") or ""
    week_high, week_low = quote.fifty_two_week_high, quote.fifty_two_week_low
    if "/" in high_low:
        high_text, low_text = high_low.split("/", 1)
        week_high = week_high if week_high is not None else _parse_money(high_text)
        week_low = week_low if week_low is not None else _parse_money(low_text)
    previous_close = _parse_money(summary.get("PreviousClose")) or quote.previous_close
    price = quote.price
    change = (price - previous_close) if price is not None and previous_close else quote.change
    change_percent = (change / previous_close * 100) if change is not None and previous_close else quote.change_percent
    return StockQuote(
        symbol=quote.symbol,
        name=quote.name,
        price=quote.price,
        previous_close=previous_close,
        change=change,
        change_percent=change_percent,
        volume=quote.volume or _parse_int(summary.get("ShareVolume")),
        market_cap=quote.market_cap or _parse_int(summary.get("MarketCap")),
        fifty_two_week_high=week_high,
        fifty_two_week_low=week_low,
        pe_ratio=quote.pe_ratio,
        currency=quote.currency,
        exchange=summary.get("Exchange") or quote.exchange,
        sector=summary.get("Sector"),
        industry=summary.get("Industry"),
        one_year_target=_parse_money(summary.get("OneYrTarget")),
        dividend_yield=_parse_money(summary.get("Yield")),
    )


def fetch_quote(symbol: str) -> StockQuote:
    quote, _ = fetch_chart(symbol, "1y", "1d")
    try:
        return enrich_quote_with_nasdaq_summary(quote, fetch_nasdaq_summary(symbol))
    except Exception:
        return quote


def summarize_history(bars: list[HistoricalBar]) -> dict[str, float | int | str | None]:
    if not bars:
        raise ValueError("At least one historical bar is required")
    latest = bars[-1]
    previous = bars[-2] if len(bars) > 1 else None
    change = latest.close - previous.close if previous else None
    change_percent = (change / previous.close * 100) if previous and previous.close else None
    return {
        "first_date": bars[0].date.isoformat(),
        "last_date": latest.date.isoformat(),
        "latest_close": latest.close,
        "previous_close": previous.close if previous else None,
        "change": change,
        "change_percent": change_percent,
        "period_high": max(bar.high for bar in bars),
        "period_low": min(bar.low for bar in bars),
        "average_volume": round(sum(bar.volume for bar in bars) / len(bars)),
        "latest_volume": latest.volume,
        "bars": len(bars),
    }
