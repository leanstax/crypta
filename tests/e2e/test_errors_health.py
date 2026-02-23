import requests

SERVER = "http://localhost:8080"


def test_unknown_symbol_returns_404():
    resp = requests.get(f"{SERVER}/api/analysis/FAKECOIN123")
    assert resp.status_code == 404
    data = resp.json()
    assert "error" in data


def test_unknown_symbol_summary_returns_404():
    resp = requests.get(f"{SERVER}/api/analysis/FAKECOIN123/summary")
    assert resp.status_code == 404


def test_health_endpoint():
    resp = requests.get(f"{SERVER}/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "last_sync" in data


def test_summary_endpoint():
    resp = requests.get(f"{SERVER}/api/analysis/BTCUSDT/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "overall" in data
    assert data["overall"]["overall"] in [
        "Strong Buy", "Buy", "Neutral", "Sell", "Strong Sell"
    ]
    # Summary should NOT have moving_averages/oscillators detail
    assert "moving_averages" not in data or data.get("moving_averages") is None
