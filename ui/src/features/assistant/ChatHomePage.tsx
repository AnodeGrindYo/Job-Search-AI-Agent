import { useEffect, useRef, useState } from "react";
import { assistantApi } from "../../api/endpoints/assistant";
import type { AssistantReply } from "../../api/types";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import { AssistantWidgetRenderer } from "./widgets/AssistantWidgetRenderer";

let seq = 0;
const nextId = () => `assistant-${++seq}`;

function replyToMessages(reply: AssistantReply): ChatMessage[] {
  const messages: ChatMessage[] = [
    {
      id: nextId(),
      role: "agent",
      content: reply.reply,
    },
  ];
  for (const widget of reply.widgets || []) {
    messages.push({
      id: nextId(),
      role: "agent",
      widget: true,
      content: <AssistantWidgetRenderer widget={widget} />,
    });
  }
  return messages;
}

export function ChatHomePage() {
  const { status } = useAuth();
  const { notify } = useToast();
  const bootstrap = useQuery(
    () => assistantApi.bootstrap(),
    [status === "authenticated" ? "authenticated" : "anonymous"],
  );

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const seeded = useRef(false);

  const respond = useAction(
    (message: string) => assistantApi.respond(message),
    {
      onSuccess: (reply) => {
        setMessages((current) => [...current, ...replyToMessages(reply)]);
        setSuggestions(reply.suggestions || []);
      },
      onError: (error) => {
        notify(error.message, "error");
        setMessages((current) => [
          ...current,
          {
            id: nextId(),
            role: "agent",
            content:
              "Je n'ai pas pu traiter votre demande tout de suite. Le serveur a renvoye une erreur exploitable dans les diagnostics.",
          },
        ]);
      },
    },
  );

  useEffect(() => {
    if (seeded.current || bootstrap.loading || bootstrap.data == null) {
      return;
    }
    seeded.current = true;
    setMessages(replyToMessages(bootstrap.data));
    setSuggestions(bootstrap.data.suggestions || []);
  }, [bootstrap.loading, bootstrap.data]);

  const handleSend = (text: string) => {
    setMessages((current) => [
      ...current,
      { id: nextId(), role: "user", content: text },
    ]);
    void respond.run(text);
  };

  return (
    <ChatConversation
      variant="page"
      messages={messages}
      onSend={handleSend}
      pending={bootstrap.loading || respond.pending}
      suggestions={suggestions}
      placeholder="Dites-moi ce que vous voulez reprendre ou deleguer..."
      hint="Parlez a FastJob comme a votre agent: CV, profil, offres, candidatures, auto-pilote, statistiques."
      disabled={status !== "authenticated"}
    />
  );
}
