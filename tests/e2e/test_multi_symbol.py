"""
E2E multi-symbol: multiple symbols collected, analyzed, and served. Symbols endpoint returns list.

Requires: docker compose -f docker-compose.test.yml up -d
Run: pytest tests/e2e/test_multi_symbol.py -v
"""

import requests
import time

SERVER = "http://localhost:8080"


def wait_for_symbols(expected, timeout=120):
    """Poll server until all expected symbols appear in /api/symbols."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = requests.get(f"{SERVER}/api/symbols")
            if resp.status_code == 200:
                symbols = resp.json().get("symbols", [])
                if all(s in symbols for s in expected):
                    return symbols
        except requests.ConnectionError:
            pass
        time.sleep(5)
    raise TimeoutError(f"Expected symbols {expected} not found after {timeout}s")


def wait_for_analysis(symbol, interval="1h", timeout=120):
    """Poll server until analysis data is available for a symbol."""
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


def test_symbols_endpoint_returns_list():
    symbols = wait_for_symbols(["BTCUSDT"])
    assert isinstance(symbols, list)
    assert "BTCUSDT" in symbols


def test_multiple_symbols_have_analysis():
    # Config has BTCUSDT, ETHUSDT, PAXGUSDT by default
    symbols = wait_for_symbols(["BTCUSDT", "ETHUSDT"])
    for symbol in ["BTCUSDT", "ETHUSDT"]:
        resp = requests.get(f"{SERVER}/api/analysis/{symbol}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["symbol"] == symbol
        assert data["price"] > 0


def test_different_intervals():
    # Wait for 1h data first (most likely to be ready)
    wait_for_analysis("BTCUSDT", "1h")
    for interval in ["1h", "4h", "1d"]:
        resp = requests.get(f"{SERVER}/api/analysis/BTCUSDT", params={"interval": interval})
        assert resp.status_code == 200
        data = resp.json()
        assert data["interval"] == interval
