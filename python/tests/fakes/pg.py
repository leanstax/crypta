"""Fake Postgres client for testing — stores data in-memory lists."""

from __future__ import annotations

from typing import Optional


class FakePgClient:
    def __init__(self):
        self.candles: list[dict] = []
        self.indicators: list[dict] = []
        self.summaries: list[dict] = []

    def _upsert(self, store: list[dict], pk_fields: list[str], row: dict):
        """Replace row matching PK fields, or append if not found."""
        pk = tuple(row[f] for f in pk_fields)
        for i, existing in enumerate(store):
            if tuple(existing[f] for f in pk_fields) == pk:
                store[i] = row
                return
        store.append(row)

    def upsert_candles(self, symbol: str, interval: str, candles: list[dict]) -> int:
        pk = ["symbol", "interval", "timestamp"]
        for c in candles:
            row = {"symbol": symbol, "interval": interval, **c}
            self._upsert(self.candles, pk, row)
        return len(candles)

    def upsert_indicators(self, symbol: str, interval: str, timestamp: int, indicators: list[dict]) -> int:
        pk = ["symbol", "interval", "timestamp", "name"]
        for ind in indicators:
            row = {"symbol": symbol, "interval": interval, "timestamp": timestamp, **ind}
            self._upsert(self.indicators, pk, row)
        return len(indicators)

    def upsert_summary(self, symbol: str, interval: str, timestamp: int, summary: dict) -> None:
        pk = ["symbol", "interval", "timestamp"]
        row = {"symbol": symbol, "interval": interval, "timestamp": timestamp, **summary}
        self._upsert(self.summaries, pk, row)

    def delete_before(self, table: str, interval: str, cutoff_ts: int) -> int:
        stores = {"candles": self.candles, "indicators": self.indicators, "summaries": self.summaries}
        store = stores[table]
        before = len(store)
        stores[table] = [r for r in store if not (r["interval"] == interval and r["timestamp"] < cutoff_ts)]
        # reassign back to self
        if table == "candles":
            self.candles = stores[table]
        elif table == "indicators":
            self.indicators = stores[table]
        else:
            self.summaries = stores[table]
        return before - len(stores[table])

    def get_symbols(self) -> list[str]:
        return sorted(set(r["symbol"] for r in self.summaries))

    def get_latest_summary(self, symbol: str, interval: str) -> Optional[dict]:
        matching = [r for r in self.summaries if r["symbol"] == symbol and r["interval"] == interval]
        if not matching:
            return None
        return max(matching, key=lambda r: r["timestamp"])

    def get_latest_indicators(self, symbol: str, interval: str) -> list[dict]:
        matching = [r for r in self.indicators if r["symbol"] == symbol and r["interval"] == interval]
        if not matching:
            return []
        max_ts = max(r["timestamp"] for r in matching)
        return sorted(
            [{"name": r["name"], "value": r["value"], "signal": r["signal"]}
             for r in matching if r["timestamp"] == max_ts],
            key=lambda r: r["name"],
        )
