import {
  assistantConversationStorageKey,
  loadAssistantConversation,
  type StoredConversation,
  type StoredTurn,
} from "../assistant/conversationStore";
import { CV_BUILDER_TURNS } from "./CvChatBuilder";

export interface CvBuilderProgressItem {
  key: string;
  label: string;
  answer: string;
}

export interface CvBuilderProgressSection {
  id: string;
  label: string;
  items: CvBuilderProgressItem[];
}

export interface CvBuilderProgress {
  collected: number;
  total: number;
  active: boolean;
  complete: boolean;
  sections: CvBuilderProgressSection[];
}

const LABELS: Record<string, string> = {
  target_context: "Objectif",
  recent_experience: "Experience recente",
  recent_missions: "Missions",
  other_experience: "Autre experience",
  competences: "Competences",
  outils: "Outils",
  target_roles: "Postes vises",
  location_constraints: "Zone",
  work_preferences: "Priorites",
  deal_breakers: "A eviter",
  links: "Liens",
  relecture: "Accroche",
};

const SECTION_BY_KEY: Record<string, string> = {
  target_context: "Cible",
  target_roles: "Cible",
  location_constraints: "Cible",
  recent_experience: "Experience",
  recent_missions: "Experience",
  other_experience: "Experience",
  competences: "Competences",
  outils: "Competences",
  work_preferences: "Preferences",
  deal_breakers: "Preferences",
  links: "Preuves",
  relecture: "Synthese",
};

function textOf(turn: StoredTurn | undefined): string {
  return (turn?.text ?? "").trim();
}

function containsQuestion(text: string, index: number): boolean {
  const question = CV_BUILDER_TURNS[index]?.question;
  return Boolean(question && text.includes(question));
}

function answerWasAccepted(nextAgentText: string, currentIndex: number): boolean {
  if (!nextAgentText) {
    return true;
  }
  return !containsQuestion(nextAgentText, currentIndex);
}

function nextAcceptedIndex(nextAgentText: string, currentIndex: number): number {
  for (let index = currentIndex + 1; index < CV_BUILDER_TURNS.length; index += 1) {
    if (containsQuestion(nextAgentText, index)) {
      return index;
    }
  }
  return Math.min(currentIndex + 1, CV_BUILDER_TURNS.length);
}

export function buildCvProgressFromConversation(
  conversation: StoredConversation | null,
): CvBuilderProgress {
  const sections = new Map<string, CvBuilderProgressItem[]>();
  const acceptedByKey = new Map<string, string>();
  const turns = conversation?.turns ?? [];
  const start = turns.findIndex((turn) =>
    turn.role === "agent" && containsQuestion(textOf(turn), 0),
  );
  let currentIndex = start >= 0 ? 0 : Number(conversation?.cvBuilderTurnIndex ?? 0);

  if (start >= 0) {
    for (let index = start + 1; index < turns.length; index += 1) {
      const turn = turns[index];
      if (turn.role !== "user" || currentIndex >= CV_BUILDER_TURNS.length) {
        continue;
      }
      const answer = textOf(turn);
      if (!answer) {
        continue;
      }
      const nextAgent = turns.slice(index + 1).find((item) => item.role === "agent");
      const nextAgentText = textOf(nextAgent);
      if (!answerWasAccepted(nextAgentText, currentIndex)) {
        continue;
      }
      const key = CV_BUILDER_TURNS[currentIndex].answerKey;
      acceptedByKey.set(key, answer);
      currentIndex = nextAcceptedIndex(nextAgentText, currentIndex);
    }
  }

  for (const turn of CV_BUILDER_TURNS) {
    const answer = acceptedByKey.get(turn.answerKey);
    if (!answer) {
      continue;
    }
    const section = SECTION_BY_KEY[turn.answerKey] ?? "CV";
    const items = sections.get(section) ?? [];
    items.push({
      key: turn.answerKey,
      label: LABELS[turn.answerKey] ?? turn.answerKey,
      answer,
    });
    sections.set(section, items);
  }

  return {
    collected: acceptedByKey.size,
    total: CV_BUILDER_TURNS.length,
    active: conversation?.cvBuilderActive === true,
    complete:
      acceptedByKey.size >= CV_BUILDER_TURNS.length ||
      (conversation?.cvBuilderActive === false && acceptedByKey.size > 0),
    sections: Array.from(sections.entries()).map(([label, items]) => ({
      id: label,
      label,
      items,
    })),
  };
}

export function loadCvBuilderProgress(userId: number | null): CvBuilderProgress {
  if (userId == null) {
    return buildCvProgressFromConversation(null);
  }
  return buildCvProgressFromConversation(loadAssistantConversation(userId));
}

export function cvBuilderProgressStorageKey(userId: number): string {
  return assistantConversationStorageKey(userId);
}
