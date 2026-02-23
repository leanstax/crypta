"""Tests for Postgres client using FakePgClient."""

from __future__ import annotations

from tests.fakes.pg import FakePgClient


class TestFakePgClient:
    def test_upsert_candles_insert(self):
        pg = FakePgClient()
        candles = [
            {"timestamp": 1000, "open": 100, "high": 110, "low": 90, "close": 105, "volume": 50},
            {"timestamp": 2000, "open": 105, "high": 115, "low": 95, "close": 110, "volume": 60},
        ]
        count = pg.upsert_candles("BTCUSDT", "1h", candles)
        assert count == 2
        assert len(pg.candles) == 2

    def test_upsert_candles_update_on_conflict(self):
        pg = FakePgClient()
        pg.upsert_candles("BTCUSDT", "1h", [{"timestamp": 1000, "open": 100, "high": 110, "low": 90, "close": 105, "volume": 50}])
        pg.upsert_candles("BTCUSDT", "1h", [{"timestamp": 1000, "open": 200, "high": 210, "low": 190, "close": 205, "volume": 70}])

        assert len(pg.candles) == 1
        assert pg.candles[0]["open"] == 200

    def test_upsert_indicators(self):
        pg = FakePgClient()
        indicators = [
            {"name": "SMA_50", "value": 42000.0, "signal": "Buy"},
            {"name": "RSI_14", "value": 65.0, "signal": "Neutral"},
        ]
        count = pg.upsert_indicators("BTCUSDT", "1h", 1000, indicators)
        assert count == 2
        assert len(pg.indicators) == 2

    def test_upsert_indicators_update_on_conflict(self):
        pg = FakePgClient()
        pg.upsert_indicators("BTCUSDT", "1h", 1000, [{"name": "RSI_14", "value": 65.0, "signal": "Neutral"}])
        pg.upsert_indicators("BTCUSDT", "1h", 1000, [{"name": "RSI_14", "value": 75.0, "signal": "Sell"}])

        assert len(pg.indicators) == 1
        assert pg.indicators[0]["value"] == 75.0
        assert pg.indicators[0]["signal"] == "Sell"

    def test_upsert_summary(self):
        pg = FakePgClient()
        summary = {
            "ma_buy": 5, "ma_sell": 2, "ma_neutral": 1, "ma_overall": "Buy",
            "osc_buy": 1, "osc_sell": 1, "osc_neutral": 1, "osc_overall": "Neutral",
            "overall": "Buy",
        }
        pg.upsert_summary("BTCUSDT", "1h", 1000, summary)
        assert len(pg.summaries) == 1
        assert pg.summaries[0]["overall"] == "Buy"

    def test_upsert_summary_update_on_conflict(self):
        pg = FakePgClient()
        pg.upsert_summary("BTCUSDT", "1h", 1000, {"ma_buy": 5, "ma_sell": 2, "ma_neutral": 1, "ma_overall": "Buy", "osc_buy": 1, "osc_sell": 1, "osc_neutral": 1, "osc_overall": "Neutral", "overall": "Buy"})
        pg.upsert_summary("BTCUSDT", "1h", 1000, {"ma_buy": 2, "ma_sell": 5, "ma_neutral": 1, "ma_overall": "Sell", "osc_buy": 0, "osc_sell": 3, "osc_neutral": 0, "osc_overall": "Sell", "overall": "Sell"})

        assert len(pg.summaries) == 1
        assert pg.summaries[0]["overall"] == "Sell"

    def test_delete_before(self):
        pg = FakePgClient()
        pg.upsert_candles("BTCUSDT", "1h", [
            {"timestamp": 1000, "open": 100, "high": 110, "low": 90, "close": 105, "volume": 50},
            {"timestamp": 2000, "open": 105, "high": 115, "low": 95, "close": 110, "volume": 60},
            {"timestamp": 3000, "open": 110, "high": 120, "low": 100, "close": 115, "volume": 70},
        ])
        deleted = pg.delete_before("candles", "1h", 2500)
        assert deleted == 2
        assert len(pg.candles) == 1
        assert pg.candles[0]["timestamp"] == 3000

    def test_delete_before_wrong_interval_no_effect(self):
        pg = FakePgClient()
        pg.upsert_candles("BTCUSDT", "1h", [{"timestamp": 1000, "open": 100, "high": 110, "low": 90, "close": 105, "volume": 50}])
        deleted = pg.delete_before("candles", "4h", 5000)
        assert deleted == 0
        assert len(pg.candles) == 1

    def test_get_symbols(self):
        pg = FakePgClient()
        pg.upsert_summary("BTCUSDT", "1h", 1000, {"ma_buy": 0, "ma_sell": 0, "ma_neutral": 0, "ma_overall": "N", "osc_buy": 0, "osc_sell": 0, "osc_neutral": 0, "osc_overall": "N", "overall": "N"})
        pg.upsert_summary("ETHUSDT", "1h", 1000, {"ma_buy": 0, "ma_sell": 0, "ma_neutral": 0, "ma_overall": "N", "osc_buy": 0, "osc_sell": 0, "osc_neutral": 0, "osc_overall": "N", "overall": "N"})

        assert pg.get_symbols() == ["BTCUSDT", "ETHUSDT"]

    def test_get_latest_summary(self):
        pg = FakePgClient()
        s1 = {"ma_buy": 3, "ma_sell": 2, "ma_neutral": 1, "ma_overall": "Buy", "osc_buy": 1, "osc_sell": 1, "osc_neutral": 1, "osc_overall": "Neutral", "overall": "Buy"}
        s2 = {"ma_buy": 1, "ma_sell": 5, "ma_neutral": 0, "ma_overall": "Sell", "osc_buy": 0, "osc_sell": 3, "osc_neutral": 0, "osc_overall": "Sell", "overall": "Sell"}
        pg.upsert_summary("BTCUSDT", "1h", 1000, s1)
        pg.upsert_summary("BTCUSDT", "1h", 2000, s2)

        latest = pg.get_latest_summary("BTCUSDT", "1h")
        assert latest["timestamp"] == 2000
        assert latest["overall"] == "Sell"

    def test_get_latest_summary_not_found(self):
        pg = FakePgClient()
        assert pg.get_latest_summary("BTCUSDT", "1h") is None

    def test_get_latest_indicators(self):
        pg = FakePgClient()
        pg.upsert_indicators("BTCUSDT", "1h", 1000, [{"name": "SMA_50", "value": 40000, "signal": "Buy"}])
        pg.upsert_indicators("BTCUSDT", "1h", 2000, [
            {"name": "SMA_50", "value": 42000, "signal": "Buy"},
            {"name": "RSI_14", "value": 72, "signal": "Sell"},
        ])

        result = pg.get_latest_indicators("BTCUSDT", "1h")
        assert len(result) == 2
        assert result[0]["name"] == "RSI_14"
        assert result[1]["name"] == "SMA_50"
        assert result[1]["value"] == 42000

    def test_get_latest_indicators_empty(self):
        pg = FakePgClient()
        assert pg.get_latest_indicators("BTCUSDT", "1h") == []
