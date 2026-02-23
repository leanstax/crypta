"""Tests for CleanerContainer with fakes injected."""

from __future__ import annotations

import time

from config import Config
from container.cleaner import CleanerContainer
from tests.fakes.s3 import FakeS3Client
from tests.fakes.pg import FakePgClient

NOW_MS = int(time.time() * 1000)
OLD_MS = NOW_MS - 200_000  # 200 seconds ago
NEW_MS = NOW_MS - 10_000   # 10 seconds ago


def _make_container(retention=None):
    """Build a CleanerContainer with fakes. Default retention: 60s for 1h."""
    config = Config.from_env()
    config.retention = retention or {"1h": 60}  # 60 seconds

    container = CleanerContainer.__new__(CleanerContainer)
    container.config = config
    container.s3 = FakeS3Client()
    container.pg = FakePgClient()
    return container


class TestCleanerContainer:
    def test_deletes_old_s3_keys(self):
        container = _make_container()

        # Pre-load S3: one old key, one new key
        container.s3.store[f"raw/BTCUSDT/1h/{OLD_MS}.json"] = "{}"
        container.s3.store[f"raw/BTCUSDT/1h/{NEW_MS}.json"] = "{}"

        container.run()

        keys = list(container.s3.store.keys())
        assert len(keys) == 1
        assert str(NEW_MS) in keys[0]

    def test_keeps_s3_keys_for_other_intervals(self):
        container = _make_container()

        # Old key but different interval (4h not in retention)
        container.s3.store[f"raw/BTCUSDT/4h/{OLD_MS}.json"] = "{}"
        container.s3.store[f"raw/BTCUSDT/1h/{OLD_MS}.json"] = "{}"

        container.run()

        keys = list(container.s3.store.keys())
        assert len(keys) == 1
        assert "4h" in keys[0]

    def test_deletes_old_pg_rows(self):
        container = _make_container()

        # Pre-load Postgres with old and new rows
        container.pg.upsert_candles("BTCUSDT", "1h", [
            {"timestamp": OLD_MS, "open": 100, "high": 110, "low": 90, "close": 105, "volume": 50},
            {"timestamp": NEW_MS, "open": 200, "high": 210, "low": 190, "close": 205, "volume": 60},
        ])
        container.pg.upsert_indicators("BTCUSDT", "1h", OLD_MS, [{"name": "SMA_50", "value": 100, "signal": "Buy"}])
        container.pg.upsert_indicators("BTCUSDT", "1h", NEW_MS, [{"name": "SMA_50", "value": 200, "signal": "Sell"}])
        container.pg.upsert_summary("BTCUSDT", "1h", OLD_MS, {
            "ma_buy": 1, "ma_sell": 0, "ma_neutral": 0, "ma_overall": "Buy",
            "osc_buy": 0, "osc_sell": 0, "osc_neutral": 0, "osc_overall": "N",
            "overall": "Buy",
        })
        container.pg.upsert_summary("BTCUSDT", "1h", NEW_MS, {
            "ma_buy": 0, "ma_sell": 1, "ma_neutral": 0, "ma_overall": "Sell",
            "osc_buy": 0, "osc_sell": 0, "osc_neutral": 0, "osc_overall": "N",
            "overall": "Sell",
        })

        container.run()

        # Old rows deleted, new rows kept
        assert len(container.pg.candles) == 1
        assert container.pg.candles[0]["timestamp"] == NEW_MS

        assert len(container.pg.indicators) == 1
        assert container.pg.indicators[0]["timestamp"] == NEW_MS

        assert len(container.pg.summaries) == 1
        assert container.pg.summaries[0]["timestamp"] == NEW_MS

    def test_keeps_pg_rows_for_other_intervals(self):
        container = _make_container()

        # Old row but 4h interval (not in retention config)
        container.pg.upsert_candles("BTCUSDT", "4h", [
            {"timestamp": OLD_MS, "open": 100, "high": 110, "low": 90, "close": 105, "volume": 50},
        ])

        container.run()

        assert len(container.pg.candles) == 1

    def test_multiple_intervals(self):
        container = _make_container(retention={"1h": 60, "4h": 60})

        container.s3.store[f"raw/BTCUSDT/1h/{OLD_MS}.json"] = "{}"
        container.s3.store[f"raw/BTCUSDT/4h/{OLD_MS}.json"] = "{}"
        container.s3.store[f"raw/BTCUSDT/1h/{NEW_MS}.json"] = "{}"
        container.s3.store[f"raw/BTCUSDT/4h/{NEW_MS}.json"] = "{}"

        container.run()

        keys = list(container.s3.store.keys())
        assert len(keys) == 2
        assert all(str(NEW_MS) in k for k in keys)

    def test_empty_stores_no_error(self):
        container = _make_container()
        container.run()  # should not raise
        assert len(container.s3.store) == 0
        assert len(container.pg.candles) == 0

    def test_multiple_symbols_cleaned(self):
        container = _make_container()

        container.s3.store[f"raw/BTCUSDT/1h/{OLD_MS}.json"] = "{}"
        container.s3.store[f"raw/ETHUSDT/1h/{OLD_MS}.json"] = "{}"
        container.s3.store[f"raw/ETHUSDT/1h/{NEW_MS}.json"] = "{}"

        container.run()

        keys = list(container.s3.store.keys())
        assert len(keys) == 1
        assert "ETHUSDT" in keys[0]
