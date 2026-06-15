import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { cvApi } from "../../api/endpoints/cv";
import { dashboardApi } from "../../api/endpoints/dashboard";
import { profileApi } from "../../api/endpoints/profile";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, formatNumber, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { DRAFT_KEY } from "../profile/CvImportPanel";
import {
  FormationResearchBanner,
  detectFormations,
} from "../profile/FormationResearchBanner";
import {
  GithubDetectionBanner,
  detectGithubUsername,
} from "../profile/GithubDetectionBanner";
import { routeIntent } from "./intents";
import { LinkWidget } from "./widgets/LinkWidget";
import { ScaleWidget } from "./widgets/ScaleWidget";

let seq = 0;
const nextId = () => `home-${++seq}`;

const READY_SUGGESTIONS = [
  "Confier ma recherche",
  "Voir le plan",
  "Candidatures préparées",
  "Vérifier avant envoi",
];

const ONBOARDING_SUGGESTIONS = [
  "Importer mon CV",
  "Ajouter mon LinkedIn",
  "Répondre à quelques questions",
];

/** Conversational home: one next action, then agent-led delegation. */
export function ChatHomePage() {
  const { me } = useAuth();
  const navigate = useNavigate();
  const dashboard = useQuery(() => dashboardApi.get(), []);
  const profile = useQuery(() => cvApi.getProfile(), []);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>(READY_SUGGESTIONS);
  const [pending, setPending] = useState(true);
  const seeded = useRef(false);
  const detectionsAdded = useRef(false);

  const importCv = useAction(
    (file: File) =>
      profileApi.importCvFile(file, { overwrite: false, skipLlm: true, confirm: false }),
    {
      onSuccess: (result) => {
        const record = asRecord(result);
        const cvText = String(record.cv_text ?? "");
        if (cvText.trim()) {
          window.localStorage.setItem(
            DRAFT_KEY,
            JSON.stringify({
              phase: "review",
              reviewText: cvText,
              overwrite: false,
              fileName: record.filename ?? null,
            }),
          );
          navigate("/cv?tab=import");
          return;
        }
        setMessages((current) => [
          ...current,
          {
            id: nextId(),
            role: "agent",
            content:
              "Je n'ai pas réussi à extraire de texte exploitable de ce fichier. " +
              "Essayez un autre fichier, un DOCX, ou collez le texte du CV.",
          },
        ]);
      },
      onError: () => {
        setMessages((current) => [
          ...current,
          {
            id: nextId(),
            role: "agent",
            content:
              "Je n'ai pas réussi à lire ce fichier. Essayez un PDF texte, un DOCX, " +
              "ou collez le texte du CV.",
          },
        ]);
      },
    },
  );

  useEffect(() => {
    if (seeded.current || me == null || dashboard.loading) {
      return;
    }
    seeded.current = true;
    setPending(false);

    const counts = asRecord(unwrap(dashboard.data ?? {}).counts);
    const openings = asNumber(counts.openings) ?? 0;
    const qualified = asNumber(counts.qualified) ?? 0;

    if (me.onboarding_complete === false) {
      setMessages([
        {
          id: nextId(),
          role: "agent",
          content:
            "Déposez votre CV. FastJob comprendra votre profil, proposera un plan, " +
            "cherchera largement et préparera les candidatures. Rien n'est envoyé sans votre accord.",
        },
        {
          id: nextId(),
          role: "agent",
          widget: true,
          content: (
            <LinkWidget
              title="Prochaine action"
              icon="cv"
              actions={[
                {
                  to: "/cv?tab=import",
                  label: "Importer mon CV",
                  description: "PDF, DOCX ou texte : FastJob en fera une base modifiable",
                },
                {
                  to: "/profile",
                  label: "Ajouter mon LinkedIn",
                  description: "Optionnel, utile si le CV n'est pas prêt",
                },
                {
                  to: "/onboarding",
                  label: "Répondre à quelques questions",
                  description: "Chemin court si vous ne savez pas quoi fournir",
                },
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
          `Votre profil est prêt. FastJob voit ${formatNumber(openings)} offres ` +
          `et ${formatNumber(qualified)} pistes qualifiées. Je peux chercher, trier ` +
          "et préparer les candidatures en simulation.",
      },
      { id: nextId(), role: "agent", widget: true, content: <ScaleWidget /> },
    ]);
    setSuggestions(READY_SUGGESTIONS);
  }, [me, dashboard.loading, dashboard.data]);

  // Proactive capability detection: once the profile is loaded, if the agent
  // can spot a GitHub or declared formations, it offers to mine them — right
  // here in the chat, where the user actually is.
  useEffect(() => {
    if (detectionsAdded.current || pending || profile.loading || !profile.data) {
      return;
    }
    // Only act on a profile the user has actually established. Without this,
    // detections fire on stale/dev data left in the workspace before the user
    // has provided anything — surfacing a GitHub or formations that are not
    // theirs at first connection.
    if (me == null || me.onboarding_complete === false) {
      return;
    }
    const record = asRecord(profile.data);
    const hasGithub = detectGithubUsername(record) !== null;
    const hasFormations = detectFormations(record).length > 0;
    if (!hasGithub && !hasFormations) {
      return;
    }
    detectionsAdded.current = true;
    setMessages((current) => [
      ...current,
      {
        id: nextId(),
        role: "agent",
        widget: true,
        content: (
          <div className="stack">
            {hasGithub && <GithubDetectionBanner profile={record} />}
            {hasFormations && (
              <FormationResearchBanner
                profile={record}
                onResearched={profile.refetch}
              />
            )}
          </div>
        ),
      },
    ]);
  }, [me, pending, profile.loading, profile.data, profile.refetch]);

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
    ? "Par exemple : « confier ma recherche », « candidatures préparées », « vérifier avant envoi »."
    : "Déposez votre CV avec le bouton fichier, ou écrivez : « importer mon CV ».";

  return (
    <ChatConversation
      variant="page"
      messages={messages}
      onSend={handleSend}
      onAttachFile={(file) => void importCv.run(file)}
      attachLabel="Joindre mon CV"
      acceptedFiles=".pdf,.docx,.doc,.odt,.txt,.md,.rtf"
      pending={pending}
      suggestions={suggestions}
      placeholder="Demandez quelque chose à FastJob..."
      hint={hint}
    />
  );
}
