/** Low-level HTTP client: base URL, Bearer token, query/body encoding, errors. */

export const API_BASE = "/api/v1";

const TOKEN_STORAGE_KEY = "fastjob.token";

export function getStoredToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function storeToken(token: string): void {
  window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken(): void {
  window.localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export type QueryParams = Record<
  string,
  string | number | boolean | null | undefined
>;

export class ApiError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, message: string, body: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

function buildUrl(path: string, query?: QueryParams): string {
  const url = path.startsWith("/api") ? path : `${API_BASE}${path}`;
  if (!query) {
    return url;
  }
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null || value === "") {
      continue;
    }
    params.set(key, String(value));
  }
  const encoded = params.toString();
  return encoded ? `${url}?${encoded}` : url;
}

function messageFromRecord(record: Record<string, unknown>): string | null {
  if (typeof record.detail === "string") {
    return record.detail;
  }
  if (Array.isArray(record.detail) && record.detail.length > 0) {
    const first = record.detail[0] as Record<string, unknown>;
    const loc = Array.isArray(first.loc) ? first.loc.join(".") : "";
    return `${loc}: ${String(first.msg ?? "champ invalide")}`;
  }
  if (typeof record.error === "string") {
    return record.error;
  }
  if (typeof record.message === "string") {
    return record.message;
  }
  // Action envelopes (e.g. email send) carry blocking reasons in `problems`/`issues`.
  for (const key of ["problems", "issues", "blocking_reasons", "errors"]) {
    const value = record[key];
    if (Array.isArray(value) && value.length > 0) {
      return value.map((item) => String(item)).join(" · ");
    }
  }
  return null;
}

function extractErrorMessage(status: number, body: unknown): string {
  if (body && typeof body === "object") {
    const record = body as Record<string, unknown>;
    const direct = messageFromRecord(record);
    if (direct) {
      return direct;
    }
    // Many routes wrap the payload (and its error context) inside `data`.
    if (record.data && typeof record.data === "object") {
      const nested = messageFromRecord(record.data as Record<string, unknown>);
      if (nested) {
        return nested;
      }
    }
  }
  return `Erreur HTTP ${status}`;
}

interface RequestOptions {
  query?: QueryParams;
  body?: unknown;
  form?: FormData;
}

async function request<T>(
  method: string,
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getStoredToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let body: BodyInit | undefined;
  if (options.form) {
    body = options.form;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, options.query), {
      method,
      headers,
      body,
    });
  } catch {
    throw new ApiError(0, "Serveur injoignable. Vérifiez que FastJob est démarré.", null);
  }

  const isJson = (response.headers.get("content-type") ?? "").includes("json");
  const payload = isJson ? await response.json().catch(() => null) : await response.text();

  if (!response.ok) {
    throw new ApiError(
      response.status,
      extractErrorMessage(response.status, payload),
      payload,
    );
  }
  return payload as T;
}

/** Fetch a binary/text export with auth, returning the raw Blob. */
export async function requestBlob(
  path: string,
  query?: QueryParams,
): Promise<Blob> {
  const headers: Record<string, string> = {};
  const token = getStoredToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), { headers });
  } catch {
    throw new ApiError(0, "Serveur injoignable. Vérifiez que FastJob est démarré.", null);
  }
  if (!response.ok) {
    const isJson = (response.headers.get("content-type") ?? "").includes("json");
    const payload = isJson ? await response.json().catch(() => null) : null;
    throw new ApiError(
      response.status,
      extractErrorMessage(response.status, payload),
      payload,
    );
  }
  return response.blob();
}

export const http = {
  get: <T>(path: string, query?: QueryParams) =>
    request<T>("GET", path, { query }),
  post: <T>(path: string, body?: unknown, query?: QueryParams) =>
    request<T>("POST", path, { body, query }),
  postForm: <T>(path: string, form: FormData) =>
    request<T>("POST", path, { form }),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, { body }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>("PATCH", path, { body }),
  delete: <T>(path: string) => request<T>("DELETE", path, {}),
};
