import { useState } from "react";
import { interviewApi } from "../../api/endpoints/interview";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { asArray, asString, unwrap } from "../../lib/format";

/** Training simulation: question → answer → next question → final feedback. */
export function SimulationCard({ sessionId }: { sessionId: number }) {
  const [answer, setAnswer] = useState("");
  const [currentQuestion, setCurrentQuestion] = useState<string | null>(null);
  const [tips, setTips] = useState<string[]>([]);
  const [finished, setFinished] = useState(false);

  const extractQuestion = (payload: unknown) => {
    const record = unwrap(payload);
    const question = asString(
      record.question ?? record.next_question ?? record.first_question,
      "",
    );
    setTips(asArray<string>(record.tips ?? record.advice).map(String));
    if (question) {
      setCurrentQuestion(question);
      setFinished(false);
    } else {
      setCurrentQuestion(null);
      setFinished(true);
    }
  };

  const start = useAction(() => interviewApi.simulate(sessionId), {
    onSuccess: extractQuestion,
  });

  const respond = useAction(
    () => interviewApi.respond(sessionId, answer),
    {
      onSuccess: (payload) => {
        setAnswer("");
        extractQuestion(payload);
      },
    },
  );

  const feedback = useAction(() => interviewApi.simulationFeedback(sessionId));
  const feedbackData = feedback.result ? unwrap(feedback.result) : null;

  return (
    <Card title="Simulation d'entretien">
      <div className="stack">
        <p className="small muted">
          Entraînez-vous : FastJob vous pose les questions probables et vous
          fait un bilan à la fin.
        </p>
        <div className="row-wrap">
          <Button busy={start.pending} onClick={() => void start.run()}>
            🎬 {currentQuestion ? "Recommencer" : "Démarrer la simulation"}
          </Button>
          <Button
            variant="outline"
            busy={feedback.pending}
            onClick={() => void feedback.run()}
          >
            📋 Obtenir le bilan
          </Button>
        </div>
        {(start.error || respond.error || feedback.error) && (
          <p className="small text-danger">
            {(start.error ?? respond.error ?? feedback.error)?.message}
          </p>
        )}

        {currentQuestion && (
          <div className="stack-sm">
            <div className="risk-banner risk-banner--info">
              <span aria-hidden>🎤</span>
              <strong>{currentQuestion}</strong>
            </div>
            {tips.length > 0 && (
              <ul className="small muted" style={{ margin: 0, paddingLeft: 18 }}>
                {tips.map((tip) => (
                  <li key={tip}>{tip}</li>
                ))}
              </ul>
            )}
            <TextAreaField
              label="Votre réponse"
              rows={4}
              value={answer}
              onChange={(event) => setAnswer(event.target.value)}
            />
            <div>
              <Button
                busy={respond.pending}
                disabled={!answer.trim()}
                onClick={() => void respond.run()}
              >
                Répondre →
              </Button>
            </div>
          </div>
        )}

        {finished && !currentQuestion && (
          <p className="small text-ok">
            Simulation terminée — demandez le bilan pour voir vos points forts.
          </p>
        )}

        {feedbackData && (
          <dl className="kv">
            {Object.entries(feedbackData)
              .filter(([, value]) => value !== null && value !== "")
              .map(([key, value]) => (
                <div key={key} style={{ display: "contents" }}>
                  <dt>{key.split("_").join(" ")}</dt>
                  <dd className="prewrap">
                    {typeof value === "object"
                      ? JSON.stringify(value, null, 1)
                      : asString(value)}
                  </dd>
                </div>
              ))}
          </dl>
        )}
      </div>
    </Card>
  );
}
