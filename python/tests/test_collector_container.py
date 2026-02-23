"""Tests for CollectorContainer with all fakes injected."""

from __future__ import annotations

import json

from config import Config
from container.collector import CollectorContainer
from internal.binance.model import Candle
from tests.fakes.binance import FakeBinanceClient
from tests.fakes.s3 import FakeS3Client
from tests.fakes.redis import FakeRedisPublisher

FIXTURE_CANDLES = [
    Candle(timestamp=1700000000000, open=42000.0, high=42500.0, low=41800.0, close=42300.0, volume=123.45),
    Candle(timestamp=1700003600000, open=42300.0, high=42800.0, low=42100.0, close=42600.0, volume=456.78),
]


def _make_container(symbols=None, intervals=None):
    """Build a CollectorContainer with fakes injected."""
    config = Config.from_env()
    if symbols:
        config.symbols = symbols
    if intervals:
        config.intervals = intervals

    container = CollectorContainer.__new__(CollectorContainer)
    container.config = config
    container.binance = FakeBinanceClient(FIXTURE_CANDLES)
    container.s3 = FakeS3Client()
    container.redis = FakeRedisPublisher()
    return container


class TestCollectorContainer:
    def test_run_stores_to_s3_for_each_pair(self):
        container = _make_container(symbols=["BTCUSDT", "ETHUSDT"], intervals=["1h", "4h"])
        container.run()

        # 2 symbols x 2 intervals = 4 S3 keys
        assert len(container.s3.store) == 4

        # Check keys follow expected pattern
        keys = list(container.s3.store.keys())
        prefixes = {k.rsplit("/", 1)[0] for k in keys}
        assert "raw/BTCUSDT/1h" in prefixes
        assert "raw/BTCUSDT/4h" in prefixes
        assert "raw/ETHUSDT/1h" in prefixes
        assert "raw/ETHUSDT/4h" in prefixes

    def test_run_publishes_event_per_pair(self):
        container = _make_container(symbols=["BTCUSDT"], intervals=["1h", "4h"])
        container.run()

        assert len(container.redis.published) == 2
        channels = [ch for ch, _ in container.redis.published]
        assert all(ch == "candle.collected" for ch in channels)

        messages = [msg for _, msg in container.redis.published]
        assert messages[0]["symbol"] == "BTCUSDT"
        assert messages[0]["interval"] == "1h"
        assert "s3_key" in messages[0]
        assert messages[1]["interval"] == "4h"

    def test_s3_data_deserializes_to_original_candles(self):
        container = _make_container(symbols=["BTCUSDT"], intervals=["1h"])
        container.run()

        key = list(container.s3.store.keys())[0]
        data = json.loads(container.s3.get(key))
        recovered = [Candle.from_dict(d) for d in data]
        assert recovered == FIXTURE_CANDLES

    def test_binance_called_for_each_pair(self):
        container = _make_container(symbols=["BTCUSDT", "ETHUSDT"], intervals=["1h"])
        container.run()

        assert len(container.binance.calls) == 2
        symbols_called = [s for s, _, _ in container.binance.calls]
        assert "BTCUSDT" in symbols_called
        assert "ETHUSDT" in symbols_called

    def test_single_symbol_single_interval(self):
        container = _make_container(symbols=["PAXGUSDT"], intervals=["1d"])
        container.run()

        assert len(container.s3.store) == 1
        assert len(container.redis.published) == 1
        assert container.redis.published[0][1]["symbol"] == "PAXGUSDT"
        assert container.redis.published[0][1]["interval"] == "1d"
