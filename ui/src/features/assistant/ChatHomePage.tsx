import { useEffect, useRef, useState } from "react";
import { dashboardApi } from "../../api/endpoints/dashboard";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, formatNumber, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { routeIntent } from "./intents";
import { LinkWidget } from "./widgets/LinkWidget";
import { ScaleWidget } from "./widgets/ScaleWidget";

let seq = 0;
const nextId = () => `home-${++seq}`;

const READY_SUGGESTIONS = [
  "Lance l'auto-pilote",
  "Mes offres compatibles",
  "Où en sont mes candidatures ?",
  "Mes statistiques",
];

const ONBOARDING_SUGGESTIONS = [
  "Importer mon CV",
  "Construire mon CV",
  "Mon profil",
];

/**
 * Conversational home: the agent leads the journey, proposes the next best
 * action, and renders contextual widgets inline.
 */
export function ChatHomePage() {
  const { me } = useAuth();
  const dashboard = useQuery(() => dashboardApi.get(), []);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>(READY_SUGGESTIONS);
  const [pending, setPending] = useState(true);
  const seeded = useRef(false);

  // Proactive opening: assess state, then lead with the next best step.
  useEffect(() => {
    if (seeded.current || me == null || dashboard.loading) {
      return;
    }
    seeded.current = true;
    setPending(false);

    const profileName = me.profile_display_name?.trim();
    const firstName = profileName ? ` ${profileName.split(" ")[0]}` : "";
    const counts = asRecord(unwrap(dashboard.data ?? {}).counts);
    const openings = asNumber(counts.openings) ?? 0;
    const qualified = asNumber(counts.qualified) ?? 0;

    if (me.onboarding_complete === false) {
      setMessages([
        {
          id: nextId(),
          role: "agent",
          content:
            `Bonjour${firstName}. Je m'occupe de votre recherche d'emploi : je ` +
            "comprends votre profil, je cherche largement et je prépare vos " +
            "candidatures. Rien n'est envoyé sans votre accord. Pour démarrer, " +
            "donnez-moi votre CV.",
        },
        {
          id: nextId(),
          role: "agent",
          widget: true,
          content: (
            <LinkWidget
              title="Par où commencer"
              icon="agent"
              actions={[
                { to: "/cv?tab=import", label: "Importer mon CV", description: "Déposez un PDF ou DOCX, l'agent s'occupe du reste" },
                { to: "/cv?tab=chat", label: "Construire mon CV avec l'IA", description: "En discutant, si vous n'avez pas de fichier" },
                { to: "/onboarding", label: "Répondre à quelques questions", description: "Préférences et ciblage, en 2 minutes" },
              ]}
            />
          ),
        },
      ]);
      setSuggestions(ONBOARDING_SUGGESTIONS);
      return;
    }

    setMessages([
      {
        id: nextId(),
        role: "agent",
        content:
          `Bonjour${firstName}. Votre profil est prêt. J'ai déjà analysé ` +
          `${formatNumber(openings)} offres et retenu ${formatNumber(qualified)} postes ` +
          "compatibles avec vous. Je peux préparer et envoyer les candidatures en " +
          "continu, à un volume qu'aucune démarche manuelle ne peut suivre — " +
          "et chacune reste rédigée pour l'offre. Quand vous voulez, je lance.",
      },
      { id: nextId(), role: "agent", widget: true, content: <ScaleWidget /> },
    ]);
    setSuggestions(READY_SUGGESTIONS);
  }, [me, dashboard.loading, dashboard.data]);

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

    setSuggestions(result.suggestions ?? READY_SUGGESTIONS);
  };

  const onboardingComplete = me?.onboarding_complete !== false;
  const hint = onboardingComplete
    ? "Par exemple : « lance l'auto-pilote », « mes offres », « où en sont mes candidatures ? »."
    : "Par exemple : « importer mon CV », « construis mon CV », « mon profil ».";

  return (
    <ChatConversation
      variant="page"
      messages={messages}
      onSend={handleSend}
      pending={pending}
      suggestions={suggestions}
      placeholder="Demandez quelque chose à votre assistant…"
      hint={hint}
    />
  );
}
