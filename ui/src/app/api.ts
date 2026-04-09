const API_PREFIX = "/api/v1";

type ApiEnvelope<T> = {
  data: T;
};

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

  private async request<T>(path: string, init: RequestInit): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init.headers ?? {}),
      },
    });

    if (!response.ok) {
      throw new Error(`API request failed: ${response.status}`);
    }

    const contentType = response.headers.get("content-type") ?? "";
    if (!contentType.includes("application/json")) {
      throw new Error(`Unexpected response content-type: ${contentType}`);
    }

    const payload: unknown = await response.json();
    if (typeof payload === "object" && payload !== null && "data" in payload) {
      return (payload as ApiEnvelope<T>).data;
    }
    return payload as T;
  }
}

export const apiClient = new ApiClient();
