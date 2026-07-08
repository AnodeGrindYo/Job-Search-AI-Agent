import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { onboardingApi } from "../../api/endpoints/onboarding";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField } from "../../components/ui/Field";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../hooks/useQuery";
import { asArray } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import { ONBOARDING_STEPS } from "./onboardingSteps";
import { StructuredPreview } from "./StructuredPreview";

/** Gentle profile starter: CV first, optional short answers when useful. */
export function OnboardingPage() {
  const navigate = useNavigate();
  const { notify } = useToast();
  const { refreshMe } = useAuth();
  const progressQuery = useQuery(() => onboardingApi.progress(), [], {
    cacheKey: "onboarding.progress",
  });

  const [activeStep, setActiveStep] = useState<number | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [structured, setStructured] = useState<Record<string, unknown> | null>(null);
  const [showWizard, setShowWizard] = useState(false);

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
        notify(`Reponse ${stepDef.step} enregistree`, "success");
        setAnswers({});
        setStructured(null);
        setActiveStep(null);
        invalidateQueryCache("onboarding.");
        invalidateQueryCache("auth.onboarding-gate");
        invalidateQueryCache("profile.");
        invalidateQueryCache("assistant.");
        progressQuery.refetch();
      },
    },
  );

  const finish = useAction(() => onboardingApi.complete(), {
    onSuccess: async () => {
      notify("Profil enregistre. FastJob peut preparer la suite.", "success");
      invalidateQueryCache("onboarding.");
      invalidateQueryCache("auth.onboarding-gate");
      invalidateQueryCache("profile.");
      invalidateQueryCache("assistant.");
      await refreshMe();
      navigate("/");
    },
  });

  const hasAnswers = Object.values(answers).some((value) => value.trim() !== "");
  const allDone = completedSteps.length >= ONBOARDING_STEPS.length;

  const jumpToStep = (step: number) => {
    setActiveStep(step);
    setAnswers({});
    setStructured(null);
    setShowWizard(true);
  };

  const skipCurrentQuestion = () => {
    const nextStep = stepDef.step >= ONBOARDING_STEPS.length ? 1 : stepDef.step + 1;
    jumpToStep(nextStep);
  };

  return (
    <>
      <PageHeader
        title="Donnez juste assez pour que FastJob commence"
        subtitle="Le plus simple est d'importer votre CV. Les questions sont un secours, pas un devoir."
      />
      <AsyncView
        loading={progressQuery.loading}
        error={progressQuery.error}
        data={progressQuery.data}
        onRetry={progressQuery.refetch}
      >
        {() => (
          <div className="stack" style={{ maxWidth: 760 }}>
            {!showWizard && !allDone && (
              <Card title="Commencer sans se prendre la tete">
                <div className="stack">
                  <p className="muted">
                    FastJob doit porter la recherche pour vous. Donnez un CV si vous
                    en avez un; sinon, repondez a quelques questions courtes. Vous
                    pourrez corriger plus tard.
                  </p>
                  <div className="row-wrap">
                    <Link to="/cv?tab=import" className="btn">
                      Importer mon CV
                    </Link>
                    <Button variant="outline" onClick={() => setShowWizard(true)}>
                      Je n'ai pas de CV sous la main
                    </Button>
                    <Link to="/" className="btn btn--ghost">
                      FastJob fera avec pour l'instant
                    </Link>
                  </div>
                  <p className="small muted">
                    Aucun envoi reel ne partira depuis cet ecran. L'objectif est
                    seulement d'obtenir assez de contexte pour que l'agent prepare
                    une mission.
                  </p>
                </div>
              </Card>
            )}

            <Card>
              <div className="stack-sm">
                <div className="row">
                  <span className="small muted">
                    {completedSteps.length} / {ONBOARDING_STEPS.length} reponses
                    enregistrees
                  </span>
                  <span className="spacer" />
                  {!allDone && showWizard && (
                    <Button variant="ghost" size="sm" onClick={() => setShowWizard(false)}>
                      Revenir aux choix simples
                    </Button>
                  )}
                  {allDone && (
                    <Button busy={finish.pending} onClick={() => void finish.run()}>
                      Confier la suite a FastJob
                    </Button>
                  )}
                </div>
                <ProgressBar ratio={completedSteps.length / ONBOARDING_STEPS.length} />
                {showWizard && (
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
                        onClick={() => jumpToStep(item.step)}
                      >
                        {item.step}. {item.title}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </Card>

            {(showWizard || allDone) && (
              <Card
                title={`${stepDef.step}. ${stepDef.title}`}
                actions={
                  !allDone && (
                    <Button variant="ghost" size="sm" onClick={skipCurrentQuestion}>
                      Passer cette question
                    </Button>
                  )
                }
              >
                <div className="stack">
                  <p className="small muted">{stepDef.description}</p>
                  <RiskBanner kinds={["llm"]} tone="info">
                    Si vous demandez l'analyse, le moteur IA configure par
                    FastJob reformule vos reponses pour structurer le profil.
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
                      Voir ce que FastJob comprend
                    </Button>
                    <Button
                      busy={validate.pending}
                      disabled={!hasAnswers}
                      onClick={() => void validate.run()}
                    >
                      Enregistrer cette reponse
                    </Button>
                    <Link to="/" className="btn btn--ghost">
                      Reprendre plus tard
                    </Link>
                  </div>
                  {structured && (
                    <Card title="Ce que FastJob a compris" className="card">
                      <StructuredPreview structured={structured} />
                    </Card>
                  )}
                </div>
              </Card>
            )}
          </div>
        )}
      </AsyncView>
    </>
  );
}
