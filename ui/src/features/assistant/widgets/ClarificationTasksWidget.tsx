import { useMemo, useState } from "react";
import { workflowApi } from "../../../api/endpoints/workflow";
import type { ClarificationTask } from "../../../api/types";
import { AsyncView } from "../../../components/ui/AsyncView";
import { Badge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { TextAreaField } from "../../../components/ui/Field";
import { useAction } from "../../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../../hooks/useQuery";
import { formatNumber } from "../../../lib/format";
import { useToast } from "../../../state/ToastContext";
import { WidgetShell } from "./WidgetShell";

function ClarificationTaskCard({
  task,
  onAnswered,
}: {
  task: ClarificationTask;
  onAnswered?: () => void;
}) {
  const { notify } = useToast();
  const [answer, setAnswer] = useState(task.answer_value ?? "");

  const save = useAction(
    () =>
      workflowApi.answerClarificationTask(task.clarification_key, {
        answer_value: answer,
        answer_source: "assistant_chat",
        apply_to_profile: true,
      }),
    {
      onSuccess: (result) => {
        const updates = Object.keys(result.profile_updates || {});
        invalidateQueryCache("workflow.clarification-tasks");
        invalidateQueryCache("profile.");
        invalidateQueryCache("assistant.");
        notify(
          updates.length > 0
            ? `Reponse enregistree et profil mis a jour (${updates.length})`
            : "Reponse enregistree",
          "success",
        );
        onAnswered?.();
      },
    },
  );

  return (
    <div className="clarification-task">
      <div className="stack-sm">
        <div className="row-wrap">
          <Badge tone={task.reusable ? "brand" : "neutral"}>
            {task.reusable ? "Reutilisable" : "Ponctuel"}
          </Badge>
          {task.blocker_count > 0 && (
            <Badge tone="warn">{formatNumber(task.blocker_count)} blocage(s)</Badge>
          )}
          {task.sensitive && <Badge tone="danger">Sensible</Badge>}
        </div>
        <strong>{task.question}</strong>
        <p className="small muted">
          Champ vise: {task.target_field} · Raison: {task.reason}
        </p>
        <TextAreaField
          label="Votre reponse"
          placeholder="Ex. : https://linkedin.com/in/... ou une precision utile"
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
        />
        <div className="row-wrap">
          <Button
            busy={save.pending}
            disabled={answer.trim().length === 0}
            onClick={() => void save.run()}
          >
            Enregistrer cette reponse
          </Button>
        </div>
        {save.error && (
          <p className="small text-danger" role="alert">
            {save.error.message}
          </p>
        )}
      </div>
    </div>
  );
}

export function ClarificationTasksWidget({
  onRefreshContext,
}: {
  onRefreshContext?: () => void;
}) {
  const query = useQuery(() => workflowApi.clarificationTasks(), [], {
    cacheKey: "workflow.clarification-tasks",
  });
  const tasks = useMemo(() => query.data?.tasks ?? [], [query.data?.tasks]);

  return (
    <WidgetShell
      title="Questions en attente"
      icon="assistant"
      to="/applications"
      toLabel="Voir les candidatures completement"
    >
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {() =>
          tasks.length === 0 ? (
            <p className="small muted">
              Aucune question ouverte. FastJob a deja les informations reutilisables
              dont il a besoin ici.
            </p>
          ) : (
            <div className="stack-sm">
              <p className="muted">
                Certaines candidatures ou preuves demandent encore une precision.
                Repondez ici: FastJob reutilisera ces informations la ou c'est utile.
              </p>
              {tasks.map((task) => (
                <ClarificationTaskCard
                  key={task.clarification_key}
                  task={task}
                  onAnswered={() => {
                    query.refetch();
                    onRefreshContext?.();
                  }}
                />
              ))}
            </div>
          )
        }
      </AsyncView>
    </WidgetShell>
  );
}
