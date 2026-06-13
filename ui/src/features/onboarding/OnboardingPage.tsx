import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { onboardingApi } from "../../api/endpoints/onboarding";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField } from "../../components/ui/Field";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import { ONBOARDING_STEPS } from "./onboardingSteps";
import { StructuredPreview } from "./StructuredPreview";

/** Guided wizard: free-text answers reformulated by the local LLM, step by step. */
export function OnboardingPage() {
  const navigate = useNavigate();
  const { notify } = useToast();
  const { refreshMe } = useAuth();
  const progressQuery = useQuery(() => onboardingApi.progress(), []);

  const [activeStep, setActiveStep] = useState<number | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [structured, setStructured] = useState<Record<string, unknown> | null>(null);

  const completedSteps = useMemo(
    () => asArray<number>(progressQuery.data?.completed_steps),
    [progressQuery.data],
  );
  const currentStep =
    activeStep ?? (progressQuery.data ? progressQuery.data.current_step : 1);
  const stepDef =
    ONBOARDING_STEPS.find((item) => item.step === currentStep) ?? ONBOARDING_STEPS[0];

  const analyze = useAction(
    () => onboardingApi.submitStep(stepDef.step, answers, { complete: false }),
    {
      onSuccess: (result) => setStructured(result.structured ?? {}),
    },
  );

  const validate = useAction(
    () => onboardingApi.submitStep(stepDef.step, answers, { complete: true }),
    {
      onSuccess: () => {
        notify(`Étape ${stepDef.step} validée ✓`, "success");
        setAnswers({});
        setStructured(null);
        setActiveStep(null);
        progressQuery.refetch();
      },
    },
  );

  const finish = useAction(() => onboardingApi.complete(), {
    onSuccess: async () => {
      notify("Profil complet ! L'automatisation est maintenant possible.", "success");
      await refreshMe();
      navigate("/");
    },
  });

  const hasAnswers = Object.values(answers).some((value) => value.trim() !== "");
  const allDone = completedSteps.length >= ONBOARDING_STEPS.length;

  return (
    <>
      <PageHeader
        title="Construisons votre profil"
        subtitle="5 étapes en langage libre — FastJob structure tout pour vous."
      />
      <AsyncView
        loading={progressQuery.loading}
        error={progressQuery.error}
        data={progressQuery.data}
        onRetry={progressQuery.refetch}
      >
        {() => (
          <div className="stack" style={{ maxWidth: 760 }}>
            <Card>
              <div className="stack-sm">
                <div className="row">
                  <span className="small muted">
                    {completedSteps.length} / {ONBOARDING_STEPS.length} étapes
                    validées
                  </span>
                  <span className="spacer" />
                  {allDone && (
                    <Button busy={finish.pending} onClick={() => void finish.run()}>
                      Terminer l'onboarding ✓
                    </Button>
                  )}
                </div>
                <ProgressBar ratio={completedSteps.length / ONBOARDING_STEPS.length} />
                <div className="row-wrap">
                  {ONBOARDING_STEPS.map((item) => (
                    <button
                      key={item.step}
                      type="button"
                      className={
                        item.step === currentStep
                          ? "badge badge--brand"
                          : completedSteps.includes(item.step)
                            ? "badge badge--ok"
                            : "badge"
                      }
                      style={{ cursor: "pointer", border: 0 }}
                      onClick={() => {
                        setActiveStep(item.step);
                        setAnswers({});
                        setStructured(null);
                      }}
                    >
                      {completedSteps.includes(item.step) ? "✓ " : ""}
                      {item.step}. {item.title}
                    </button>
                  ))}
                </div>
              </div>
            </Card>

            <Card title={`Étape ${stepDef.step} — ${stepDef.title}`}>
              <div className="stack">
                <p className="small muted">{stepDef.description}</p>
                <RiskBanner kinds={["llm"]} tone="info">
                  Vos réponses sont reformulées par le modèle local (Ollama).
                  Rien ne quitte votre machine.
                </RiskBanner>
                {stepDef.fields.map((field) => (
                  <TextAreaField
                    key={field.id}
                    label={field.label}
                    placeholder={field.placeholder}
                    value={answers[field.id] ?? ""}
                    onChange={(event) =>
                      setAnswers((current) => ({
                        ...current,
                        [field.id]: event.target.value,
                      }))
                    }
                  />
                ))}
                {(analyze.error || validate.error || finish.error) && (
                  <p className="small text-danger" role="alert">
                    {(analyze.error ?? validate.error ?? finish.error)?.message}
                  </p>
                )}
                <div className="row-wrap">
                  <Button
                    variant="outline"
                    busy={analyze.pending}
                    disabled={!hasAnswers}
                    onClick={() => void analyze.run()}
                  >
                    🔍 Analyser mes réponses
                  </Button>
                  <Button
                    busy={validate.pending}
                    disabled={!hasAnswers}
                    onClick={() => void validate.run()}
                  >
                    Valider cette étape →
                  </Button>
                </div>
                {structured && (
                  <Card title="Ce que FastJob a compris" className="card">
                    <StructuredPreview structured={structured} />
                  </Card>
                )}
              </div>
            </Card>
          </div>
        )}
      </AsyncView>
    </>
  );
}
