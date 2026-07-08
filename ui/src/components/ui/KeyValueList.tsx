import type { ReactNode } from "react";

export interface KeyValueItem {
  label: string;
  value: ReactNode;
}

/** Compact responsive definition list for resource detail panes. */
export function KeyValueList({ items }: { items: KeyValueItem[] }) {
  return (
    <dl className="kv">
      {items.map((item) => (
        <div key={item.label} style={{ display: "contents" }}>
          <dt>{item.label}</dt>
          <dd>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

function humanLabel(key: string): string {
  return key
    .split("_")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function StructuredValue({ value }: { value: unknown }) {
  if (Array.isArray(value)) {
    const items = value.filter((item) => item !== null && item !== "");
    if (items.length === 0) {
      return <span>-</span>;
    }
    return (
      <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
        {items.map((item, index) => (
          <li key={index}>
            <StructuredValue value={item} />
          </li>
        ))}
      </ul>
    );
  }

  if (value && typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>).filter(
      ([, item]) => item !== null && item !== "",
    );
    if (entries.length === 0) {
      return <span>-</span>;
    }
    return (
      <dl className="kv kv--nested">
        {entries.map(([key, item]) => (
          <div key={key} style={{ display: "contents" }}>
            <dt>{humanLabel(key)}</dt>
            <dd>
              <StructuredValue value={item} />
            </dd>
          </div>
        ))}
      </dl>
    );
  }

  return <span>{String(value ?? "-") || "-"}</span>;
}

export function StructuredKeyValueList({ data }: { data: Record<string, unknown> }) {
  const entries = Object.entries(data).filter(([, value]) => value !== null && value !== "");
  return (
    <dl className="kv">
      {entries.map(([key, value]) => (
        <div key={key} style={{ display: "contents" }}>
          <dt>{humanLabel(key)}</dt>
          <dd className="prewrap">
            <StructuredValue value={value} />
          </dd>
        </div>
      ))}
    </dl>
  );
}
