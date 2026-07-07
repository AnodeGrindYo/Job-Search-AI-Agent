import { useEffect, useState } from "react";
import { onboardingApi } from "../../api/endpoints/onboarding";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";

interface BuilderTurn {
  step: number;
  answerKey: string;
  question: string;
  ack: string;
}

export const CV_BUILDER_TURNS: BuilderTurn[] = [
  {
    step: 1,
    answerKey: "parcours",
    question:
      "Bonjour, je vais vous aider a construire un CV clair et directement exploitable pour vos candidatures. Pour commencer, quel type de poste recherchez-vous ?",
    ack: "C'est note. Je cadre l'objectif du CV.",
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
const STORAGE_VERSION = 2;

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
  return [{ id: nextId(), role: "agent", content: CV_BUILDER_TURNS[0].question }];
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
  const userId = me?.user_id ?? null;

  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [turnIndex, setTurnIndex] = useState(0);
  const [pending, setPending] = useState(false);
  const [done, setDone] = useState(false);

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
      setTurnIndex(Math.min(Math.max(Number(parsed.turnIndex) || 0, 0), CV_BUILDER_TURNS.length - 1));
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
    const turn = CV_BUILDER_TURNS[turnIndex];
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

      const isLast = turnIndex + 1 >= CV_BUILDER_TURNS.length;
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
        const nextTurn = CV_BUILDER_TURNS[turnIndex + 1];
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
          "Je n'ai pas pu traiter cette reponse correctement. " +
          "Reformulez, ou reessayez dans un instant.",
      });
    } finally {
      setPending(false);
    }
  };

  return (
    <Card title="Construire mon CV">
      <ChatConversation
        messages={messages}
        onSend={(value) => void handleSend(value)}
        pending={pending}
        placeholder="Votre reponse..."
        footer={
          done ? (
            <Button onClick={onReviewManually}>
              Relire et completer mon CV
            </Button>
          ) : undefined
        }
      />
    </Card>
  );
}
