import { useEffect, useState } from "react";
import { onboardingApi } from "../../api/endpoints/onboarding";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { invalidateQueryCache } from "../../hooks/useQuery";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";

interface BuilderTurn {
  step: number;
  answerKey: string;
  question: string;
  ack: string;
}

interface AnswerQuality {
  usable: boolean;
  reason?: "empty" | "uncertain" | "off_topic" | "hostile";
  reply?: string;
}

export const CV_BUILDER_TURNS: BuilderTurn[] = [
  {
    step: 1,
    answerKey: "target_context",
    question:
      "Bonjour, je vais vous aider a construire un CV clair et directement exploitable pour vos candidatures. Pour commencer, quel type de poste recherchez-vous ?",
    ack: "C'est note. Je cadre l'objectif du CV.",
  },
  {
    step: 1,
    answerKey: "recent_experience",
    question:
      "Quel est le dernier poste ou l'experience la plus recente a mettre sur le CV ? Donnez juste le titre, l'entreprise si vous voulez, et les dates approximatives.",
    ack: "Parfait, j'ai une premiere experience a structurer.",
  },
  {
    step: 1,
    answerKey: "recent_missions",
    question:
      "Dans cette experience, quelles etaient vos 2 ou 3 missions principales ? Pas besoin de tout detailler.",
    ack: "Bien. Je transforme ca en missions lisibles pour un recruteur.",
  },
  {
    step: 1,
    answerKey: "other_experience",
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
    answerKey: "target_roles",
    question:
      "Pour la suite, quels postes voulez-vous viser en priorite ? Deux ou trois intitules suffisent.",
    ack: "J'ai la cible. FastJob pourra chercher plus largement autour de ces intitules.",
  },
  {
    step: 3,
    answerKey: "location_constraints",
    question:
      "Quelle zone vous convient ? Ville, region, full remote, hybride, deplacements acceptes ou non.",
    ack: "C'est important pour eviter de vous proposer n'importe quoi.",
  },
  {
    step: 4,
    answerKey: "work_preferences",
    question:
      "Qu'est-ce qui compte vraiment pour vous dans le prochain poste ? Par exemple: stabilite, autonomie, salaire, equipe, apprentissage, rythme.",
    ack: "Je note les criteres qui doivent guider le tri.",
  },
  {
    step: 4,
    answerKey: "deal_breakers",
    question:
      "Y a-t-il des choses a eviter absolument ? Secteurs, types de contrats, horaires, deplacements, management, salaire trop bas...",
    ack: "Parfait, ces limites serviront de garde-fous.",
  },
  {
    step: 4,
    answerKey: "links",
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

function normalizeText(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function compactAnswer(value: string, max = 140): string {
  const cleaned = value.replace(/\s+/g, " ").trim().replace(/[.!?]+$/, "");
  if (cleaned.length <= max) {
    return cleaned;
  }
  return `${cleaned.slice(0, max - 1)}…`;
}

function splitKeywords(value: string): string[] {
  return value
    .split(/[,;.\n]+|\bet\b|\bou\b/gi)
    .map((item) => item.trim())
    .filter((item) => item.length >= 3)
    .slice(0, 8);
}

function detectUncertainty(value: string): boolean {
  const text = normalizeText(value);
  return /\b(peut[- ]?etre|je crois|je sais pas|je ne sais pas|pas trop|pas sur|pas sure|environ|approximatif|je sais plus|je ne sais plus|a verifier|pas certain|pas certaine)\b/.test(text);
}

function containsAny(text: string, patterns: RegExp[]): boolean {
  return patterns.some((pattern) => pattern.test(text));
}

function validateCvBuilderAnswer(turn: BuilderTurn, answer: string): AnswerQuality {
  const raw = answer.trim();
  const text = normalizeText(raw);
  const optionalNo =
    ["other_experience", "deal_breakers", "links"].includes(turn.answerKey)
    && /^(non|non merci|aucun|aucune|rien)$/i.test(text);
  if (raw.length < 2) {
    return {
      usable: false,
      reason: "empty",
      reply: `Je n'ai pas encore assez d'information pour remplir cette partie du CV. ${turn.question}`,
    };
  }

  if (
    containsAny(text, [
      /\b(debile|merde|arnaque|nul|nulle|connerie|stupide|idiot|idiote)\b/,
      /\b(ta gueule|foutre|pourri|pourrie)\b/,
    ])
  ) {
    return {
      usable: false,
      reason: "hostile",
      reply:
        "Je comprends que ce soit frustrant. Je ne vais pas transformer ce message en information de CV. Reprenons utilement: " +
        turn.question,
    };
  }

  if (
    containsAny(text, [
      /\bj[' ]?ai faim\b/,
      /\bje suis fatigue\b/,
      /\bje suis fatiguee\b/,
      /\bje dois partir\b/,
      /\bplus tard\b/,
      /\bpas maintenant\b/,
    ])
  ) {
    return {
      usable: false,
      reason: "off_topic",
      reply:
        "Pas de souci, je ne l'ajoute pas au CV. Quand vous voulez reprendre: " +
        turn.question,
    };
  }

  const uncertaintyOnly =
    containsAny(text, [
      /\bje ne sais pas\b/,
      /\bje sais pas\b/,
      /\bje ne sais plus\b/,
      /\bje sais plus\b/,
      /\baucune idee\b/,
      /\bpas d'idee\b/,
      /\bje ne crois pas\b/,
      /\bje crois pas\b/,
      /\bnon\b/,
    ]) && raw.length < 80 && !optionalNo;

  if (uncertaintyOnly) {
    return {
      usable: false,
      reason: "uncertain",
      reply:
        "Je ne vais pas inventer. Donnez une version approximative, meme courte, ou dites ce que vous faisiez au quotidien. " +
        turn.question,
    };
  }

  if (turn.answerKey === "competences" || turn.answerKey === "outils") {
    const keywords = splitKeywords(answer);
    if (keywords.length === 0 || raw.length < 3) {
      return {
        usable: false,
        reason: "empty",
        reply:
          "Je n'ai pas encore de competence exploitable a ajouter. Donnez quelques mots simples, par exemple service client, cuisine, caisse, planning, Excel. " +
          turn.question,
      };
    }
  }

  return { usable: true };
}

export function isCvBuilderAnswerUsable(turn: BuilderTurn, answer: string): boolean {
  return validateCvBuilderAnswer(turn, answer).usable;
}

function detectDateUncertainty(value: string): boolean {
  const text = normalizeText(value);
  return /\b(je crois|plutot|environ|approximatif|pas sur|pas sure|je sais plus|je ne sais plus)\b/.test(text)
    && /\b(19|20)\d{2}\b/.test(text);
}

function cleanMissionText(value: string): string {
  return compactAnswer(
    value
      .replace(/\bplannig\b/gi, "planning")
      .replace(/\bj ai\b/gi, "j'ai")
      .replace(/\btel\b/gi, "telephone"),
  );
}

function buildInsight(turn: BuilderTurn, answer: string): string | null {
  if (!validateCvBuilderAnswer(turn, answer).usable) {
    return null;
  }
  const text = normalizeText(answer);
  const keywords = splitKeywords(answer);
  const question = normalizeText(turn.question);

  if (turn.answerKey === "target_context") {
    const uncertainty = detectUncertainty(answer)
      ? " Je le garde comme une piste a confirmer, pas comme une decision definitive."
      : "";
    return `Premiere cible reperee: ${compactAnswer(answer)}.${uncertainty}`;
  }
  if (turn.answerKey === "recent_experience" && detectDateUncertainty(answer)) {
    return "Je garde ces dates comme approximatives, a confirmer plus tard, sans bloquer la suite.";
  }
  if (
    turn.answerKey === "recent_missions"
    && question.includes("missions principales")
    && /\b(mission|client|accueil|caisse|planning|rangement|appel|telephone|mail)\b/.test(text)
  ) {
    return `Version exploitable pour le CV: ${cleanMissionText(answer)}.`;
  }
  if (turn.answerKey === "other_experience" && detectUncertainty(answer)) {
    return "Je le note comme information incertaine, et je vous aiderai a la presenter sans vous mettre en difficulte.";
  }
  if (turn.answerKey === "competences" && keywords.length > 0) {
    return `Competences reperees: ${keywords.join(", ")}.`;
  }
  if (turn.answerKey === "outils" && keywords.length > 0) {
    const suffix = detectUncertainty(answer)
      ? " Je garde les outils incertains comme hypotheses, pas comme affirmations."
      : "";
    return `Outils reperes: ${keywords.join(", ")}.${suffix}`;
  }
  if (turn.answerKey === "target_roles" && keywords.length > 0) {
    return `Cible de recherche: ${keywords.join(", ")}.`;
  }
  if (turn.answerKey === "location_constraints") {
    return "Je garde ces contraintes pour eviter les offres incompatibles avec votre quotidien.";
  }
  if (turn.answerKey === "deal_breakers") {
    return "Je les traiterai comme limites a respecter avant de proposer ou preparer des candidatures.";
  }
  return null;
}

export function buildCvBuilderAgentText(
  turn: BuilderTurn,
  answer: string,
  nextTurn?: BuilderTurn,
): string {
  const quality = validateCvBuilderAnswer(turn, answer);
  if (!quality.usable) {
    return quality.reply || turn.question;
  }
  const insight = buildInsight(turn, answer);
  const parts = [turn.ack];
  if (insight) {
    parts.push(insight);
  }
  if (nextTurn) {
    parts.push(nextTurn.question);
  } else {
    parts.push(
      "Votre base de candidature est prete. Je peux maintenant chercher des offres et preparer des candidatures a partir de ces elements; vous pourrez corriger les details quand vous voulez.",
    );
  }
  return parts.join(" ");
}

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

  const handleSend = (text: string) => {
    const turn = CV_BUILDER_TURNS[turnIndex];
    if (!turn || done) {
      return;
    }
    const isLast = turnIndex + 1 >= CV_BUILDER_TURNS.length;
    const nextTurn = CV_BUILDER_TURNS[turnIndex + 1];

    append({ id: nextId(), role: "user", content: text });

    if (isLast) {
      append({
        id: nextId(),
        role: "agent",
        content: buildCvBuilderAgentText(turn, text),
      });
      setDone(true);
    } else {
      setTurnIndex((index) => index + 1);
      append({
        id: nextId(),
        role: "agent",
        content: buildCvBuilderAgentText(turn, text, nextTurn),
      });
    }

    void onboardingApi
      .submitStep(
        turn.step,
        { [turn.answerKey]: text },
        { complete: true },
      )
      .then(() => {
        invalidateQueryCache("onboarding.");
        invalidateQueryCache("auth.onboarding-gate");
        invalidateQueryCache("profile.");
        invalidateQueryCache("cv.");
        invalidateQueryCache("assistant.");
        invalidateQueryCache("openings.");
        if (isLast) {
          onProfileBuilt();
          notify("CV construit avec l'IA", "success");
        }
      })
      .catch(() => {
        notify(
          "La reponse reste dans le fil, mais son enregistrement a echoue. Reessayez avant de lancer une mission.",
          "error",
        );
      });
  };

  return (
    <Card title="Construire mon CV">
      <ChatConversation
        messages={messages}
        onSend={(value) => void handleSend(value)}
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
