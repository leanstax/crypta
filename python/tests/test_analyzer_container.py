"""Tests for AnalyzerContainer with all fakes injected."""

from __future__ import annotations

import json

from config import Config
from container.analyzer import AnalyzerContainer
from internal.binance.model import Candle
from internal.analysis.service import IndicatorService
from tests.fakes.s3 import FakeS3Client
from tests.fakes.pg import FakePgClient
from tests.fakes.redis import FakeRedisSubscriber


def _make_candles(count: int = 250) -> list[Candle]:
    """Generate enough candles for all indicators to produce values."""
    return [
        Candle(
            timestamp=1700000000000 + i * 3_600_000,
            open=40000.0 + i * 10,
            high=40100.0 + i * 10,
            low=39900.0 + i * 10,
            close=40050.0 + i * 10,
            volume=100.0 + i,
        )
        for i in range(count)
    ]


def _make_container(candles: list[Candle], symbols=None, intervals=None):
    """Build AnalyzerContainer with fakes. Pre-loads S3 with candle JSON and Redis with one event per pair."""
    config = Config.from_env()
    symbols = symbols or ["BTCUSDT"]
    intervals = intervals or ["1h"]

    s3 = FakeS3Client()
    pg = FakePgClient()

    # Pre-load S3 with candle data and build Redis events
    events = []
    for symbol in symbols:
        for interval in intervals:
            data = json.dumps([c.to_dict() for c in candles])
            key = f"raw/{symbol}/{interval}/1700000000000.json"
            s3.store[key] = data
            events.append({"symbol": symbol, "interval": interval, "s3_key": key})

    redis = FakeRedisSubscriber(events)

    container = AnalyzerContainer.__new__(AnalyzerContainer)
    container.config = config
    container.redis = redis
    container.s3 = s3
    container.indicator_service = IndicatorService()
    container.pg = pg
    return container


class TestAnalyzerContainer:
    def test_run_upserts_indicators_to_pg(self):
        candles = _make_candles(250)
        container = _make_container(candles)
        container.run()

        # Should have indicator rows
        assert len(container.pg.indicators) > 0

        # Check expected indicator names exist
        names = {r["name"] for r in container.pg.indicators}
        assert "SMA_10" in names
        assert "EMA_50" in names
        assert "RSI(14)" in names

    def test_run_upserts_summary_to_pg(self):
        candles = _make_candles(250)
        container = _make_container(candles)
        container.run()

        assert len(container.pg.summaries) == 1
        summary = container.pg.summaries[0]
        assert summary["symbol"] == "BTCUSDT"
        assert summary["interval"] == "1h"
        assert "ma_buy" in summary
        assert "osc_buy" in summary
        assert "overall" in summary

    def test_run_upserts_candles_to_pg(self):
        candles = _make_candles(250)
        container = _make_container(candles)
        container.run()

        assert len(container.pg.candles) == 250

    def test_indicator_values_are_non_none(self):
        candles = _make_candles(250)
        container = _make_container(candles)
        container.run()

        # With 250 candles, all indicators should have values
        for ind in container.pg.indicators:
            assert ind["value"] is not None, f"{ind['name']} has None value"

    def test_summary_counts_are_consistent(self):
        candles = _make_candles(250)
        container = _make_container(candles)
        container.run()

        summary = container.pg.summaries[0]
        # MA: 6 periods x 2 (SMA+EMA) = 12 signals
        ma_total = summary["ma_buy"] + summary["ma_sell"] + summary["ma_neutral"]
        assert ma_total == 12

        # Oscillators: RSI, MACD, Stochastic = 3 signals
        osc_total = summary["osc_buy"] + summary["osc_sell"] + summary["osc_neutral"]
        assert osc_total == 3

    def test_multiple_symbols_and_intervals(self):
        candles = _make_candles(250)
        container = _make_container(candles, symbols=["BTCUSDT", "ETHUSDT"], intervals=["1h", "4h"])
        container.run()

        # 2 symbols x 2 intervals = 4 summaries
        assert len(container.pg.summaries) == 4
        pairs = {(s["symbol"], s["interval"]) for s in container.pg.summaries}
        assert ("BTCUSDT", "1h") in pairs
        assert ("ETHUSDT", "4h") in pairs

    def test_handle_event_directly(self):
        candles = _make_candles(250)
        container = _make_container(candles)

        # Call handle_event directly instead of run()
        event = {"symbol": "BTCUSDT", "interval": "1h", "s3_key": "raw/BTCUSDT/1h/1700000000000.json"}
        container.handle_event(event)

        assert len(container.pg.summaries) == 1
        assert len(container.pg.indicators) > 0
