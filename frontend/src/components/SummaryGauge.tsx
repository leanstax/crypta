import type { SignalSummary } from "../api/types";
import SignalBadge from "./SignalBadge";

interface Props {
  label: string;
  summary: SignalSummary;
}

export default function SummaryGauge({ label, summary }: Props) {
  const total = summary.buy + summary.sell + summary.neutral;
  return (
    <div
      style={{
        border: "1px solid #ddd",
        borderRadius: 8,
        padding: 16,
        textAlign: "center",
        minWidth: 160,
      }}
    >
      <div style={{ fontSize: 14, color: "#666", marginBottom: 8 }}>{label}</div>
      <SignalBadge signal={summary.overall} />
      <div style={{ marginTop: 12, display: "flex", justifyContent: "center", gap: 16, fontSize: 13 }}>
        <span style={{ color: "#28a745" }}>Buy {summary.buy}</span>
        <span style={{ color: "#6c757d" }}>Neutral {summary.neutral}</span>
        <span style={{ color: "#dc3545" }}>Sell {summary.sell}</span>
      </div>
      {total > 0 && (
        <div
          style={{
            display: "flex",
            height: 6,
            borderRadius: 3,
            overflow: "hidden",
            marginTop: 8,
          }}
        >
          <div style={{ flex: summary.buy, backgroundColor: "#28a745" }} />
          <div style={{ flex: summary.neutral, backgroundColor: "#6c757d" }} />
          <div style={{ flex: summary.sell, backgroundColor: "#dc3545" }} />
        </div>
      )}
    </div>
  );
}
