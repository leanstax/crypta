export type Signal = "Strong Buy" | "Buy" | "Neutral" | "Sell" | "Strong Sell";

export interface MovingAverage {
  period: number;
  sma: number | null;
  sma_signal: Signal;
  ema: number | null;
  ema_signal: Signal;
}

export interface Oscillator {
  name: string;
  value: number | null;
  signal: Signal;
}

export interface SignalSummary {
  buy: number;
  sell: number;
  neutral: number;
  overall: Signal;
}

export interface AnalysisResult {
  symbol: string;
  interval: string;
  price: number;
  timestamp: string;
  moving_averages: MovingAverage[];
  ma_summary: SignalSummary;
  oscillators: Oscillator[];
  osc_summary: SignalSummary;
  overall: SignalSummary;
}

export interface HealthResult {
  status: string;
  last_sync: string | null;
}
