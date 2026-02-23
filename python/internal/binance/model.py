"""Candle (OHLCV) data model used across the Python codebase."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Candle:
    timestamp: int  # unix milliseconds
    open: float
    high: float
    low: float
    close: float
    volume: float

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Candle:
        return cls(
            timestamp=int(d["timestamp"]),
            open=float(d["open"]),
            high=float(d["high"]),
            low=float(d["low"]),
            close=float(d["close"]),
            volume=float(d["volume"]),
        )

    @classmethod
    def from_binance_kline(cls, kline: list) -> Candle:
        """Parse from Binance kline array format.

        kline: [open_time, open, high, low, close, volume, close_time, ...]
        """
        return cls(
            timestamp=int(kline[0]),
            open=float(kline[1]),
            high=float(kline[2]),
            low=float(kline[3]),
            close=float(kline[4]),
            volume=float(kline[5]),
        )
