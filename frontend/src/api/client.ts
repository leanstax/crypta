import type { AnalysisResult, HealthResult } from "./types";
import { MOCK_SYMBOLS, MOCK_ANALYSIS, MOCK_HEALTH } from "./mock-data";

const BASE_URL = import.meta.env.VITE_API_URL || "";
const USE_MOCK = import.meta.env.VITE_MOCK === "true";

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export async function fetchSymbols(): Promise<string[]> {
  if (USE_MOCK) return MOCK_SYMBOLS;
  const data = await fetchJson<{ symbols: string[] }>(`${BASE_URL}/api/symbols`);
  return data.symbols;
}

export async function fetchAnalysis(symbol: string, interval: string): Promise<AnalysisResult> {
  if (USE_MOCK) return MOCK_ANALYSIS;
  return fetchJson<AnalysisResult>(
    `${BASE_URL}/api/analysis/${symbol}?interval=${interval}`
  );
}

export async function fetchHealth(): Promise<HealthResult> {
  if (USE_MOCK) return MOCK_HEALTH;
  return fetchJson<HealthResult>(`${BASE_URL}/api/health`);
}
