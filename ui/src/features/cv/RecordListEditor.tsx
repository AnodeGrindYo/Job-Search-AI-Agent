import { Button } from "../../components/ui/Button";

export interface RecordField {
  id: string;
  label: string;
  multiline?: boolean;
}

interface RecordListEditorProps {
  title: string;
  fields: RecordField[];
  records: Record<string, unknown>[];
  onChange: (records: Record<string, unknown>[]) => void;
  addLabel?: string;
}

/** Generic editor for list-of-objects CV sections (expériences, formations…). */
export function RecordListEditor({
  title,
  fields,
  records,
  onChange,
  addLabel = "Ajouter",
}: RecordListEditorProps) {
  const updateRecord = (index: number, key: string, value: string) => {
    const next = records.map((record, i) =>
      i === index ? { ...record, [key]: value } : record,
    );
    onChange(next);
  };

  return (
    <div className="stack-sm field--full">
      <div className="row">
        <span className="field__label">{title}</span>
        <span className="spacer" />
        <Button
          variant="outline"
          size="sm"
          onClick={() => onChange([...records, {}])}
        >
          + {addLabel}
        </Button>
      </div>
      {records.length === 0 && (
        <p className="small muted">Aucun élément pour l'instant.</p>
      )}
      {records.map((record, index) => (
        <div
          key={index}
          className="card"
          style={{ padding: 12, display: "grid", gap: 8 }}
        >
          {fields.map((field) =>
            field.multiline ? (
              <label key={field.id} className="field">
                <span className="field__hint">{field.label}</span>
                <textarea
                  className="textarea"
                  rows={2}
                  value={String(record[field.id] ?? "")}
                  onChange={(event) => updateRecord(index, field.id, event.target.value)}
                />
              </label>
            ) : (
              <label key={field.id} className="field">
                <span className="field__hint">{field.label}</span>
                <input
                  className="input"
                  value={String(record[field.id] ?? "")}
                  onChange={(event) => updateRecord(index, field.id, event.target.value)}
                />
              </label>
            ),
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onChange(records.filter((_, i) => i !== index))}
          >
            Supprimer cet élément
          </Button>
        </div>
      ))}
    </div>
  );
}
