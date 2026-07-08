import { useEffect, useMemo, useRef, useState } from "react";
import { interviewApi } from "../../api/endpoints/interview";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ChatConversation, type ChatMessage } from "../../components/ui/ChatConversation";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asRecord, asString, formatScore, unwrap } from "../../lib/format";

let seq = 0;
const nextId = () => `sim-${++seq}`;

function questionText(question: unknown): string {
  return asString(asRecord(question).text, "");
}

/** Build the transcript bubbles from already-stored responses. */
function transcriptFromResponses(responses: Record<string, unknown>[]): ChatMessage[] {
  const messages: ChatMessage[] = [];
  for (const response of responses) {
    messages.push({
      id: nextId(),
      role: "agent",
      content: asString(response.question_text),
    });
    messages.push({
      id: nextId(),
      role: "user",
      content: asString(response.answer_text),
    });
    const feedback = asString(response.feedback, "");
    if (feedback) {
      messages.push({
        id: nextId(),
        role: "agent",
        rich: true,
        content: (
          <span className="small">
            {feedback}
            {response.score != null ? ` · score ${formatScore(response.score)}` : ""}
          </span>
        ),
      });
    }
  }
  return messages;
}

/** Training simulation rendered as a chat with the AI interview coach. */
export function SimulationCard({ sessionId }: { sessionId: number }) {
  const detail = useQuery(() => interviewApi.get(sessionId), [sessionId], {
    cacheKey: `interviews.detail.${sessionId}`,
  });

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [phase, setPhase] = useState<"idle" | "active" | "done">("idle");
  const [pending, setPending] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const initialised = useRef(false);

  // Seed the transcript from the loaded session exactly once.
  const session = useMemo(() => unwrap(detail.data ?? {}), [detail.data]);
  useEffect(() => {
    if (initialised.current || detail.data == null) {
      return;
    }
    initialised.current = true;
    const responses = asArray<Record<string, unknown>>(session.responses);
    const questions = asArray<Record<string, unknown>>(session.questions);
    const seeded = transcriptFromResponses(responses);

    if (questions.length > 0 && responses.length >= questions.length) {
      setMessages(seeded);
      setPhase("done");
    } else if (questions.length > 0) {
      // Simulation in progress — show the next pending question.
      seeded.push({
        id: nextId(),
        role: "agent",
        content: questionText(questions[responses.length]),
      });
      setMessages(seeded);
      setPhase("active");
    } else {
      setMessages([]);
      setPhase("idle");
    }
  }, [detail.data, session]);

  const append = (message: ChatMessage) =>
    setMessages((current) => [...current, message]);

  const start = useAction(() => interviewApi.simulate(sessionId), {
    onSuccess: (result) => {
      const data = unwrap(result);
      const question = asString(
        data.first_question ?? questionText(data.current_question),
        "",
      );
      setMessages(
        question
          ? [{ id: nextId(), role: "agent", content: question }]
          : [],
      );
      setPhase("active");
    },
    onError: (error) => setActionError(error.message),
  });

  const respond = async (text: string) => {
    setPending(true);
    setActionError(null);
    append({ id: nextId(), role: "user", content: text });
    try {
      const raw = await interviewApi.respond(sessionId, text);
      const data = unwrap(raw);
      const response = asRecord(data.response);
      const feedback = asString(response.feedback, "");
      if (feedback) {
        append({
          id: nextId(),
          role: "agent",
          rich: true,
          content: (
            <span className="small">
              {feedback}
              {response.score != null ? ` · score ${formatScore(response.score)}` : ""}
            </span>
          ),
        });
      }
      if (data.completed === true) {
        append({
          id: nextId(),
          role: "agent",
          content: "Simulation terminée Demandez votre bilan complet ci-dessous.",
        });
        setPhase("done");
      } else {
        append({ id: nextId(), role: "agent", content: questionText(data.next_question) });
      }
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Erreur");
    } finally {
      setPending(false);
    }
  };

  const feedback = useAction(() => interviewApi.simulationFeedback(sessionId), {
    onError: (error) => setActionError(error.message),
  });
  const debrief = feedback.result ? unwrap(feedback.result) : null;

  return (
    <Card title="Simulation d'entretien">
      <AsyncView
        loading={detail.loading}
        error={detail.error}
        data={detail.data}
        onRetry={detail.refetch}
      >
        {() => (
          <div className="stack">
            {actionError && <p className="small text-danger">{actionError}</p>}

            {phase === "idle" ? (
              <div className="stack-sm">
                <p className="small muted">
                  Entraînez-vous : le coach IA vous pose les questions probables
                  de cet entretien et vous fait un bilan à la fin.
                </p>
                <div>
                  <Button busy={start.pending} onClick={() => void start.run()}>
                    Démarrer la simulation
                  </Button>
                </div>
              </div>
            ) : (
              <ChatConversation
                messages={messages}
                onSend={(text) => void respond(text)}
                pending={pending}
                placeholder="Tapez votre réponse…"
                disabled={phase === "done"}
                footer={
                  phase === "done" ? (
                    <Button
                      variant="outline"
                      busy={feedback.pending}
                      onClick={() => void feedback.run()}
                    >
                      Obtenir mon bilan
                    </Button>
                  ) : undefined
                }
              />
            )}

            {debrief && (
              <Card title="Bilan de la simulation">
                <div className="stack-sm">
                  <div className="row-wrap">
                    <span className="badge badge--brand">
                      Score global : {formatScore(debrief.overall_score)}
                    </span>
                    <span className="badge">
                      {asString(debrief.answered, "0")}/
                      {asString(debrief.total_questions, "0")} questions
                    </span>
                  </div>
                  {asArray<string>(debrief.strengths).length > 0 && (
                    <div>
                      <strong className="small text-ok">Points forts</strong>
                      <ul className="small" style={{ margin: "4px 0 0", paddingLeft: 18 }}>
                        {asArray<string>(debrief.strengths).map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {asArray<string>(debrief.improvements).length > 0 && (
                    <div>
                      <strong className="small text-danger">À améliorer</strong>
                      <ul className="small" style={{ margin: "4px 0 0", paddingLeft: 18 }}>
                        {asArray<string>(debrief.improvements).map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </Card>
            )}
          </div>
        )}
      </AsyncView>
    </Card>
  );
}
