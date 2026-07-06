import { useEffect, useMemo, useState } from "react";
import { onboardingApi } from "../../api/endpoints/onboarding";
import { systemApi } from "../../api/endpoints/system";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useQuery } from "../../hooks/useQuery";
import { asRecord } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";

interface BuilderTurn {
  step: number;
  answerKey: string;
  question: string;
  ack: string;
}

const TURNS: BuilderTurn[] = [
  {
    step: 1,
    answerKey: "parcours",
    question:
      "On va le faire tranquillement. Pour commencer, en une ou deux phrases: vous faites quoi aujourd'hui, ou vous cherchez quel type de poste ?",
    ack: "C'est note. Je commence a cadrer le titre et le positionnement.",
  },
  {
    step: 1,
    answerKey: "parcours",
    question:
      "Quel est le dernier poste ou l'experience la plus recente a mettre sur le CV ? Donnez juste le titre, l'entreprise si vous voulez, et les dates approximatives.",
    ack: "Parfait, j'ai une premiere experience a structurer.",
  },
  {
    step: 1,
    answerKey: "parcours",
    question:
      "Dans cette experience, quelles etaient vos 2 ou 3 missions principales ? Pas besoin de tout detailler.",
    ack: "Bien. Je transforme ca en missions lisibles pour un recruteur.",
  },
  {
    step: 1,
    answerKey: "parcours",
    question:
      "Y a-t-il une autre experience importante a ajouter ? Si oui, donnez le poste et ce que vous faisiez. Sinon, dites simplement non.",
    ack: "C'est clair. Je garde seulement ce qui sert votre candidature.",
  },
  {
    step: 2,
    answerKey: "competences",
    question:
      "Quelles competences voulez-vous absolument faire ressortir ? Donnez 5 a 10 mots ou expressions, meme en vrac.",
    ack: "Je les garde comme base de competences principales.",
  },
  {
    step: 2,
    answerKey: "outils",
    question:
      "Quels outils, logiciels, CRM, plateformes ou methodes utilisez-vous souvent ?",
    ack: "Tres bien, ca aidera a aligner le CV avec les offres.",
  },
  {
    step: 3,
    answerKey: "postes",
    question:
      "Pour la suite, quels postes voulez-vous viser en priorite ? Deux ou trois intitules suffisent.",
    ack: "J'ai la cible. FastJob pourra chercher plus largement autour de ces intitules.",
  },
  {
    step: 3,
    answerKey: "geographie",
    question:
      "Quelle zone vous convient ? Ville, region, full remote, hybride, deplacements acceptes ou non.",
    ack: "C'est important pour eviter de vous proposer n'importe quoi.",
  },
  {
    step: 4,
    answerKey: "motivation",
    question:
      "Qu'est-ce qui compte vraiment pour vous dans le prochain poste ? Par exemple: stabilite, autonomie, salaire, equipe, apprentissage, rythme.",
    ack: "Je note les criteres qui doivent guider le tri.",
  },
  {
    step: 4,
    answerKey: "secteurs",
    question:
      "Y a-t-il des choses a eviter absolument ? Secteurs, types de contrats, horaires, deplacements, management, salaire trop bas...",
    ack: "Parfait, ces limites serviront de garde-fous.",
  },
  {
    step: 4,
    answerKey: "liens",
    question:
      "Avez-vous un LinkedIn, portfolio, site, GitHub ou autre lien a afficher ? Si non, dites non.",
    ack: "C'est note pour les informations de contact et de preuve.",
  },
  {
    step: 5,
    answerKey: "relecture",
    question:
      "Derniere petite question: si un recruteur ne retient qu'une chose de vous, ce devrait etre quoi ?",
    ack: "Merci, j'ai assez d'elements pour construire une base CV exploitable.",
  },
];

let messageSeq = 0;
const nextId = () => `cv-${++messageSeq}`;
const STORAGE_VERSION = 1;

interface StoredBuilderMessage {
  id: string;
  role: "agent" | "user";
  content: string;
}

interface StoredBuilderState {
  version: number;
  turnIndex: number;
  done: boolean;
  messages: StoredBuilderMessage[];
}

function storageKey(userId: number | null): string | null {
  return userId == null ? null : `fastjob.cv_builder.v${STORAGE_VERSION}.${userId}`;
}

function initialMessages(): ChatMessage[] {
  return [{ id: nextId(), role: "agent", content: TURNS[0].question }];
}

function serializeMessages(messages: ChatMessage[]): StoredBuilderMessage[] {
  return messages
    .filter((message) => typeof message.content === "string")
    .map((message) => ({
      id: message.id,
      role: message.role,
      content: message.content as string,
    }));
}

interface CvChatBuilderProps {
  /** Called after the CV profile has been rebuilt, to refresh other surfaces. */
  onProfileBuilt: () => void;
  /** Jump to the manual editor to review or complete the result. */
  onReviewManually: () => void;
}

/** Build the reference CV from scratch by chatting with the FastJob AI engine. */
export function CvChatBuilder({ onProfileBuilt, onReviewManually }: CvChatBuilderProps) {
  const { notify } = useToast();
  const { me } = useAuth();
  const brief = useQuery(() => systemApi.topologyBrief(), []);
  const userId = me?.user_id ?? null;

  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [turnIndex, setTurnIndex] = useState(0);
  const [pending, setPending] = useState(false);
  const [done, setDone] = useState(false);

  const aiAvailable = useMemo(() => {
    const data = asRecord(brief.data);
    return data.inference_available === true;
  }, [brief.data]);

  useEffect(() => {
    const key = storageKey(userId);
    if (!key) {
      return;
    }
    try {
      const raw = window.localStorage.getItem(key);
      if (!raw) {
        return;
      }
      const parsed = JSON.parse(raw) as StoredBuilderState;
      if (parsed.version !== STORAGE_VERSION || !Array.isArray(parsed.messages)) {
        return;
      }
      setTurnIndex(Math.min(Math.max(Number(parsed.turnIndex) || 0, 0), TURNS.length - 1));
      setDone(Boolean(parsed.done));
      setMessages(
        parsed.messages.length > 0
          ? parsed.messages.map((message) => ({
              id: message.id,
              role: message.role,
              content: message.content,
            }))
          : initialMessages(),
      );
    } catch {
      // Ignore stale local UI state.
    }
  }, [userId]);

  useEffect(() => {
    const key = storageKey(userId);
    if (!key) {
      return;
    }
    window.localStorage.setItem(
      key,
      JSON.stringify({
        version: STORAGE_VERSION,
        turnIndex,
        done,
        messages: serializeMessages(messages),
      }),
    );
  }, [done, messages, turnIndex, userId]);

  const append = (message: ChatMessage) => {
    setMessages((current) => [...current, message]);
  };

  const handleSend = async (text: string) => {
    const turn = TURNS[turnIndex];
    if (!turn || pending || done) {
      return;
    }
    append({ id: nextId(), role: "user", content: text });
    setPending(true);

    try {
      await onboardingApi.submitStep(
        turn.step,
        { [turn.answerKey]: text },
        { complete: true },
      );

      const isLast = turnIndex + 1 >= TURNS.length;
      if (isLast) {
        append({
          id: nextId(),
          role: "agent",
          content:
            `${turn.ack} Votre CV de reference est construit. ` +
            "Vous pouvez le relire et completer les details quand vous voulez.",
        });
        setDone(true);
        onProfileBuilt();
        notify("CV construit avec l'IA", "success");
      } else {
        const nextTurn = TURNS[turnIndex + 1];
        setTurnIndex((index) => index + 1);
        append({
          id: nextId(),
          role: "agent",
          content: `${turn.ack} ${nextTurn.question}`,
        });
      }
    } catch {
      append({
        id: nextId(),
        role: "agent",
        content:
          "Je n'ai pas reussi a analyser cette reponse avec le moteur IA FastJob. " +
          "Reformulez, ou reessayez dans un instant.",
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
                Le moteur IA FastJob n'est pas disponible : la construction
                conversationnelle est desactivee.
              </RiskBanner>
              <p className="small muted">
                Vous pouvez creer votre CV a la main ou importer un CV existant.
              </p>
              <div>
                <Button variant="outline" onClick={onReviewManually}>
                  Passer a l'editeur manuel
                </Button>
              </div>
            </div>
          ) : (
            <div className="stack">
              <RiskBanner kinds={["llm"]} tone="info">
                Vos reponses sont structurees par le moteur IA configure par
                FastJob. Je pose une petite question a la fois; vous pouvez
                repondre simplement, meme avec des notes en vrac.
              </RiskBanner>
              <ChatConversation
                messages={messages}
                onSend={(value) => void handleSend(value)}
                pending={pending}
                placeholder="Repondez simplement..."
                footer={
                  done ? (
                    <Button onClick={onReviewManually}>
                      Relire et completer mon CV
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
