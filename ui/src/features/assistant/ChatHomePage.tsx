import { useEffect, useMemo, useState } from "react";
import { assistantApi } from "../../api/endpoints/assistant";
import type { AssistantReply, AssistantWidget } from "../../api/types";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAction } from "../../hooks/useAction";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import { AssistantWidgetRenderer } from "./widgets/AssistantWidgetRenderer";

let seq = 0;
const nextId = () => `assistant-${++seq}`;
const STORAGE_VERSION = 1;

interface StoredTurn {
  id: string;
  role: "agent" | "user";
  text?: string;
  widgets?: AssistantWidget[];
}

interface StoredConversation {
  version: number;
  userId: number;
  suggestions: string[];
  turns: StoredTurn[];
}

function storageKey(userId: number): string {
  return `fastjob.assistant.transcript.v${STORAGE_VERSION}.${userId}`;
}

function turnsToMessages(turns: StoredTurn[]): ChatMessage[] {
  return turns.flatMap((turn) => {
    const items: ChatMessage[] = [];
    if (turn.text) {
      items.push({
        id: turn.id,
        role: turn.role,
        content: turn.text,
      });
    }
    if (turn.role === "agent" && Array.isArray(turn.widgets)) {
      for (const widget of turn.widgets) {
        items.push({
          id: nextId(),
          role: "agent",
          widget: true,
          content: <AssistantWidgetRenderer widget={widget} />,
        });
      }
    }
    return items;
  });
}

function replyToTurn(reply: AssistantReply): StoredTurn {
  return {
    id: nextId(),
    role: "agent",
    text: reply.reply,
    widgets: reply.widgets || [],
  };
}

function loadConversation(userId: number): StoredConversation | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(storageKey(userId));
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

function saveConversation(userId: number, turns: StoredTurn[], suggestions: string[]): void {
  if (typeof window === "undefined") {
    return;
  }
  const payload: StoredConversation = {
    version: STORAGE_VERSION,
    userId,
    turns,
    suggestions,
  };
  window.localStorage.setItem(storageKey(userId), JSON.stringify(payload));
}

export function ChatHomePage() {
  const { me, status } = useAuth();
  const { notify } = useToast();
  const [turns, setTurns] = useState<StoredTurn[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [bootstrapping, setBootstrapping] = useState(false);
  const userId = me?.user_id ?? null;

  const respond = useAction(
    (message: string) => assistantApi.respond(message),
    {
      onSuccess: (reply) => {
        setTurns((current) => [...current, replyToTurn(reply)]);
        setSuggestions(reply.suggestions || []);
      },
      onError: (error) => {
        notify(error.message, "error");
        setTurns((current) => [
          ...current,
          {
            id: nextId(),
            role: "agent",
            text:
              "Je n'ai pas pu traiter votre demande tout de suite. Le serveur a renvoye une erreur exploitable dans les diagnostics.",
          },
        ]);
      },
    },
  );

  useEffect(() => {
    if (status !== "authenticated" || userId == null) {
      setTurns([]);
      setSuggestions([]);
      setBootstrapping(false);
      return;
    }
    const cached = loadConversation(userId);
    if (cached) {
      setTurns(cached.turns);
      setSuggestions(cached.suggestions);
      return;
    }

    let active = true;
    setBootstrapping(true);
    void assistantApi
      .bootstrap()
      .then((reply) => {
        if (!active) {
          return;
        }
        setTurns([replyToTurn(reply)]);
        setSuggestions(reply.suggestions || []);
      })
      .catch((error: { message?: string }) => {
        if (!active) {
          return;
        }
        notify(error.message || "Impossible de charger l'assistant", "error");
      })
      .finally(() => {
        if (active) {
          setBootstrapping(false);
        }
      });

    return () => {
      active = false;
    };
  }, [notify, status, userId]);

  useEffect(() => {
    if (userId == null || turns.length === 0) {
      return;
    }
    saveConversation(userId, turns, suggestions);
  }, [suggestions, turns, userId]);

  const messages = useMemo(() => turnsToMessages(turns), [turns]);

  const handleSend = (text: string) => {
    const userTurn: StoredTurn = {
      id: nextId(),
      role: "user",
      text,
    };
    setTurns((current) => [...current, userTurn]);
    void respond.run(text);
  };

  return (
    <ChatConversation
      variant="page"
      messages={messages}
      onSend={handleSend}
      pending={bootstrapping || respond.pending}
      suggestions={suggestions}
      placeholder="Dites-moi ce que vous voulez reprendre ou deleguer..."
      hint="Parlez a FastJob comme a votre agent: CV, profil, offres, candidatures, auto-pilote, statistiques."
      disabled={status !== "authenticated"}
    />
  );
}
