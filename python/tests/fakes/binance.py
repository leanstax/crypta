"""Fake Binance client for testing."""

from __future__ import annotations

from internal.binance.model import Candle


class FakeBinanceClient:
    def __init__(self, fixture_candles: list[Candle]):
        self.fixture_candles = fixture_candles
        self.calls: list[tuple[str, str, int]] = []

    def fetch_klines(self, symbol: str, interval: str, limit: int = 1000) -> list[Candle]:
        self.calls.append((symbol, interval, limit))
        return self.fixture_candles
