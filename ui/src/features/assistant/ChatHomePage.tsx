import { useState } from "react";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAuth } from "../../state/AuthContext";
import { routeIntent } from "./intents";

let seq = 0;
const nextId = () => `home-${++seq}`;

const DEFAULT_SUGGESTIONS = [
  "Vue d'ensemble",
  "Mes offres compatibles",
  "Où en sont mes candidatures ?",
  "Lance l'auto-pilote",
  "Construire mon CV",
];

/** Conversational home: the agent answers and renders contextual widgets inline. */
export function ChatHomePage() {
  const { me } = useAuth();
  const greeting = me?.display_name ? ` ${me.display_name}` : "";

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: nextId(),
      role: "agent",
      content:
        `Bonjour${greeting} 👋 Je suis votre assistant FastJob. ` +
        "Demandez-moi vos offres, vos candidatures, de lancer l'auto-pilote, " +
        "de construire votre CV… et les éléments s'afficheront ici. " +
        "Tout reste aussi accessible dans le menu.",
    },
  ]);
  const [suggestions, setSuggestions] = useState<string[]>(DEFAULT_SUGGESTIONS);

  const handleSend = (text: string) => {
    setMessages((current) => [
      ...current,
      { id: nextId(), role: "user", content: text },
    ]);

    const result = routeIntent(text);

    setMessages((current) => {
      const next: ChatMessage[] = [
        ...current,
        { id: nextId(), role: "agent", content: result.reply },
      ];
      if (result.widget) {
        next.push({ id: nextId(), role: "agent", widget: true, content: result.widget });
      }
      return next;
    });

    setSuggestions(result.suggestions ?? DEFAULT_SUGGESTIONS);
  };

  return (
    <ChatConversation
      variant="page"
      messages={messages}
      onSend={handleSend}
      suggestions={suggestions}
      placeholder="Demandez quelque chose à votre assistant…"
      hint="Astuce : « mes offres », « lance l'auto-pilote », « construis mon CV »…"
    />
  );
}
