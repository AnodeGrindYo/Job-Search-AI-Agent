import { http } from "../http";
import type { GameConsent, GameSession, Loose } from "../types";

export type GameCommand = "scan" | "qualify" | "build-drafts" | "pause" | "resume";

export const gameApi = {
  state: () => http.get<Loose>("/game/state"),
  session: () => http.get<GameSession>("/game/session"),
  saveSession: (payload: Partial<GameSession>) =>
    http.put<GameSession>("/game/session", payload),
  consent: () => http.get<GameConsent>("/game/consent"),
  saveConsent: (payload: Partial<GameConsent>) =>
    http.put<GameConsent>("/game/consent", payload),
  command: (command: GameCommand, dryRun = false) =>
    command === "pause"
      ? http.post<Loose>("/game/commands/pause")
      : http.post<Loose>(`/game/commands/${command}`, { dry_run: dryRun }),
};
