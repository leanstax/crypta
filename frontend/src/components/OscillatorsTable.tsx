import type { Oscillator } from "../api/types";
import SignalBadge from "./SignalBadge";

interface Props {
  data: Oscillator[];
}

export default function OscillatorsTable({ data }: Props) {
  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr style={{ borderBottom: "2px solid #ddd", textAlign: "left" }}>
          <th style={{ padding: 8 }}>Name</th>
          <th style={{ padding: 8 }}>Value</th>
          <th style={{ padding: 8 }}>Signal</th>
        </tr>
      </thead>
      <tbody>
        {data.map((osc) => (
          <tr key={osc.name} style={{ borderBottom: "1px solid #eee" }}>
            <td style={{ padding: 8 }}>{osc.name}</td>
            <td style={{ padding: 8 }}>{osc.value?.toFixed(2) ?? "—"}</td>
            <td style={{ padding: 8 }}>
              <SignalBadge signal={osc.signal} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
