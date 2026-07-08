import { API_BASE, ApiError, getStoredToken, http } from "../http";
import type { AssistantReply } from "../types";

export type AssistantStreamEvent =
  | { type: "metadata"; model: string; streaming: string }
  | { type: "thought_delta"; text: string }
  | { type: "answer_delta"; text: string }
  | { type: "final"; reply: AssistantReply }
  | { type: "error"; code: string; message: string; detail?: string };

interface AssistantStreamHandlers {
  onEvent: (event: AssistantStreamEvent) => void;
}

export interface CvBuilderStreamPayload {
  message: string;
  current_question: string;
  current_answer_key: string;
  next_question?: string | null;
  answer_usable: boolean;
  is_last: boolean;
  recent_history: Array<{ role: string; text: string }>;
}

function parseSseEvent(raw: string): AssistantStreamEvent | null {
  const lines = raw.split(/\r?\n/);
  const eventLine = lines.find((line) => line.startsWith("event:"));
  const dataLines = lines
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.slice("data:".length).trimStart());
  if (!eventLine || dataLines.length === 0) {
    return null;
  }
  const event = eventLine.slice("event:".length).trim();
  const payload = JSON.parse(dataLines.join("\n")) as Record<string, unknown>;
  if (event === "final") {
    return { type: "final", reply: payload as unknown as AssistantReply };
  }
  if (event === "metadata") {
    return {
      type: "metadata",
      model: String(payload.model ?? ""),
      streaming: String(payload.streaming ?? ""),
    };
  }
  if (event === "thought_delta" || event === "answer_delta") {
    return { type: event, text: String(payload.text ?? "") };
  }
  if (event === "error") {
    return {
      type: "error",
      code: String(payload.code ?? "LLM_STREAM_ERROR"),
      message: String(payload.message ?? "Le moteur IA FastJob est indisponible."),
      detail: typeof payload.detail === "string" ? payload.detail : undefined,
    };
  }
  return null;
}

async function respondStream(
  message: string,
  handlers: AssistantStreamHandlers,
): Promise<void> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  const token = getStoredToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}/assistant/respond-stream`, {
      method: "POST",
      headers,
      body: JSON.stringify({ message }),
    });
  } catch {
    throw new ApiError(0, "Serveur injoignable. Verifiez que FastJob est demarre.", null);
  }
  if (!response.ok || !response.body) {
    throw new ApiError(
      response.status,
      `Le moteur IA FastJob est indisponible (HTTP ${response.status}).`,
      null,
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split(/\n\n/);
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      const parsed = parseSseEvent(frame.trim());
      if (parsed) {
        handlers.onEvent(parsed);
      }
    }
  }
  buffer += decoder.decode();
  const trailing = parseSseEvent(buffer.trim());
  if (trailing) {
    handlers.onEvent(trailing);
  }
}

async function respondCvBuilderStream(
  payload: CvBuilderStreamPayload,
  handlers: AssistantStreamHandlers,
): Promise<void> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  const token = getStoredToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}/assistant/cv-builder/respond-stream`, {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(0, "Serveur injoignable. Verifiez que FastJob est demarre.", null);
  }
  if (!response.ok || !response.body) {
    throw new ApiError(
      response.status,
      `Le moteur IA FastJob est indisponible (HTTP ${response.status}).`,
      null,
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split(/\n\n/);
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      const parsed = parseSseEvent(frame.trim());
      if (parsed) {
        handlers.onEvent(parsed);
      }
    }
  }
  buffer += decoder.decode();
  const trailing = parseSseEvent(buffer.trim());
  if (trailing) {
    handlers.onEvent(trailing);
  }
}

export const assistantApi = {
  bootstrap: () => http.get<AssistantReply>("/assistant/bootstrap"),
  respond: (message: string) =>
    http.post<AssistantReply>("/assistant/respond", { message }),
  respondStream,
  respondCvBuilderStream,
};
