interface Props {
  symbols: string[];
  selected: string;
  onChange: (symbol: string) => void;
}

export default function SymbolSelector({ symbols, selected, onChange }: Props) {
  return (
    <select value={selected} onChange={(e) => onChange(e.target.value)}>
      {symbols.map((s) => (
        <option key={s} value={s}>
          {s}
        </option>
      ))}
    </select>
  );
}
