import type { Signal } from "../api/types";

const SIGNAL_COLORS: Record<Signal, string> = {
  "Strong Buy": "#0d6e3a",
  Buy: "#28a745",
  Neutral: "#6c757d",
  Sell: "#dc3545",
  "Strong Sell": "#8b1a1a",
};

export default function SignalBadge({ signal }: { signal: Signal }) {
  return (
    <span
      style={{
        backgroundColor: SIGNAL_COLORS[signal],
        color: "#fff",
        padding: "2px 8px",
        borderRadius: 4,
        fontSize: 12,
        fontWeight: 600,
      }}
    >
      {signal}
    </span>
  );
}
