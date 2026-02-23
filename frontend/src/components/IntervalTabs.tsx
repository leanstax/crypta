const INTERVALS = ["1h", "4h", "1d"];

interface Props {
  selected: string;
  onChange: (interval: string) => void;
}

export default function IntervalTabs({ selected, onChange }: Props) {
  return (
    <div style={{ display: "flex", gap: 4 }}>
      {INTERVALS.map((iv) => (
        <button
          key={iv}
          onClick={() => onChange(iv)}
          style={{
            padding: "6px 16px",
            fontWeight: selected === iv ? 700 : 400,
            backgroundColor: selected === iv ? "#1a73e8" : "#e0e0e0",
            color: selected === iv ? "#fff" : "#333",
            border: "none",
            borderRadius: 4,
            cursor: "pointer",
          }}
        >
          {iv}
        </button>
      ))}
    </div>
  );
}
