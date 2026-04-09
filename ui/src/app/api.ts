const API_PREFIX = "/api/v1";

type ApiEnvelope<T> = {
  data: T;
};

type ApiErrorEnvelope = {
  error?: string;
  code?: string;
};

export class ApiClientError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code?: string,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

export class ApiClient {
  constructor(private readonly baseUrl = API_PREFIX) {}

  async get<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "GET" });
  }

  async post<TBody, TResponse>(path: string, body: TBody): Promise<TResponse> {
    return this.request<TResponse>(path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
  }

  async put<TBody, TResponse>(path: string, body: TBody): Promise<TResponse> {
    return this.request<TResponse>(path, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
  }

  async patch<TBody, TResponse>(path: string, body: TBody): Promise<TResponse> {
    return this.request<TResponse>(path, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
  }

  private async request<T>(path: string, init: RequestInit): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init.headers ?? {}),
      },
    });

    if (!response.ok) {
      const contentType = response.headers.get("content-type") ?? "";
      let errorPayload: ApiErrorEnvelope | null = null;

      if (contentType.includes("application/json")) {
        try {
          const payload: unknown = await response.json();
          if (typeof payload === "object" && payload !== null) {
            errorPayload = payload as ApiErrorEnvelope;
          }
        } catch {
          errorPayload = null;
        }
      }

      throw new ApiClientError(
        errorPayload?.error ?? `API request failed: ${response.status}`,
        response.status,
        errorPayload?.code,
      );
    }

    const contentType = response.headers.get("content-type") ?? "";
    if (!contentType.includes("application/json")) {
      throw new Error(`Unexpected response content-type: ${contentType}`);
    }

    const payload: unknown = await response.json();
    if (typeof payload === "object" && payload !== null && "data" in payload) {
      const keys = Object.keys(payload);
      if (keys.length === 1 && keys[0] === "data") {
        return (payload as ApiEnvelope<T>).data;
      }
      return payload as T;
    }
    return payload as T;
  }
}

export const apiClient = new ApiClient();
