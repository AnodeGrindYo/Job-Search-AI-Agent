import { useMemo, useRef, useState } from "react";
import { onboardingApi } from "../../api/endpoints/onboarding";
import { systemApi } from "../../api/endpoints/system";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useQuery } from "../../hooks/useQuery";
import { asRecord } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { StructuredPreview } from "../onboarding/StructuredPreview";

/** One conversation turn, bound to the onboarding step that structures it. */
interface BuilderTurn {
  step: number;
  question: string;
  /** Key used in the free-text answers payload sent to the reformulator. */
  answerKey: string;
}

const TURNS: BuilderTurn[] = [
  {
    step: 1,
    answerKey: "parcours",
    question:
      "Bonjour ! Je vais construire votre CV avec vous, en discutant. " +
      "Pour commencer, présentez-vous librement : votre métier, vos postes " +
      "passés (entreprise, durée, ce que vous faisiez) et votre formation.",
  },
  {
    step: 2,
    answerKey: "competences",
    question:
      "Parfait. Maintenant, listez vos compétences : langages, technologies, " +
      "outils, méthodes, et tout savoir-faire que vous voulez mettre en avant.",
  },
  {
    step: 5,
    answerKey: "relecture",
    question:
      "Dernière étape : quel titre de CV et quel résumé voulez-vous afficher ? " +
      "Dites-moi ce qui doit absolument ressortir pour les recruteurs.",
  },
];

let messageSeq = 0;
const nextId = () => `cv-${++messageSeq}`;

interface CvChatBuilderProps {
  /** Called after the CV profile has been (re)built, to refresh other tabs. */
  onProfileBuilt: () => void;
  /** Jump to the manual editor to review/complete the result. */
  onReviewManually: () => void;
}

/** Build the reference CV from scratch by chatting with the local AI. */
export function CvChatBuilder({ onProfileBuilt, onReviewManually }: CvChatBuilderProps) {
  const { notify } = useToast();
  const brief = useQuery(() => systemApi.topologyBrief(), []);

  const [messages, setMessages] = useState<ChatMessage[]>([
    { id: nextId(), role: "agent", content: TURNS[0].question },
  ]);
  const [turnIndex, setTurnIndex] = useState(0);
  const [pending, setPending] = useState(false);
  const [done, setDone] = useState(false);
  const errorRef = useRef(false);

  const aiAvailable = useMemo(() => {
    const data = asRecord(brief.data);
    return data.inference_available === true;
  }, [brief.data]);

  const append = (message: ChatMessage) =>
    setMessages((current) => [...current, message]);

  const handleSend = async (text: string) => {
    const turn = TURNS[turnIndex];
    if (!turn || pending) {
      return;
    }
    append({ id: nextId(), role: "user", content: text });
    setPending(true);
    errorRef.current = false;

    try {
      const result = await onboardingApi.submitStep(
        turn.step,
        { [turn.answerKey]: text },
        { complete: true },
      );
      const structured = asRecord(result.structured);

      append({
        id: nextId(),
        role: "agent",
        rich: true,
        content: (
          <div className="stack-sm">
            <strong className="small">Voici ce que j'ai retenu :</strong>
            <StructuredPreview structured={structured} />
          </div>
        ),
      });

      const isLast = turnIndex + 1 >= TURNS.length;
      if (isLast) {
        append({
          id: nextId(),
          role: "agent",
          content:
            "Votre CV de référence est construit ✅ Vous pouvez le relire et " +
            "compléter (langues, certifications, projets) dans l'éditeur.",
        });
        setDone(true);
        onProfileBuilt();
        notify("CV construit avec l'IA ✓", "success");
      } else {
        setTurnIndex((index) => index + 1);
        append({ id: nextId(), role: "agent", content: TURNS[turnIndex + 1].question });
      }
    } catch (error) {
      errorRef.current = true;
      append({
        id: nextId(),
        role: "agent",
        content:
          "Je n'ai pas réussi à analyser cette réponse (le modèle local a " +
          "peut-être échoué). Reformulez, ou réessayez dans un instant.",
      });
    } finally {
      setPending(false);
    }
  };

  return (
    <Card title="Construire mon CV en discutant avec l'IA">
      <AsyncView
        loading={brief.loading}
        error={brief.error}
        data={brief.data}
        onRetry={brief.refetch}
      >
        {() =>
          !aiAvailable ? (
            <div className="stack">
              <RiskBanner kinds={["llm"]} tone="danger">
                Le modèle local (Ollama) n'est pas disponible : la construction
                conversationnelle est désactivée.
              </RiskBanner>
              <p className="small muted">
                Vous pouvez créer votre CV à la main ou importer un CV existant.
              </p>
              <div>
                <Button variant="outline" onClick={onReviewManually}>
                  Passer à l'éditeur manuel
                </Button>
              </div>
            </div>
          ) : (
            <div className="stack">
              <RiskBanner kinds={["llm"]} tone="info">
                Vos réponses sont structurées par le modèle local (Ollama). Rien
                ne quitte votre machine ; aucune information n'est inventée.
              </RiskBanner>
              <ChatConversation
                messages={messages}
                onSend={(text) => void handleSend(text)}
                pending={pending}
                placeholder="Écrivez avec vos mots…"
                footer={
                  done ? (
                    <Button onClick={onReviewManually}>
                      📄 Relire &amp; compléter mon CV
                    </Button>
                  ) : undefined
                }
              />
            </div>
          )
        }
      </AsyncView>
    </Card>
  );
}
