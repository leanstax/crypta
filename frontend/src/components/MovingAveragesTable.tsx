import type { MovingAverage } from "../api/types";
import SignalBadge from "./SignalBadge";

interface Props {
  data: MovingAverage[];
}

export default function MovingAveragesTable({ data }: Props) {
  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr style={{ borderBottom: "2px solid #ddd", textAlign: "left" }}>
          <th style={{ padding: 8 }}>Period</th>
          <th style={{ padding: 8 }}>SMA</th>
          <th style={{ padding: 8 }}>Signal</th>
          <th style={{ padding: 8 }}>EMA</th>
          <th style={{ padding: 8 }}>Signal</th>
        </tr>
      </thead>
      <tbody>
        {data.map((ma) => (
          <tr key={ma.period} style={{ borderBottom: "1px solid #eee" }}>
            <td style={{ padding: 8 }}>{ma.period}</td>
            <td style={{ padding: 8 }}>{ma.sma?.toFixed(2) ?? "—"}</td>
            <td style={{ padding: 8 }}>
              <SignalBadge signal={ma.sma_signal} />
            </td>
            <td style={{ padding: 8 }}>{ma.ema?.toFixed(2) ?? "—"}</td>
            <td style={{ padding: 8 }}>
              <SignalBadge signal={ma.ema_signal} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
