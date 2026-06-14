import { http } from "../http";
import type {
  Loose,
  OnboardingProgress,
  OnboardingStepResult,
} from "../types";

export const onboardingApi = {
  progress: () => http.get<OnboardingProgress>("/onboarding/progress"),
  submitStep: (
    step: number,
    answers: Record<string, unknown>,
    options?: { language?: string; complete?: boolean },
  ) =>
    http.post<OnboardingStepResult>(`/onboarding/step/${step}`, {
      language: options?.language ?? "fr",
      answers,
      complete: options?.complete ?? false,
    }),
  complete: (language = "fr") =>
    http.put<Loose>("/onboarding/complete", { language }),
};
