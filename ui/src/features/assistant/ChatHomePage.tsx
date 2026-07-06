import { useCallback, useEffect, useMemo, useState } from "react";
import { assistantApi, type AssistantStreamEvent } from "../../api/endpoints/assistant";
import type { AssistantReply } from "../../api/types";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import {
  clearAssistantConversation,
  loadAssistantConversation,
  saveAssistantConversation,
  type StoredTurn,
} from "./conversationStore";
import { AssistantWidgetRenderer } from "./widgets/AssistantWidgetRenderer";

let seq = 0;
const nextId = () => `assistant-${++seq}`;

function turnsToMessages(
  turns: StoredTurn[],
  onRefreshContext: () => void,
): ChatMessage[] {
  return turns.flatMap((turn) => {
    const items: ChatMessage[] = [];
    if (turn.text || turn.thought) {
      items.push({
        id: turn.id,
        role: turn.role,
        content:
          turn.role === "agent" ? (
            <StreamedAgentMessage text={turn.text || ""} thought={turn.thought || ""} />
          ) : (
            turn.text
          ),
      });
    }
    if (turn.role === "agent" && Array.isArray(turn.widgets)) {
      for (const widget of turn.widgets) {
        items.push({
          id: nextId(),
          role: "agent",
          widget: true,
          content: (
            <AssistantWidgetRenderer widget={widget} onRefreshContext={onRefreshContext} />
          ),
        });
      }
    }
    return items;
  });
}

function StreamedAgentMessage({
  text,
  thought,
}: {
  text: string;
  thought: string;
}) {
  return (
    <div className="chat__streamed">
      {thought ? (
        <details className="chat__thought" open>
          <summary>Raisonnement emis par le modele</summary>
          <div className="chat__thought-body">{thought}</div>
        </details>
      ) : null}
      {text ? <div>{text}</div> : null}
    </div>
  );
}

function replyToTurn(reply: AssistantReply): StoredTurn {
  return {
    id: nextId(),
    role: "agent",
    text: reply.reply,
    widgets: reply.widgets || [],
  };
}

function firstRunReply(): AssistantReply {
  return {
    reply:
      "Bonjour. Je prends en charge votre recherche d'emploi. Pour demarrer correctement, donnez-moi votre CV ou construisez votre base avec moi. Ensuite je m'occupe du profil, du ciblage et des candidatures.",
    suggestions: ["Importer mon CV", "Construire mon CV", "Mon profil"],
    widgets: [
      {
        type: "journey",
        title: "Par ou commencer",
        icon: "cv",
        status: "CV manquant",
        summary:
          "FastJob ne peut pas encore prospecter pour vous. La prochaine vraie etape se fait ici: importer un CV ou construire une base candidat exploitable en discutant.",
        note: "Une fois le CV importe ou construit, je reviens dans ce fil avec le profil a verifier puis la mission a deleguer.",
        facts: [
          { label: "CV", value: "A importer" },
          { label: "Profil", value: "En attente" },
          { label: "Mission", value: "Verrouillee" },
        ],
        actions: [],
      },
      { type: "cv_start" },
    ],
  };
}

export function ChatHomePage() {
  const { me, status } = useAuth();
  const { notify } = useToast();
  const [turns, setTurns] = useState<StoredTurn[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [bootstrapping, setBootstrapping] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const userId = me?.user_id ?? null;

  const appendReply = useCallback((reply: AssistantReply) => {
    const turn = replyToTurn(reply);
    setTurns((current) => [...current, turn]);
    setSuggestions(reply.suggestions || []);
  }, []);

  const refreshContext = useCallback(async () => {
    if (status !== "authenticated" || userId == null) {
      return;
    }
    const reply = await assistantApi.bootstrap();
    appendReply(reply);
  }, [appendReply, status, userId]);

  const applyStreamEvent = useCallback((agentTurnId: string, event: AssistantStreamEvent) => {
    if (event.type === "thought_delta" || event.type === "answer_delta") {
      setTurns((current) =>
        current.map((turn) => {
          if (turn.id !== agentTurnId) {
            return turn;
          }
          if (event.type === "thought_delta") {
            return { ...turn, thought: `${turn.thought || ""}${event.text}` };
          }
          return { ...turn, text: `${turn.text || ""}${event.text}` };
        }),
      );
      return;
    }
    if (event.type === "final") {
      setSuggestions(event.reply.suggestions || []);
      setTurns((current) =>
        current.map((turn) =>
          turn.id === agentTurnId
            ? {
                ...turn,
                text: event.reply.reply || turn.text || "",
                widgets: event.reply.widgets || [],
              }
            : turn,
        ),
      );
      return;
    }
    if (event.type === "error") {
      throw new Error(event.message);
    }
  }, []);

  useEffect(() => {
    if (status !== "authenticated" || userId == null) {
      setTurns([]);
      setSuggestions([]);
      setBootstrapping(false);
      setStreaming(false);
      return;
    }
    const cached = loadAssistantConversation(userId);
    if (cached) {
      setTurns(cached.turns);
      setSuggestions(cached.suggestions);
      return;
    }

    if (me?.onboarding_complete !== true && !me?.profile_display_name) {
      const reply = firstRunReply();
      setTurns([replyToTurn(reply)]);
      setSuggestions(reply.suggestions || []);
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
        const turn = replyToTurn(reply);
        setTurns([turn]);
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
  }, [me?.onboarding_complete, me?.profile_display_name, notify, status, userId]);

  useEffect(() => {
    if (userId == null || turns.length === 0) {
      return;
    }
    saveAssistantConversation(userId, turns, suggestions);
  }, [suggestions, turns, userId]);

  useEffect(() => {
    if (userId == null) {
      return;
    }
    const handleWorkspaceReset = () => {
      clearAssistantConversation(userId);
      setTurns([]);
      setSuggestions([]);
      setBootstrapping(true);
      void assistantApi
        .bootstrap()
        .then((reply) => {
          const turn = replyToTurn(reply);
          setTurns([turn]);
          setSuggestions(reply.suggestions || []);
        })
        .finally(() => {
          setBootstrapping(false);
        });
    };
    window.addEventListener("fastjob:workspace-reset", handleWorkspaceReset);
    return () => {
      window.removeEventListener("fastjob:workspace-reset", handleWorkspaceReset);
    };
  }, [userId]);

  const messages = useMemo(
    () => turnsToMessages(turns, () => void refreshContext()),
    [refreshContext, turns],
  );

  const handleSend = (text: string) => {
    if (streaming) {
      return;
    }
    const userTurn: StoredTurn = {
      id: nextId(),
      role: "user",
      text,
    };
    const agentTurnId = nextId();
    setTurns((current) => [
      ...current,
      userTurn,
      { id: agentTurnId, role: "agent", text: "" },
    ]);
    setSuggestions([]);
    setStreaming(true);
    void assistantApi
      .respondStream(text, {
        onEvent: (event) => applyStreamEvent(agentTurnId, event),
      })
      .catch(async (error: { message?: string }) => {
        try {
          const fallback = await assistantApi.respond(text);
          setSuggestions(fallback.suggestions || []);
          setTurns((current) =>
            current.map((turn) =>
              turn.id === agentTurnId
                ? {
                    ...turn,
                    text: fallback.reply,
                    widgets: fallback.widgets || [],
                  }
                : turn,
            ),
          );
        } catch {
          const message =
            error.message ||
            "Le moteur IA FastJob est indisponible. Aucune reponse simulee n'a ete generee.";
          notify(message, "error");
          setTurns((current) =>
            current.map((turn) =>
              turn.id === agentTurnId
                ? {
                    ...turn,
                    text: `${message} Verifiez la configuration du moteur IA, puis relancez.`,
                    widgets: [],
                  }
                : turn,
            ),
          );
        }
      })
      .finally(() => setStreaming(false));
  };

  return (
    <ChatConversation
      variant="page"
      messages={messages}
      onSend={handleSend}
      pending={bootstrapping || streaming}
      suggestions={suggestions}
      placeholder="Dites-moi ce que vous voulez reprendre ou deleguer..."
      hint="Parlez a FastJob comme a votre agent: CV, profil, offres, candidatures, auto-pilote, statistiques."
      disabled={status !== "authenticated"}
    />
  );
}
