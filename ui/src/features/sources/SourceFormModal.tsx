import { useState } from "react";
import { sourcesApi } from "../../api/endpoints/sources";
import { Button } from "../../components/ui/Button";
import { SelectField, TextAreaField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useAction } from "../../hooks/useAction";
import { asNumber, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

const SOURCE_TYPES = [
  "job_board",
  "company_careers",
  "aggregator",
  "ats",
  "community",
  "other",
];

interface SourceFormModalProps {
  /** When provided the modal edits this source instead of creating one. */
  source?: Record<string, unknown>;
  onClose: () => void;
  onSaved: () => void;
}

/** Create / edit a crawl source. */
export function SourceFormModal({ source, onClose, onSaved }: SourceFormModalProps) {
  const { notify } = useToast();
  const isEdit = source !== undefined;
  const [form, setForm] = useState({
    source_name: asString(source?.source_name, ""),
    source_type: asString(source?.source_type, "job_board"),
    root_url: asString(source?.root_url, ""),
    access_mode: asString(source?.access_mode, "http"),
    parser_name: asString(source?.parser_name, ""),
    status: asString(source?.status, "pending"),
    notes: asString(source?.notes, ""),
  });

  const save = useAction(
    () => {
      const payload = {
        source_name: form.source_name,
        source_type: form.source_type,
        root_url: form.root_url || null,
        access_mode: form.access_mode || null,
        parser_name: form.parser_name || null,
        status: form.status,
        notes: form.notes || null,
      };
      return isEdit
        ? sourcesApi.update(asNumber(source!.id)!, payload)
        : sourcesApi.create(payload);
    },
    {
      onSuccess: () => {
        notify(isEdit ? "Source mise à jour ✓" : "Source créée ✓", "success");
        onSaved();
      },
    },
  );

  const set = (key: keyof typeof form, value: string) =>
    setForm((current) => ({ ...current, [key]: value }));

  return (
    <Modal
      title={isEdit ? "Modifier la source" : "Ajouter une source"}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            Annuler
          </Button>
          <Button
            busy={save.pending}
            disabled={!form.source_name.trim()}
            onClick={() => void save.run()}
          >
            {isEdit ? "Enregistrer" : "Créer la source"}
          </Button>
        </>
      }
    >
      <div className="stack">
        <div className="form-grid">
          <TextField
            label="Nom"
            value={form.source_name}
            onChange={(event) => set("source_name", event.target.value)}
          />
          <SelectField
            label="Type"
            value={form.source_type}
            onChange={(event) => set("source_type", event.target.value)}
          >
            {SOURCE_TYPES.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </SelectField>
          <TextField
            label="URL racine"
            type="url"
            value={form.root_url}
            onChange={(event) => set("root_url", event.target.value)}
          />
          <SelectField
            label="Mode d'accès"
            value={form.access_mode}
            onChange={(event) => set("access_mode", event.target.value)}
          >
            <option value="http">HTTP simple</option>
            <option value="browser">Navigateur (rendu JS)</option>
            <option value="api">API</option>
            <option value="rss">RSS</option>
          </SelectField>
          <TextField
            label="Parser"
            value={form.parser_name}
            onChange={(event) => set("parser_name", event.target.value)}
            hint="Laisser vide pour le parser générique."
          />
          <SelectField
            label="Statut"
            value={form.status}
            onChange={(event) => set("status", event.target.value)}
          >
            <option value="pending">En attente</option>
            <option value="active">Active</option>
            <option value="disabled">Désactivée</option>
          </SelectField>
          <TextAreaField
            full
            label="Notes"
            rows={2}
            value={form.notes}
            onChange={(event) => set("notes", event.target.value)}
          />
        </div>
        {save.error && (
          <p className="small text-danger" role="alert">
            {save.error.message}
          </p>
        )}
      </div>
    </Modal>
  );
}
