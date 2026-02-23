"""Tests for technical indicator pure functions."""

import pytest
from internal.analysis.indicators import sma, ema, rsi, macd, stochastic


# ── SMA ──────────────────────────────────────────────────────────

class TestSMA:
    def test_basic(self):
        assert sma([1, 2, 3, 4, 5], 3) == pytest.approx(4.0)  # (3+4+5)/3

    def test_full_period(self):
        assert sma([10, 20, 30], 3) == pytest.approx(20.0)

    def test_insufficient_data(self):
        assert sma([1, 2], 3) is None

    def test_empty(self):
        assert sma([], 3) is None

    def test_period_one(self):
        assert sma([5, 10, 15], 1) == pytest.approx(15.0)


# ── EMA ──────────────────────────────────────────────────────────

class TestEMA:
    def test_matches_sma_when_exact_period(self):
        """EMA with exactly `period` data points equals SMA (just the seed)."""
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        assert ema(data, 5) == pytest.approx(sma(data, 5))

    def test_manual_computation(self):
        # period=3, mult=2/4=0.5
        # seed = (1+2+3)/3 = 2.0
        # step 4: (4 - 2.0)*0.5 + 2.0 = 3.0
        # step 5: (5 - 3.0)*0.5 + 3.0 = 4.0
        assert ema([1, 2, 3, 4, 5], 3) == pytest.approx(4.0)

    def test_insufficient_data(self):
        assert ema([1, 2], 3) is None

    def test_empty(self):
        assert ema([], 1) is None


# ── RSI ──────────────────────────────────────────────────────────

class TestRSI:
    def test_all_gains(self):
        # Monotonically increasing → RSI = 100
        closes = list(range(20))  # 0,1,2,...,19
        assert rsi(closes, 14) == pytest.approx(100.0)

    def test_all_losses(self):
        # Monotonically decreasing → RSI ≈ 0
        closes = list(range(20, 0, -1))  # 20,19,...,1
        result = rsi(closes, 14)
        assert result is not None
        assert result < 1.0  # very close to 0

    def test_insufficient_data(self):
        assert rsi([1, 2, 3], 14) is None

    def test_range(self):
        # RSI should always be 0-100
        closes = [100, 102, 99, 101, 97, 103, 98, 105, 96, 104,
                  95, 106, 93, 107, 92, 108]
        result = rsi(closes, 14)
        assert result is not None
        assert 0 <= result <= 100


# ── MACD ─────────────────────────────────────────────────────────

class TestMACD:
    def test_insufficient_data(self):
        assert macd([1.0] * 10) == (None, None, None)

    def test_macd_no_signal(self):
        # 27 data points: enough for 1 MACD value but not 9 for signal
        data = list(range(1, 28))
        line, sig, hist = macd([float(x) for x in data])
        assert line is not None
        assert sig is None
        assert hist is None

    def test_full_macd(self):
        # 50 data points — should produce all three values
        data = [float(x) for x in range(1, 51)]
        line, sig, hist = macd(data)
        assert line is not None
        assert sig is not None
        assert hist is not None
        assert hist == pytest.approx(line - sig)

    def test_uptrend_positive_macd(self):
        # Strong uptrend → fast EMA > slow EMA → positive MACD line
        data = [float(i) for i in range(100)]
        line, _, _ = macd(data)
        assert line is not None
        assert line > 0


# ── Stochastic ───────────────────────────────────────────────────

class TestStochastic:
    def test_basic(self):
        # 14 bars, close at highest → %K = 100
        highs = [10.0] * 13 + [20.0]
        lows = [5.0] * 14
        closes = [7.0] * 13 + [20.0]
        k, d = stochastic(highs, lows, closes)
        assert k == pytest.approx(100.0)

    def test_at_lowest(self):
        # Close at lowest → %K = 0
        highs = [20.0] * 14
        lows = [5.0] * 14
        closes = [10.0] * 13 + [5.0]
        k, d = stochastic(highs, lows, closes)
        assert k == pytest.approx(0.0)

    def test_midpoint(self):
        highs = [100.0] * 20
        lows = [0.0] * 20
        closes = [50.0] * 20
        k, d = stochastic(highs, lows, closes)
        assert k == pytest.approx(50.0)
        assert d == pytest.approx(50.0)

    def test_flat_market(self):
        # All same price → %K = 50 (special case)
        highs = [10.0] * 14
        lows = [10.0] * 14
        closes = [10.0] * 14
        k, d = stochastic(highs, lows, closes)
        assert k == pytest.approx(50.0)

    def test_insufficient_data(self):
        assert stochastic([1.0] * 5, [1.0] * 5, [1.0] * 5) == (None, None)

    def test_pct_d_is_sma_of_k(self):
        # With enough data, %D should be average of recent %K values
        highs = [100.0] * 20
        lows = [0.0] * 20
        closes = [50.0] * 20
        k, d = stochastic(highs, lows, closes)
        assert d is not None
        # All %K values are 50 → %D should also be 50
        assert d == pytest.approx(50.0)
