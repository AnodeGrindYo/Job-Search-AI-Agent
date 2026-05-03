import { useEffect, useMemo, useState } from "react";

import { ApiClientError, apiClient } from "./api";

type OnboardingLanguage = "fr" | "en" | "es";

type OnboardingStepResponse = {
  step: number;
  language: OnboardingLanguage;
  structured: Record<string, unknown>;
  completed_steps: number[];
  current_step: number;
  profile_complete: boolean;
};

type OnboardingProgressResponse = {
  completed_steps: number[];
  current_step: number;
  profile_complete: boolean;
  language: OnboardingLanguage | null;
  profile: Record<string, unknown>;
};

type StepDefinition = {
  id: number;
  title: string;
  prompt: string;
  field: string;
  placeholder: string;
};

type PageState =
  | { status: "loading" }
  | { status: "ready"; progress: OnboardingProgressResponse }
  | { status: "error"; message: string };

type SubmitState =
  | { status: "idle" }
  | { status: "running"; label: string }
  | { status: "ok"; label: string }
  | { status: "error"; label: string };

const STEP_DEFINITIONS: StepDefinition[] = [
  {
    id: 1,
    title: "Background",
    prompt: "What work, studies, projects, and transitions should the profile remember?",
    field: "background",
    placeholder: "Backend developer, career switch, apprenticeship, freelance missions...",
  },
  {
    id: 2,
    title: "Skills",
    prompt: "Which skills, tools, languages, and working habits matter most?",
    field: "skills",
    placeholder: "Python, FastAPI, React, SQL, testing, product thinking...",
  },
  {
    id: 3,
    title: "Targets",
    prompt: "Which roles, locations, remote options, and salary range fit the search?",
    field: "targets",
    placeholder: "Backend engineer, Toulouse, full remote, 55k EUR minimum...",
  },
  {
    id: 4,
    title: "Preferences",
    prompt: "Which sectors, companies, constraints, and portfolio links should guide filtering?",
    field: "preferences",
    placeholder: "Avoid gambling, prefer AI tooling, portfolio URL, blocked employers...",
  },
  {
    id: 5,
    title: "Review",
    prompt: "What final nuance should shape the profile before it becomes active?",
    field: "review",
    placeholder: "Tone, seniority, relocation limits, interview concerns, personal priorities...",
  },
];

const LANGUAGE_LABELS: Record<OnboardingLanguage, string> = {
  fr: "FR",
  en: "EN",
  es: "ES",
};

function errorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    return `${error.status}: ${error.message}`;
  }
  return error instanceof Error ? error.message : "Unknown error";
}

function formatStructuredValue(value: unknown): string {
  if (Array.isArray(value)) {
    return value
      .map((item) =>
        typeof item === "object" && item !== null
          ? JSON.stringify(item)
          : String(item),
      )
      .join(", ");
  }
  if (typeof value === "object" && value !== null) {
    return JSON.stringify(value);
  }
  if (value === null || value === undefined || value === "") {
    return "n/a";
  }
  return String(value);
}

function completedSet(progress: OnboardingProgressResponse): Set<number> {
  return new Set(progress.completed_steps);
}

async function loadProgress(): Promise<OnboardingProgressResponse> {
  return apiClient.get<OnboardingProgressResponse>("/onboarding/progress");
}

export function OnboardingPage() {
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [activeStep, setActiveStep] = useState(1);
  const [language, setLanguage] = useState<OnboardingLanguage>("fr");
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [lastStructured, setLastStructured] = useState<Record<string, unknown>>({});
  const [submitState, setSubmitState] = useState<SubmitState>({ status: "idle" });

  useEffect(() => {
    let active = true;
    loadProgress()
      .then((progress) => {
        if (!active) {
          return;
        }
        setPageState({ status: "ready", progress });
        setLanguage(progress.language ?? "fr");
        setActiveStep(Math.min(progress.current_step, STEP_DEFINITIONS.length));
      })
      .catch((error) => {
        if (active) {
          setPageState({ status: "error", message: errorMessage(error) });
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const currentStep = STEP_DEFINITIONS[activeStep - 1] ?? STEP_DEFINITIONS[0];
  const completion = useMemo(() => {
    if (pageState.status !== "ready") {
      return new Set<number>();
    }
    return completedSet(pageState.progress);
  }, [pageState]);
  const completeCount = completion.size;
  const canSubmit = (answers[activeStep] ?? "").trim().length > 0;
  const structuredEntries = Object.entries(lastStructured).filter(
    ([, value]) => value !== undefined,
  );

  async function refreshProgress() {
    const progress = await loadProgress();
    setPageState({ status: "ready", progress });
    setLanguage(progress.language ?? language);
    return progress;
  }

  async function handleSubmitStep() {
    if (!canSubmit || submitState.status === "running") {
      return;
    }
    setSubmitState({ status: "running", label: `Saving step ${activeStep}` });
    try {
      const payload = await apiClient.post<
        { language: OnboardingLanguage; answers: Record<string, string>; complete: boolean },
        OnboardingStepResponse
      >(`/onboarding/step/${activeStep}`, {
        language,
        answers: { [currentStep.field]: answers[activeStep].trim() },
        complete: true,
      });
      setLastStructured(payload.structured);
      const progress = await refreshProgress();
      setSubmitState({ status: "ok", label: `Step ${activeStep} saved` });
      if (!progress.profile_complete) {
        setActiveStep(Math.min(payload.current_step, STEP_DEFINITIONS.length));
      }
    } catch (error) {
      setSubmitState({ status: "error", label: errorMessage(error) });
    }
  }

  async function handleComplete() {
    setSubmitState({ status: "running", label: "Completing onboarding" });
    try {
      await apiClient.put<{ language: OnboardingLanguage }, { profile: unknown; message: string }>(
        "/onboarding/complete",
        { language },
      );
      await refreshProgress();
      setSubmitState({ status: "ok", label: "Onboarding complete" });
    } catch (error) {
      setSubmitState({ status: "error", label: errorMessage(error) });
    }
  }

  if (pageState.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Onboarding</p>
          <h1>Loading onboarding state</h1>
          <p className="page-panel__description">Fetching the persisted profile intake state.</p>
        </div>
      </section>
    );
  }

  if (pageState.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Onboarding</p>
          <h1>Onboarding unavailable</h1>
          <p className="page-panel__description">{pageState.message}</p>
        </div>
      </section>
    );
  }

  const { progress } = pageState;

  return (
    <section className="onboarding-page">
      <div className="onboarding-grid">
        <article className="dashboard-panel onboarding-hero">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Guided intake</p>
              <h3>Universal onboarding</h3>
            </div>
            <span
              className={`status-badge status-badge--${progress.profile_complete ? "live" : "muted"}`}
            >
              {completeCount}/{STEP_DEFINITIONS.length} steps
            </span>
          </div>

          <div className="onboarding-progress" aria-label="Onboarding steps">
            {STEP_DEFINITIONS.map((step) => (
              <button
                type="button"
                key={step.id}
                className={
                  step.id === activeStep
                    ? "onboarding-step onboarding-step--active"
                    : completion.has(step.id)
                      ? "onboarding-step onboarding-step--done"
                      : "onboarding-step"
                }
                onClick={() => setActiveStep(step.id)}
              >
                <span>{step.id}</span>
                <strong>{step.title}</strong>
              </button>
            ))}
          </div>

          <div className="onboarding-language-row" aria-label="Language">
            {(Object.keys(LANGUAGE_LABELS) as OnboardingLanguage[]).map((key) => (
              <button
                type="button"
                key={key}
                className={language === key ? "control-pill control-pill--active" : "control-pill"}
                onClick={() => setLanguage(key)}
              >
                {LANGUAGE_LABELS[key]}
              </button>
            ))}
          </div>
        </article>

        <article className="dashboard-panel onboarding-main">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Step {currentStep.id}</p>
              <h3>{currentStep.title}</h3>
            </div>
            <span
              className={`status-badge status-badge--${completion.has(currentStep.id) ? "live" : "muted"}`}
            >
              {completion.has(currentStep.id) ? "saved" : "open"}
            </span>
          </div>

          <label className="field onboarding-answer-field">
            <span>{currentStep.prompt}</span>
            <textarea
              rows={9}
              value={answers[activeStep] ?? ""}
              placeholder={currentStep.placeholder}
              onChange={(event) =>
                setAnswers((current) => ({ ...current, [activeStep]: event.target.value }))
              }
            />
          </label>

          <div className="control-actions">
            <button
              type="button"
              className="primary-action"
              disabled={!canSubmit || submitState.status === "running"}
              onClick={() => {
                void handleSubmitStep();
              }}
            >
              Save step
            </button>
            <button
              type="button"
              className="secondary-action"
              disabled={!progress.profile_complete || submitState.status === "running"}
              onClick={() => {
                void handleComplete();
              }}
            >
              Complete
            </button>
          </div>

          <div
            className={
              submitState.status === "error"
                ? "action-banner action-banner--error"
                : submitState.status === "ok"
                  ? "action-banner action-banner--ok"
                  : "action-banner"
            }
          >
            <strong>{submitState.status === "idle" ? "No pending step action" : submitState.label}</strong>
            <span>
              Current language {LANGUAGE_LABELS[language]}; next backend step{" "}
              {Math.min(progress.current_step, STEP_DEFINITIONS.length)}.
            </span>
          </div>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Structured output</p>
              <h3>Latest saved fields</h3>
            </div>
          </div>
          {structuredEntries.length === 0 ? (
            <p className="dashboard-note">No step has returned structured fields in this session.</p>
          ) : (
            <div className="onboarding-field-list">
              {structuredEntries.map(([key, value]) => (
                <div className="coverage-row" key={key}>
                  <span>{key}</span>
                  <strong>{formatStructuredValue(value)}</strong>
                </div>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Persisted profile</p>
              <h3>Current state</h3>
            </div>
          </div>
          <div className="onboarding-profile-preview">
            <pre>{JSON.stringify(progress.profile, null, 2)}</pre>
          </div>
        </article>
      </div>
    </section>
  );
}
