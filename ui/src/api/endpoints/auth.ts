import { http } from "../http";
import type { AuthOnboarding, Loose, Me } from "../types";

export const authApi = {
  me: () => http.get<Me>("/auth/me"),
  onboardingGate: () => http.get<AuthOnboarding>("/auth/onboarding"),
  createSession: (email: string, label: string) =>
    http.post<Loose>("/auth/sessions", { email, label }),
  revokeCurrentSession: () => http.delete<Loose>("/auth/sessions/current"),
  listUsers: () => http.get<Loose[]>("/auth/users"),
  createUser: (email: string, displayName: string) =>
    http.post<Loose>("/auth/users", { email, display_name: displayName }),
};
