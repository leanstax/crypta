"""Tests for BinanceClient (mocked HTTP) and FakeBinanceClient."""

from __future__ import annotations

from unittest.mock import patch, MagicMock

from internal.binance.client import BinanceClient
from internal.binance.model import Candle
from tests.fakes.binance import FakeBinanceClient

SAMPLE_KLINES = [
    [1700000000000, "42000.00", "42500.00", "41800.00", "42300.00", "123.45",
     1700003599999, "0", 100, "0", "0", "0"],
    [1700003600000, "42300.00", "42800.00", "42100.00", "42600.00", "456.78",
     1700007199999, "0", 200, "0", "0", "0"],
]


class TestBinanceClient:
    @patch("internal.binance.client.requests.get")
    def test_fetch_klines_parses_response(self, mock_get: MagicMock):
        mock_resp = MagicMock()
        mock_resp.json.return_value = SAMPLE_KLINES
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        client = BinanceClient("https://api.binance.com")
        candles = client.fetch_klines("BTCUSDT", "1h", limit=500)

        assert len(candles) == 2
        assert candles[0].timestamp == 1700000000000
        assert candles[0].open == 42000.0
        assert candles[0].close == 42300.0
        assert candles[1].timestamp == 1700003600000

    @patch("internal.binance.client.requests.get")
    def test_fetch_klines_url_params(self, mock_get: MagicMock):
        mock_resp = MagicMock()
        mock_resp.json.return_value = []
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        client = BinanceClient("https://api.binance.com")
        client.fetch_klines("ETHUSDT", "4h", limit=200)

        mock_get.assert_called_once_with(
            "https://api.binance.com/api/v3/klines",
            params={"symbol": "ETHUSDT", "interval": "4h", "limit": 200},
            timeout=30,
        )

    @patch("internal.binance.client.requests.get")
    def test_fetch_klines_raises_on_http_error(self, mock_get: MagicMock):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = Exception("500 Server Error")
        mock_get.return_value = mock_resp

        client = BinanceClient()
        try:
            client.fetch_klines("BTCUSDT", "1h")
            assert False, "Should have raised"
        except Exception as e:
            assert "500" in str(e)


class TestFakeBinanceClient:
    def test_returns_fixture_candles(self):
        candles = [Candle(1700000000000, 42000.0, 42500.0, 41800.0, 42300.0, 123.45)]
        fake = FakeBinanceClient(candles)

        result = fake.fetch_klines("BTCUSDT", "1h", limit=100)

        assert result == candles
        assert fake.calls == [("BTCUSDT", "1h", 100)]

    def test_tracks_multiple_calls(self):
        fake = FakeBinanceClient([])
        fake.fetch_klines("BTCUSDT", "1h")
        fake.fetch_klines("ETHUSDT", "4h", limit=500)

        assert len(fake.calls) == 2
        assert fake.calls[1] == ("ETHUSDT", "4h", 500)
