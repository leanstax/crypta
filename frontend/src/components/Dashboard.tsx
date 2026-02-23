import { useEffect, useState, useCallback } from "react";
import type { AnalysisResult } from "../api/types";
import { fetchAnalysis, fetchSymbols } from "../api/client";
import SymbolSelector from "./SymbolSelector";
import IntervalTabs from "./IntervalTabs";
import SummaryGauge from "./SummaryGauge";
import MovingAveragesTable from "./MovingAveragesTable";
import OscillatorsTable from "./OscillatorsTable";

const REFRESH_MS = 30_000;

export default function Dashboard() {
  const [symbols, setSymbols] = useState<string[]>([]);
  const [symbol, setSymbol] = useState("");
  const [interval, setInterval] = useState("1h");
  const [data, setData] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchSymbols()
      .then((s) => {
        setSymbols(s);
        if (s.length > 0 && !symbol) setSymbol(s[0]);
      })
      .catch((e) => setError(e.message));
  }, []);

  const load = useCallback(() => {
    if (!symbol) return;
    fetchAnalysis(symbol, interval)
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(e.message));
  }, [symbol, interval]);

  useEffect(() => {
    load();
    const id = window.setInterval(load, REFRESH_MS);
    return () => window.clearInterval(id);
  }, [load]);

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 24, fontFamily: "system-ui, sans-serif" }}>
      <h1 style={{ fontSize: 24, marginBottom: 16 }}>Crypto Technical Analysis</h1>

      <div style={{ display: "flex", gap: 16, alignItems: "center", marginBottom: 24 }}>
        <SymbolSelector symbols={symbols} selected={symbol} onChange={setSymbol} />
        <IntervalTabs selected={interval} onChange={setInterval} />
      </div>

      {error && <div style={{ color: "#dc3545", marginBottom: 16 }}>Error: {error}</div>}

      {data && (
        <>
          <div style={{ marginBottom: 8, color: "#666", fontSize: 14 }}>
            Price: <strong>${data.price.toLocaleString()}</strong>
            {" · "}
            {new Date(data.timestamp).toLocaleString()}
          </div>

          <div style={{ display: "flex", gap: 16, marginBottom: 24, flexWrap: "wrap" }}>
            <SummaryGauge label="Overall" summary={data.overall} />
            <SummaryGauge label="Moving Averages" summary={data.ma_summary} />
            <SummaryGauge label="Oscillators" summary={data.osc_summary} />
          </div>

          <h2 style={{ fontSize: 18, marginBottom: 8 }}>Moving Averages</h2>
          <MovingAveragesTable data={data.moving_averages} />

          <h2 style={{ fontSize: 18, marginTop: 24, marginBottom: 8 }}>Oscillators</h2>
          <OscillatorsTable data={data.oscillators} />
        </>
      )}
    </div>
  );
}
