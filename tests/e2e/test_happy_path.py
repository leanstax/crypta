"""
E2E happy path: collector fetches real Binance data → analyzer computes → server returns valid analysis.

Requires: docker compose -f docker-compose.test.yml up -d
Run: pytest tests/e2e/test_happy_path.py -v
"""

import requests
import time

SERVER = "http://localhost:8080"


def wait_for_data(symbol="BTCUSDT", interval="1h", timeout=120):
    """Poll server until analysis data is available."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = requests.get(f"{SERVER}/api/analysis/{symbol}", params={"interval": interval})
            if resp.status_code == 200:
                data = resp.json()
                if data.get("moving_averages"):
                    return data
        except requests.ConnectionError:
            pass
        time.sleep(5)
    raise TimeoutError(f"No data for {symbol} after {timeout}s")


def test_analysis_has_moving_averages():
    data = wait_for_data()
    assert len(data["moving_averages"]) == 6  # periods: 10,20,30,50,100,200
    for ma in data["moving_averages"]:
        assert "sma" in ma
        assert "ema" in ma
        assert ma["sma_signal"] in ["Buy", "Sell", "Neutral"]
        assert ma["ema_signal"] in ["Buy", "Sell", "Neutral"]


def test_analysis_has_oscillators():
    data = wait_for_data()
    assert len(data["oscillators"]) == 3  # RSI, MACD, Stochastic
    for osc in data["oscillators"]:
        assert "name" in osc
        assert "value" in osc
        assert osc["signal"] in ["Buy", "Sell", "Neutral"]


def test_analysis_has_summaries():
    data = wait_for_data()
    for key in ["ma_summary", "osc_summary", "overall"]:
        summary = data[key]
        assert "buy" in summary
        assert "sell" in summary
        assert "neutral" in summary
        assert summary["overall"] in ["Strong Buy", "Buy", "Neutral", "Sell", "Strong Sell"]
        assert summary["buy"] + summary["sell"] + summary["neutral"] > 0


def test_analysis_has_price_and_metadata():
    data = wait_for_data()
    assert data["symbol"] == "BTCUSDT"
    assert data["interval"] == "1h"
    assert data["price"] > 0
    assert "timestamp" in data
