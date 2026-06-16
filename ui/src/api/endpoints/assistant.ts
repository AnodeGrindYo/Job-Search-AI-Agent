import { http } from "../http";
import type { AssistantReply } from "../types";

export const assistantApi = {
  bootstrap: () => http.get<AssistantReply>("/assistant/bootstrap"),
  respond: (message: string) =>
    http.post<AssistantReply>("/assistant/respond", { message }),
};
