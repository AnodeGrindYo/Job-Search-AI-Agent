export interface BarChartItem {
  label: string;
  value: number;
}

interface BarChartProps {
  items: BarChartItem[];
  /** Format the value displayed at the end of each bar. */
  format?: (value: number) => string;
}

/** Dependency-free horizontal bar chart for analytics aggregates. */
export function BarChart({ items, format = String }: BarChartProps) {
  const max = Math.max(...items.map((item) => item.value), 1);

  return (
    <div className="stack-sm" style={{ gap: 10 }}>
      {items.map((item, index) => (
        <div key={`${index}-${item.label}`} className="stack-sm" style={{ gap: 3 }}>
          <div className="row small">
            <span className="truncate" style={{ maxWidth: "70%" }}>
              {item.label}
            </span>
            <span className="spacer" />
            <strong>{format(item.value)}</strong>
          </div>
          <div className="progress">
            <div
              className="progress__fill"
              style={{ width: `${(item.value / max) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
