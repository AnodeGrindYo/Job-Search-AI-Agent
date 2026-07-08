import type { AssistantWidget } from "../../api/types";

const STORAGE_VERSION = 5;
export const ASSISTANT_CONVERSATION_CHANGED = "fastjob:assistant-conversation-changed";

export interface StoredTurn {
  id: string;
  role: "agent" | "user";
  text?: string;
  thought?: string;
  widgets?: AssistantWidget[];
}

export interface StoredConversation {
  version: number;
  userId: number;
  suggestions: string[];
  turns: StoredTurn[];
  cvBuilderActive?: boolean;
  cvBuilderTurnIndex?: number;
}

export function assistantConversationStorageKey(userId: number): string {
  return `fastjob.assistant.transcript.v${STORAGE_VERSION}.${userId}`;
}

export function loadAssistantConversation(userId: number): StoredConversation | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(assistantConversationStorageKey(userId));
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw) as StoredConversation;
    if (
      parsed.version !== STORAGE_VERSION ||
      parsed.userId !== userId ||
      !Array.isArray(parsed.turns) ||
      !Array.isArray(parsed.suggestions)
    ) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function saveAssistantConversation(
  userId: number,
  turns: StoredTurn[],
  suggestions: string[],
  options: {
    cvBuilderActive?: boolean;
    cvBuilderTurnIndex?: number;
  } = {},
): void {
  if (typeof window === "undefined") {
    return;
  }
  const payload: StoredConversation = {
    version: STORAGE_VERSION,
    userId,
    turns,
    suggestions,
    cvBuilderActive: options.cvBuilderActive,
    cvBuilderTurnIndex: options.cvBuilderTurnIndex,
  };
  window.localStorage.setItem(
    assistantConversationStorageKey(userId),
    JSON.stringify(payload),
  );
  window.dispatchEvent(
    new CustomEvent(ASSISTANT_CONVERSATION_CHANGED, {
      detail: { userId },
    }),
  );
}

export function clearAssistantConversation(userId: number): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.removeItem(assistantConversationStorageKey(userId));
  window.dispatchEvent(
    new CustomEvent(ASSISTANT_CONVERSATION_CHANGED, {
      detail: { userId },
    }),
  );
}
