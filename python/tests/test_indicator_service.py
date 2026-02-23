"""Tests for IndicatorService."""

import pytest
from internal.binance.model import Candle
from internal.analysis.service import IndicatorService, MA_PERIODS


def _make_candles(closes, highs=None, lows=None, base_ts=1700000000000):
    """Helper to build Candle list from close prices."""
    if highs is None:
        highs = [c + 10 for c in closes]
    if lows is None:
        lows = [c - 10 for c in closes]
    return [
        Candle(
            timestamp=base_ts + i * 3600000,
            open=c,
            high=h,
            low=lo,
            close=c,
            volume=100.0,
        )
        for i, (c, h, lo) in enumerate(zip(closes, highs, lows))
    ]


class TestAnalyzeStructure:
    def test_returns_all_fields(self):
        candles = _make_candles([float(i) for i in range(1, 201)])
        svc = IndicatorService()
        result = svc.analyze(candles)

        assert "price" in result
        assert "timestamp" in result
        assert "moving_averages" in result
        assert "ma_summary" in result
        assert "oscillators" in result
        assert "osc_summary" in result
        assert "overall" in result

    def test_ma_periods(self):
        candles = _make_candles([float(i) for i in range(1, 201)])
        result = IndicatorService().analyze(candles)
        periods = [ma["period"] for ma in result["moving_averages"]]
        assert periods == MA_PERIODS

    def test_ma_entry_fields(self):
        candles = _make_candles([float(i) for i in range(1, 201)])
        result = IndicatorService().analyze(candles)
        for ma in result["moving_averages"]:
            assert "period" in ma
            assert "sma" in ma
            assert "sma_signal" in ma
            assert "ema" in ma
            assert "ema_signal" in ma

    def test_oscillator_names(self):
        candles = _make_candles([float(i) for i in range(1, 201)])
        result = IndicatorService().analyze(candles)
        names = [o["name"] for o in result["oscillators"]]
        assert names == ["RSI(14)", "MACD(12,26,9)", "Stochastic(14,3,3)"]

    def test_summary_fields(self):
        candles = _make_candles([float(i) for i in range(1, 201)])
        result = IndicatorService().analyze(candles)
        for key in ["ma_summary", "osc_summary", "overall"]:
            s = result[key]
            assert "buy" in s
            assert "sell" in s
            assert "neutral" in s
            assert "overall" in s


class TestSignalLogic:
    def test_price_above_all_mas_gives_buy(self):
        """Price way above all historical → all MA signals should be Buy."""
        # Start low, end very high so price > all MAs
        closes = [100.0] * 200
        closes[-1] = 10000.0  # current price way above all averages
        candles = _make_candles(closes)
        result = IndicatorService().analyze(candles)

        for ma in result["moving_averages"]:
            assert ma["sma_signal"] == "Buy"
            assert ma["ema_signal"] == "Buy"

    def test_price_below_all_mas_gives_sell(self):
        """Price way below all historical → all MA signals should be Sell."""
        closes = [10000.0] * 200
        closes[-1] = 1.0
        candles = _make_candles(closes)
        result = IndicatorService().analyze(candles)

        for ma in result["moving_averages"]:
            assert ma["sma_signal"] == "Sell"
            assert ma["ema_signal"] == "Sell"

    def test_rsi_overbought_gives_sell(self):
        """Monotonically increasing prices → RSI near 100 → Buy (< 30 is Buy, > 70 is Sell)."""
        closes = [float(i) for i in range(1, 201)]
        candles = _make_candles(closes)
        result = IndicatorService().analyze(candles)
        rsi_osc = result["oscillators"][0]
        assert rsi_osc["name"] == "RSI(14)"
        # Monotonically increasing → RSI = 100 → Sell signal
        assert rsi_osc["signal"] == "Sell"

    def test_rsi_oversold_gives_buy(self):
        """Monotonically decreasing prices → RSI near 0 → Buy."""
        closes = [float(i) for i in range(200, 0, -1)]
        candles = _make_candles(closes)
        result = IndicatorService().analyze(candles)
        rsi_osc = result["oscillators"][0]
        assert rsi_osc["signal"] == "Buy"


class TestSummaryAggregation:
    def test_strong_buy(self):
        """If > 60% of signals are Buy → Strong Buy."""
        from internal.analysis.service import _summarize, SIGNAL_BUY, SIGNAL_SELL, SIGNAL_NEUTRAL
        signals = [SIGNAL_BUY] * 10 + [SIGNAL_SELL] * 2 + [SIGNAL_NEUTRAL] * 0
        result = _summarize(signals)
        assert result["buy"] == 10
        assert result["sell"] == 2
        assert result["neutral"] == 0
        assert result["overall"] == "Strong Buy"

    def test_neutral_when_tied(self):
        from internal.analysis.service import _summarize, SIGNAL_BUY, SIGNAL_SELL, SIGNAL_NEUTRAL
        signals = [SIGNAL_BUY] * 5 + [SIGNAL_SELL] * 5 + [SIGNAL_NEUTRAL] * 2
        result = _summarize(signals)
        assert result["overall"] == "Neutral"

    def test_strong_sell(self):
        from internal.analysis.service import _summarize, SIGNAL_BUY, SIGNAL_SELL
        signals = [SIGNAL_SELL] * 10 + [SIGNAL_BUY] * 2
        result = _summarize(signals)
        assert result["overall"] == "Strong Sell"

    def test_buy(self):
        from internal.analysis.service import _summarize, SIGNAL_BUY, SIGNAL_SELL, SIGNAL_NEUTRAL
        signals = [SIGNAL_BUY] * 5 + [SIGNAL_SELL] * 3 + [SIGNAL_NEUTRAL] * 4
        result = _summarize(signals)
        assert result["overall"] == "Buy"

    def test_sell(self):
        from internal.analysis.service import _summarize, SIGNAL_BUY, SIGNAL_SELL, SIGNAL_NEUTRAL
        signals = [SIGNAL_SELL] * 5 + [SIGNAL_BUY] * 3 + [SIGNAL_NEUTRAL] * 4
        result = _summarize(signals)
        assert result["overall"] == "Sell"


class TestInsufficientData:
    def test_short_candles_still_works(self):
        """With < 200 candles, short MAs compute, long ones are None."""
        candles = _make_candles([float(i) for i in range(1, 16)])  # only 15 candles
        result = IndicatorService().analyze(candles)

        # SMA(10) should compute, SMA(20+) should be None
        ma_by_period = {ma["period"]: ma for ma in result["moving_averages"]}
        assert ma_by_period[10]["sma"] is not None
        assert ma_by_period[20]["sma"] is None
        assert ma_by_period[50]["sma"] is None
        assert ma_by_period[200]["sma"] is None

    def test_minimal_candles(self):
        """Even 1 candle should not crash."""
        candles = _make_candles([100.0])
        result = IndicatorService().analyze(candles)
        assert result["price"] == 100.0
        # All MAs should be None (need at least period=10)
        for ma in result["moving_averages"]:
            assert ma["sma"] is None
            assert ma["ema"] is None
