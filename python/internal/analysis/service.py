"""Indicator service — orchestrates indicator computation, signal classification, and summary."""

from __future__ import annotations

from internal.binance.model import Candle
from internal.analysis.indicators import sma, ema, rsi, macd, stochastic

SIGNAL_BUY = "Buy"
SIGNAL_SELL = "Sell"
SIGNAL_NEUTRAL = "Neutral"
SIGNAL_STRONG_BUY = "Strong Buy"
SIGNAL_STRONG_SELL = "Strong Sell"

MA_PERIODS = [10, 20, 30, 50, 100, 200]


class IndicatorService:
    def analyze(self, candles: list[Candle]) -> dict:
        """Compute all indicators and return structured result. Pure computation, no I/O."""
        closes = [c.close for c in candles]
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]
        price = closes[-1]
        timestamp = candles[-1].timestamp

        # Moving Averages
        moving_averages = []
        ma_signals: list[str] = []
        for period in MA_PERIODS:
            sma_val = sma(closes, period)
            ema_val = ema(closes, period)
            sma_sig = _signal_from_ma(price, sma_val)
            ema_sig = _signal_from_ma(price, ema_val)
            ma_signals.extend([sma_sig, ema_sig])
            moving_averages.append({
                "period": period,
                "sma": round(sma_val, 2) if sma_val is not None else None,
                "sma_signal": sma_sig,
                "ema": round(ema_val, 2) if ema_val is not None else None,
                "ema_signal": ema_sig,
            })

        # Oscillators
        rsi_val = rsi(closes)
        rsi_sig = _signal_from_rsi(rsi_val)

        macd_line, macd_sig_line, _ = macd(closes)
        macd_sig = _signal_from_macd(macd_line, macd_sig_line)

        stoch_k, _ = stochastic(highs, lows, closes)
        stoch_sig = _signal_from_stoch(stoch_k)

        oscillators = [
            {"name": "RSI(14)", "value": round(rsi_val, 2) if rsi_val is not None else None, "signal": rsi_sig},
            {"name": "MACD(12,26,9)", "value": round(macd_line, 2) if macd_line is not None else None, "signal": macd_sig},
            {"name": "Stochastic(14,3,3)", "value": round(stoch_k, 2) if stoch_k is not None else None, "signal": stoch_sig},
        ]
        osc_signals = [rsi_sig, macd_sig, stoch_sig]

        return {
            "price": price,
            "timestamp": timestamp,
            "moving_averages": moving_averages,
            "ma_summary": _summarize(ma_signals),
            "oscillators": oscillators,
            "osc_summary": _summarize(osc_signals),
            "overall": _summarize(ma_signals + osc_signals),
        }


def _signal_from_ma(price: float, ma_val: float | None) -> str:
    if ma_val is None:
        return SIGNAL_NEUTRAL
    return SIGNAL_BUY if price > ma_val else SIGNAL_SELL


def _signal_from_rsi(val: float | None) -> str:
    if val is None:
        return SIGNAL_NEUTRAL
    if val > 70:
        return SIGNAL_SELL
    if val < 30:
        return SIGNAL_BUY
    return SIGNAL_NEUTRAL


def _signal_from_macd(macd_val: float | None, sig_val: float | None) -> str:
    if macd_val is None or sig_val is None:
        return SIGNAL_NEUTRAL
    return SIGNAL_BUY if macd_val > sig_val else SIGNAL_SELL


def _signal_from_stoch(k: float | None) -> str:
    if k is None:
        return SIGNAL_NEUTRAL
    if k > 80:
        return SIGNAL_SELL
    if k < 20:
        return SIGNAL_BUY
    return SIGNAL_NEUTRAL


def _summarize(signals: list[str]) -> dict:
    buy = sum(1 for s in signals if s == SIGNAL_BUY)
    sell = sum(1 for s in signals if s == SIGNAL_SELL)
    neutral = sum(1 for s in signals if s == SIGNAL_NEUTRAL)
    total = len(signals)

    if total > 0 and buy > total * 0.6:
        overall = SIGNAL_STRONG_BUY
    elif buy > sell:
        overall = SIGNAL_BUY
    elif total > 0 and sell > total * 0.6:
        overall = SIGNAL_STRONG_SELL
    elif sell > buy:
        overall = SIGNAL_SELL
    else:
        overall = SIGNAL_NEUTRAL

    return {"buy": buy, "sell": sell, "neutral": neutral, "overall": overall}
