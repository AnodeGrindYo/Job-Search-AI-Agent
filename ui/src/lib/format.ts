/** Display formatting helpers (dates, numbers, scores, labels). */

export function formatDate(value: unknown): string {
  if (typeof value !== "string" || !value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleDateString("fr-FR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(value: unknown): string {
  if (typeof value !== "string" || !value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatNumber(value: unknown): string {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "—";
  }
  return value.toLocaleString("fr-FR");
}

export function formatScore(value: unknown): string {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "—";
  }
  return value % 1 === 0 ? String(value) : value.toFixed(2);
}

export function formatPercent(value: unknown): string {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "—";
  }
  const normalized = value > 1 ? value : value * 100;
  return `${Math.round(normalized)} %`;
}

export function asString(value: unknown, fallback = "—"): string {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

export function asNumber(value: unknown): number | null {
  return typeof value === "number" && !Number.isNaN(value) ? value : null;
}

export function asArray<T = unknown>(value: unknown): T[] {
  return Array.isArray(value) ? (value as T[]) : [];
}

export function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

/** Unwrap the API `{data: {...}}` envelope used by detail endpoints. */
export function unwrap(payload: unknown): Record<string, unknown> {
  const record = asRecord(payload);
  return record.data !== undefined ? asRecord(record.data) : record;
}

/** Pick the first array found among usual list envelope keys. */
export function pickList<T = Record<string, unknown>>(
  payload: unknown,
  ...keys: string[]
): T[] {
  if (Array.isArray(payload)) {
    return payload as T[];
  }
  const record = asRecord(payload);
  for (const key of [...keys, "items", "results", "rows", "data"]) {
    if (Array.isArray(record[key])) {
      return record[key] as T[];
    }
  }
  return [];
}

export function truncate(text: string, max = 140): string {
  return text.length > max ? `${text.slice(0, max - 1)}…` : text;
}
