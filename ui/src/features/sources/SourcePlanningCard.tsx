import { useState } from "react";
import { sourcesApi } from "../../api/endpoints/sources";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { SelectField, TextAreaField, TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { asArray, asRecord, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface SourcePlanningCardProps {
  sourceId: number;
  planning: unknown;
  onChanged: () => void;
}

/** Per-source crawl strategy override (priority, parser strategy, notes). */
export function SourcePlanningCard({
  sourceId,
  planning,
  onChanged,
}: SourcePlanningCardProps) {
  const { notify } = useToast();
  const record = asRecord(planning);
  const [form, setForm] = useState({
    crawl_priority: asString(record.crawl_priority, ""),
    target_page_type: asString(record.target_page_type, ""),
    parser_strategy: asString(record.parser_strategy, ""),
    pagination_expectation: asString(record.pagination_expectation, ""),
    notes: asArray<string>(record.notes).join("\n"),
    todos: asArray<string>(record.todos).join("\n"),
  });

  const save = useAction(
    () =>
      sourcesApi.savePlanning(sourceId, {
        crawl_priority: form.crawl_priority || null,
        target_page_type: form.target_page_type || null,
        parser_strategy: form.parser_strategy || null,
        pagination_expectation: form.pagination_expectation || null,
        notes: form.notes ? form.notes.split("\n").filter(Boolean) : null,
        todos: form.todos ? form.todos.split("\n").filter(Boolean) : null,
      }),
    {
      onSuccess: () => {
        notify("Planning enregistré ✓", "success");
        onChanged();
      },
    },
  );

  const remove = useAction(() => sourcesApi.deletePlanning(sourceId), {
    onSuccess: () => {
      notify("Planning personnalisé supprimé — retour au défaut.", "success");
      onChanged();
    },
  });

  const set = (key: keyof typeof form, value: string) =>
    setForm((current) => ({ ...current, [key]: value }));

  return (
    <Card
      title="Stratégie de crawl (planning)"
      actions={
        <>
          <Button
            variant="ghost"
            size="sm"
            busy={remove.pending}
            onClick={() => void remove.run()}
          >
            Revenir au défaut
          </Button>
          <Button size="sm" busy={save.pending} onClick={() => void save.run()}>
            Enregistrer
          </Button>
        </>
      }
    >
      <div className="form-grid">
        <SelectField
          label="Priorité"
          value={form.crawl_priority}
          onChange={(event) => set("crawl_priority", event.target.value)}
        >
          <option value="">Par défaut</option>
          <option value="high">Haute</option>
          <option value="medium">Moyenne</option>
          <option value="low">Basse</option>
        </SelectField>
        <TextField
          label="Type de page cible"
          value={form.target_page_type}
          onChange={(event) => set("target_page_type", event.target.value)}
          hint="Ex. : listing, detail, search"
        />
        <TextField
          label="Stratégie de parsing"
          value={form.parser_strategy}
          onChange={(event) => set("parser_strategy", event.target.value)}
        />
        <TextField
          label="Pagination attendue"
          value={form.pagination_expectation}
          onChange={(event) => set("pagination_expectation", event.target.value)}
          hint="Ex. : ?page=N, scroll infini…"
        />
        <TextAreaField
          label="Notes (une par ligne)"
          rows={3}
          value={form.notes}
          onChange={(event) => set("notes", event.target.value)}
        />
        <TextAreaField
          label="À faire (une par ligne)"
          rows={3}
          value={form.todos}
          onChange={(event) => set("todos", event.target.value)}
        />
      </div>
      {(save.error || remove.error) && (
        <p className="small text-danger" style={{ marginTop: 12 }}>
          {(save.error ?? remove.error)?.message}
        </p>
      )}
    </Card>
  );
}
