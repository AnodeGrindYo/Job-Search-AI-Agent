import { useMemo, useState } from "react";
import { authApi } from "../../../api/endpoints/auth";
import { onboardingApi } from "../../../api/endpoints/onboarding";
import { AsyncView } from "../../../components/ui/AsyncView";
import { Badge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { TextAreaField } from "../../../components/ui/Field";
import { ProgressBar } from "../../../components/ui/ProgressBar";
import { useAction } from "../../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../../hooks/useQuery";
import { useAuth } from "../../../state/AuthContext";
import { useToast } from "../../../state/ToastContext";
import { StructuredPreview } from "../../onboarding/StructuredPreview";
import { ONBOARDING_STEPS } from "../../onboarding/onboardingSteps";
import { WidgetShell } from "./WidgetShell";

export function OnboardingChecklistWidget({
  onRefreshContext,
}: {
  onRefreshContext?: () => void;
}) {
  const { notify } = useToast();
  const { refreshMe } = useAuth();
  const progressQuery = useQuery(() => onboardingApi.progress(), [], {
    cacheKey: "onboarding.progress",
  });
  const gateQuery = useQuery(() => authApi.onboardingGate(), [], {
    cacheKey: "auth.onboarding-gate",
  });

  const [activeStep, setActiveStep] = useState<number | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [structured, setStructured] = useState<Record<string, unknown> | null>(null);

  const completedSteps = Array.isArray(progressQuery.data?.completed_steps)
    ? progressQuery.data.completed_steps
    : [];
  const currentStepNumber = useMemo(() => {
    if (activeStep != null) {
      return activeStep;
    }
    const fromApi = Number(progressQuery.data?.current_step ?? 1);
    return fromApi >= 1 && fromApi <= ONBOARDING_STEPS.length ? fromApi : ONBOARDING_STEPS.length;
  }, [activeStep, progressQuery.data?.current_step]);
  const currentStep =
    ONBOARDING_STEPS.find((step) => step.step === currentStepNumber) ?? ONBOARDING_STEPS[0];
  const allDone = completedSteps.length >= ONBOARDING_STEPS.length;
  const hasAnswers = Object.values(answers).some((value) => value.trim() !== "");
  const gate = gateQuery.data;
  const blockers = [
    ...(Array.isArray(gate?.automation_gate?.missing_steps)
      ? gate.automation_gate.missing_steps
      : []),
    ...(Array.isArray(gate?.automation_gate?.missing_consents)
      ? gate.automation_gate.missing_consents
      : []),
  ];

  const analyze = useAction(
    () => onboardingApi.submitStep(currentStep.step, answers, { complete: false }),
    {
      onSuccess: (result) => {
        setStructured((result.structured ?? {}) as Record<string, unknown>);
      },
    },
  );

  const saveStep = useAction(
    () => onboardingApi.submitStep(currentStep.step, answers, { complete: true }),
    {
      onSuccess: async () => {
        notify(`Etape ${currentStep.step} enregistree`, "success");
        setAnswers({});
        setStructured(null);
        setActiveStep(null);
        invalidateQueryCache("onboarding.");
        invalidateQueryCache("auth.onboarding-gate");
        invalidateQueryCache("profile.");
        invalidateQueryCache("assistant.");
        progressQuery.refetch();
        gateQuery.refetch();
        await refreshMe();
        onRefreshContext?.();
      },
    },
  );

  const finish = useAction(() => onboardingApi.complete(), {
    onSuccess: async () => {
      notify("Onboarding valide. FastJob peut reprendre la mission.", "success");
      invalidateQueryCache("onboarding.");
      invalidateQueryCache("auth.onboarding-gate");
      invalidateQueryCache("profile.");
      invalidateQueryCache("assistant.");
      progressQuery.refetch();
      gateQuery.refetch();
      await refreshMe();
      onRefreshContext?.();
    },
  });

  const jumpToStep = (step: number) => {
    setActiveStep(step);
    setAnswers({});
    setStructured(null);
  };

  return (
    <WidgetShell title="Ce qu'il manque pour deleguer" icon="profile" to="/onboarding">
      <AsyncView
        loading={progressQuery.loading || gateQuery.loading}
        error={progressQuery.error ?? gateQuery.error}
        data={progressQuery.data}
        onRetry={() => {
          progressQuery.refetch();
          gateQuery.refetch();
        }}
      >
        {() => (
          <div className="stack-sm">
            <p className="muted">
              Repondez ici aux points qui manquent. Le but est de debloquer une mission
              exploitable, pas de vous faire remplir un long formulaire.
            </p>
            <div className="row-wrap">
              <Badge tone={allDone ? "ok" : "brand"}>
                {completedSteps.length} / {ONBOARDING_STEPS.length} etapes
              </Badge>
              {blockers.slice(0, 3).map((blocker) => (
                <Badge key={blocker} tone="warn">
                  {String(blocker)}
                </Badge>
              ))}
            </div>
            <ProgressBar ratio={completedSteps.length / ONBOARDING_STEPS.length} />
            <div className="row-wrap">
              {ONBOARDING_STEPS.map((step) => (
                <button
                  key={step.step}
                  type="button"
                  className={
                    step.step === currentStep.step
                      ? "badge badge--brand"
                      : completedSteps.includes(step.step)
                        ? "badge badge--ok"
                        : "badge"
                  }
                  style={{ cursor: "pointer", border: 0 }}
                  onClick={() => jumpToStep(step.step)}
                >
                  {step.step}. {step.title}
                </button>
              ))}
            </div>
            {!allDone ? (
              <div className="stack-sm">
                <strong>
                  {currentStep.step}. {currentStep.title}
                </strong>
                <p className="small muted">{currentStep.description}</p>
                {currentStep.fields.map((field) => (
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
                    busy={saveStep.pending}
                    disabled={!hasAnswers}
                    onClick={() => void saveStep.run()}
                  >
                    Enregistrer cette etape
                  </Button>
                </div>
                {(analyze.error || saveStep.error) && (
                  <p className="small text-danger" role="alert">
                    {(analyze.error ?? saveStep.error)?.message}
                  </p>
                )}
                {structured && <StructuredPreview structured={structured} />}
              </div>
            ) : (
              <div className="stack-sm">
                <p className="small muted">
                  Les reponses de base sont enregistrees. Il reste juste a valider le
                  dossier pour relancer l'agent.
                </p>
                <div className="row-wrap">
                  <Button busy={finish.pending} onClick={() => void finish.run()}>
                    Valider et reprendre la mission
                  </Button>
                </div>
                {finish.error && (
                  <p className="small text-danger" role="alert">
                    {finish.error.message}
                  </p>
                )}
              </div>
            )}
          </div>
        )}
      </AsyncView>
    </WidgetShell>
  );
}
