"""HTTP client for Binance public klines API."""

from __future__ import annotations

import requests

from internal.binance.model import Candle


class BinanceClient:
    def __init__(self, base_url: str = "https://api.binance.com"):
        self.base_url = base_url.rstrip("/")

    def fetch_klines(self, symbol: str, interval: str, limit: int = 1000) -> list[Candle]:
        """GET /api/v3/klines and return parsed Candle list."""
        resp = requests.get(
            f"{self.base_url}/api/v3/klines",
            params={"symbol": symbol, "interval": interval, "limit": limit},
            timeout=30,
        )
        resp.raise_for_status()
        return [Candle.from_binance_kline(k) for k in resp.json()]
