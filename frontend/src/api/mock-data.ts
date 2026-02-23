import type { AnalysisResult, HealthResult } from "./types";

export const MOCK_SYMBOLS = ["BTCUSDT", "ETHUSDT", "PAXGUSDT"];

export const MOCK_ANALYSIS: AnalysisResult = {
  symbol: "BTCUSDT",
  interval: "1h",
  price: 65068.60,
  timestamp: "2026-02-23T05:00:00Z",
  moving_averages: [
    { period: 10, sma: 66108.67, sma_signal: "Sell", ema: 65807.70, ema_signal: "Sell" },
    { period: 20, sma: 66900.65, sma_signal: "Sell", ema: 66526.63, ema_signal: "Sell" },
    { period: 30, sma: 67218.41, sma_signal: "Sell", ema: 66893.52, ema_signal: "Sell" },
    { period: 50, sma: 67637.03, sma_signal: "Sell", ema: 67228.80, ema_signal: "Sell" },
    { period: 100, sma: 68142.19, sma_signal: "Sell", ema: 67750.44, ema_signal: "Sell" },
    { period: 200, sma: 64850.32, sma_signal: "Buy", ema: 66312.91, ema_signal: "Sell" },
  ],
  ma_summary: { buy: 1, sell: 11, neutral: 0, overall: "Strong Sell" },
  oscillators: [
    { name: "RSI(14)", value: 27.79, signal: "Buy" },
    { name: "MACD(12,26,9)", value: -778.54, signal: "Sell" },
    { name: "Stochastic(14,3,3)", value: 22.48, signal: "Neutral" },
  ],
  osc_summary: { buy: 1, sell: 1, neutral: 1, overall: "Neutral" },
  overall: { buy: 2, sell: 12, neutral: 1, overall: "Strong Sell" },
};

export const MOCK_HEALTH: HealthResult = {
  status: "ok",
  last_sync: "2026-02-23T05:00:00Z",
};
