"""Pure technical indicator functions. No side effects, no I/O."""

from __future__ import annotations


def sma(closes: list[float], period: int) -> float | None:
    """Simple Moving Average over the last *period* closes."""
    if len(closes) < period:
        return None
    return sum(closes[-period:]) / period


def ema(closes: list[float], period: int) -> float | None:
    """Exponential Moving Average. Seeded with SMA, then smoothed."""
    if len(closes) < period:
        return None
    multiplier = 2 / (period + 1)
    value = sum(closes[:period]) / period  # seed with SMA of first *period* values
    for price in closes[period:]:
        value = (price - value) * multiplier + value
    return value


def rsi(closes: list[float], period: int = 14) -> float | None:
    """Relative Strength Index using Wilder's smoothing. Range 0-100."""
    if len(closes) < period + 1:
        return None

    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(0, diff))
        losses.append(max(0, -diff))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def macd(
    closes: list[float],
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[float | None, float | None, float | None]:
    """MACD indicator. Returns (macd_line, signal_line, histogram)."""
    if len(closes) < slow:
        return None, None, None

    mult_fast = 2 / (fast + 1)
    mult_slow = 2 / (slow + 1)

    # Build full EMA series from index 0
    ema_f = sum(closes[:fast]) / fast
    ema_s = sum(closes[:slow]) / slow

    # Advance fast EMA through [fast..slow) so both start at index slow
    for price in closes[fast:slow]:
        ema_f = (price - ema_f) * mult_fast + ema_f

    macd_series: list[float] = []
    for i in range(slow, len(closes)):
        ema_f = (closes[i] - ema_f) * mult_fast + ema_f
        ema_s = (closes[i] - ema_s) * mult_slow + ema_s
        macd_series.append(ema_f - ema_s)

    if not macd_series:
        return None, None, None

    macd_line = macd_series[-1]

    if len(macd_series) < signal:
        return macd_line, None, None

    # Signal line = EMA of MACD series
    sig = sum(macd_series[:signal]) / signal
    mult_sig = 2 / (signal + 1)
    for v in macd_series[signal:]:
        sig = (v - sig) * mult_sig + sig

    return macd_line, sig, macd_line - sig


def stochastic(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    k_period: int = 14,
    d_period: int = 3,
) -> tuple[float | None, float | None]:
    """Stochastic oscillator. Returns (%K, %D). %D = SMA of last d_period %K values."""
    if len(closes) < k_period or len(highs) < k_period or len(lows) < k_period:
        return None, None

    # Compute %K for each window to get enough values for %D
    total_needed = k_period + d_period - 1
    start = max(0, len(closes) - total_needed)
    k_values: list[float] = []

    for end in range(start + k_period, len(closes) + 1):
        window_start = end - k_period
        highest = max(highs[window_start:end])
        lowest = min(lows[window_start:end])
        if highest == lowest:
            k_values.append(50.0)
        else:
            k_values.append(((closes[end - 1] - lowest) / (highest - lowest)) * 100)

    if not k_values:
        return None, None

    pct_k = k_values[-1]

    if len(k_values) < d_period:
        return pct_k, None

    pct_d = sum(k_values[-d_period:]) / d_period
    return pct_k, pct_d
