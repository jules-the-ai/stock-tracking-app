from __future__ import annotations

import json
import re
from pathlib import Path

_SYMBOL_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,14}$")


def normalize_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if not normalized or not _SYMBOL_RE.match(normalized):
        raise ValueError(f"Invalid stock symbol: {symbol!r}")
    return normalized


class Watchlist:
    def __init__(self, path: Path):
        self.path = Path(path)

    def list(self) -> list[str]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        return [normalize_symbol(str(symbol)) for symbol in data]

    def _save(self, symbols: list[str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(symbols, indent=2) + "\n", encoding="utf-8")

    def add(self, symbol: str) -> bool:
        normalized = normalize_symbol(symbol)
        symbols = self.list()
        if normalized in symbols:
            return False
        symbols.append(normalized)
        self._save(symbols)
        return True

    def remove(self, symbol: str) -> bool:
        normalized = normalize_symbol(symbol)
        symbols = self.list()
        if normalized not in symbols:
            return False
        symbols.remove(normalized)
        self._save(symbols)
        return True
