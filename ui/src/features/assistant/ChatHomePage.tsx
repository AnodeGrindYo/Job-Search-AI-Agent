import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { assistantApi, type AssistantStreamEvent } from "../../api/endpoints/assistant";
import { onboardingApi } from "../../api/endpoints/onboarding";
import type { AssistantReply } from "../../api/types";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import {
  buildCvBuilderAgentText,
  CV_BUILDER_TURNS,
  isCvBuilderAnswerUsable,
} from "../cv/CvChatBuilder";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import { invalidateQueryCache } from "../../hooks/useQuery";
import { routeIntent } from "./intents";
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
  onStartCvBuild: () => void,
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
      for (const [index, widget] of turn.widgets.entries()) {
        items.push({
          id: `${turn.id}-widget-${index}`,
          role: "agent",
          widget: true,
          content: (
            <AssistantWidgetRenderer
              widget={widget}
              onRefreshContext={onRefreshContext}
              onStartCvBuild={onStartCvBuild}
            />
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
      "Bonjour. Je vais vous aider a transformer votre profil en candidatures ciblees. Pour commencer, importez votre CV. Si vous n'en avez pas, je le construis avec vous dans cette discussion.",
    suggestions: [],
    widgets: [{ type: "cv_start" }],
  };
}

export function ChatHomePage() {
  const { me, status, refreshMe } = useAuth();
  const { notify } = useToast();
  const [turns, setTurns] = useState<StoredTurn[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [bootstrapping, setBootstrapping] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [cvBuilderActive, setCvBuilderActive] = useState(false);
  const [cvBuilderTurnIndex, setCvBuilderTurnIndex] = useState(0);
  const [cvBuilderPending, setCvBuilderPending] = useState(false);
  const cvBuilderActiveRef = useRef(false);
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
      setCvBuilderActive(false);
      cvBuilderActiveRef.current = false;
      return;
    }
    const cached = loadAssistantConversation(userId);
    if (cached) {
      setTurns(cached.turns);
      setSuggestions(cached.suggestions);
      const restoredCvBuilderActive = cached.cvBuilderActive === true;
      const restoredCvBuilderTurnIndex = Math.min(
        Math.max(Number(cached.cvBuilderTurnIndex) || 0, 0),
        CV_BUILDER_TURNS.length - 1,
      );
      setCvBuilderActive(restoredCvBuilderActive);
      cvBuilderActiveRef.current = restoredCvBuilderActive;
      setCvBuilderTurnIndex(restoredCvBuilderTurnIndex);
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
    saveAssistantConversation(userId, turns, suggestions, {
      cvBuilderActive,
      cvBuilderTurnIndex,
    });
  }, [cvBuilderActive, cvBuilderTurnIndex, suggestions, turns, userId]);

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

  const startCvBuild = useCallback(() => {
    if (cvBuilderActiveRef.current) {
      return;
    }
    cvBuilderActiveRef.current = true;
    setCvBuilderActive(true);
    setCvBuilderTurnIndex(0);
    setSuggestions([]);
    setTurns((current) => [
      ...current.map((turn) =>
        turn.role === "agent" && Array.isArray(turn.widgets)
          ? {
              ...turn,
              widgets: turn.widgets.map((widget) =>
                widget.type === "cv_start" ? { ...widget, status: "build" } : widget,
              ),
            }
          : turn,
      ),
      {
        id: nextId(),
        role: "agent",
        text: CV_BUILDER_TURNS[0].question,
      },
    ]);
  }, []);

  const messages = useMemo(
    () => turnsToMessages(turns, () => void refreshContext(), startCvBuild),
    [refreshContext, startCvBuild, turns],
  );

  const handleCvBuilderSend = async (text: string) => {
    const turn = CV_BUILDER_TURNS[cvBuilderTurnIndex];
    if (!turn || cvBuilderPending) {
      return;
    }
    const userTurn: StoredTurn = { id: nextId(), role: "user", text };
    const isLast = cvBuilderTurnIndex + 1 >= CV_BUILDER_TURNS.length;
    const nextTurn = CV_BUILDER_TURNS[cvBuilderTurnIndex + 1];
    const answerUsable = isCvBuilderAnswerUsable(turn, text);
    const agentTurnId = nextId();
    const agentTurn: StoredTurn = {
      id: agentTurnId,
      role: "agent",
      text: "",
    };
    setTurns((current) => [...current, userTurn, agentTurn]);

    setCvBuilderPending(true);
    try {
      await assistantApi.respondCvBuilderStream(
        {
          message: text,
          current_question: turn.question,
          current_answer_key: turn.answerKey,
          next_question: isLast ? null : nextTurn?.question ?? null,
          answer_usable: answerUsable,
          is_last: isLast,
          recent_history: turns
            .filter((item) => item.text)
            .slice(-8)
            .map((item) => ({
              role: item.role,
              text: item.text || "",
            })),
        },
        {
          onEvent: (event) => applyStreamEvent(agentTurnId, event),
        },
      );
    } catch (error: unknown) {
      const fallbackText = buildCvBuilderAgentText(
        turn,
        text,
        isLast ? undefined : nextTurn,
      );
      setTurns((current) =>
        current.map((item) =>
          item.id === agentTurnId ? { ...item, text: fallbackText } : item,
        ),
      );
      notify(
        error instanceof Error
          ? `${error.message} Reponse de secours affichee.`
          : "Le moteur IA FastJob est indisponible. Reponse de secours affichee.",
        "error",
      );
    } finally {
      setCvBuilderPending(false);
    }

    if (!answerUsable) {
      return;
    }
    if (isLast) {
      setCvBuilderActive(false);
      cvBuilderActiveRef.current = false;
      setSuggestions(["Mes offres compatibles", "Lance l'auto-pilote"]);
    } else {
      setCvBuilderTurnIndex((index) => index + 1);
    }

    // Persist the answer in the background. The next question is deterministic,
    // so the UI must not wait for profile extraction or any slow downstream work.
    try {
      await onboardingApi.submitStep(
        turn.step,
        { [turn.answerKey]: text },
        { complete: true },
      );
      invalidateQueryCache("onboarding.");
      invalidateQueryCache("auth.onboarding-gate");
      invalidateQueryCache("profile.");
      invalidateQueryCache("cv.");
      invalidateQueryCache("assistant.");
      invalidateQueryCache("openings.");
      if (isLast) {
        void refreshMe();
        notify("Base de candidature enregistree", "success");
        void refreshContext();
      }
    } catch {
      notify(
        "La reponse reste dans le fil, mais son enregistrement a echoue. Reessayez avant de lancer une mission.",
        "error",
      );
    }
  };

  const handleSend = (text: string) => {
    if (cvBuilderActiveRef.current) {
      void handleCvBuilderSend(text);
      return;
    }
    if (streaming) {
      return;
    }
    const userTurn: StoredTurn = {
      id: nextId(),
      role: "user",
      text,
    };
    const localReply = routeIntent(text);
    if (localReply.matched) {
      const agentTurn: StoredTurn = {
        id: nextId(),
        role: "agent",
        text: localReply.reply,
        widgets: localReply.widgets || [],
      };
      setTurns((current) => [...current, userTurn, agentTurn]);
      setSuggestions(localReply.suggestions || []);
      return;
    }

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
      suggestions={suggestions}
      placeholder={
        cvBuilderActive
          ? "Votre reponse..."
          : "Dites-moi ce que vous voulez reprendre ou deleguer..."
      }
      hint="Parlez a FastJob comme a votre agent: CV, profil, offres, candidatures, auto-pilote, statistiques."
      disabled={status !== "authenticated"}
      pending={bootstrapping || streaming || cvBuilderPending}
    />
  );
}
