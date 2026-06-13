import { useMemo, useState } from "react";
import { companiesApi } from "../../api/endpoints/companies";
import { Button } from "../../components/ui/Button";
import { CheckboxField, TextAreaField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useAction } from "../../hooks/useAction";
import { asRecord } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface CompanyImportModalProps {
  onClose: () => void;
  onImported: () => void;
}

/** Parse pasted CSV/TSV text into row objects using the first line as header. */
function parseCsv(text: string): Record<string, string>[] {
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length < 2) {
    return [];
  }
  const delimiter = lines[0].includes("\t")
    ? "\t"
    : lines[0].includes(";")
      ? ";"
      : ",";
  const headers = lines[0].split(delimiter).map((header) => header.trim());
  return lines.slice(1).map((line) => {
    const cells = line.split(delimiter);
    const row: Record<string, string> = {};
    headers.forEach((header, index) => {
      row[header] = (cells[index] ?? "").trim();
    });
    return row;
  });
}

/** Bulk company import from pasted CSV, with column mapping. */
export function CompanyImportModal({ onClose, onImported }: CompanyImportModalProps) {
  const { notify } = useToast();
  const [csvText, setCsvText] = useState("");
  const [nameCol, setNameCol] = useState("Entreprise");
  const [defaultCity, setDefaultCity] = useState("Toulouse");
  const [defaultType, setDefaultType] = useState("ESN");
  const [registerSources, setRegisterSources] = useState(true);

  const rows = useMemo(() => parseCsv(csvText), [csvText]);
  const headers = rows.length > 0 ? Object.keys(rows[0]) : [];

  const importAction = useAction(
    () =>
      companiesApi.importCompanies({
        rows,
        name_col: nameCol,
        default_city: defaultCity,
        default_type: defaultType,
        register_sources: registerSources,
      }),
    {
      onSuccess: (result) => {
        const record = asRecord(asRecord(result).data ?? result);
        notify(
          `Import terminé : ${String(record.imported ?? record.created ?? rows.length)} entreprise(s).`,
          "success",
        );
        onImported();
      },
    },
  );

  return (
    <Modal
      title="Importer une liste d'entreprises"
      onClose={onClose}
      wide
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            Annuler
          </Button>
          <Button
            busy={importAction.pending}
            disabled={rows.length === 0 || !headers.includes(nameCol)}
            onClick={() => void importAction.run()}
          >
            Importer {rows.length > 0 ? `${rows.length} ligne(s)` : ""}
          </Button>
        </>
      }
    >
      <div className="stack">
        <TextAreaField
          label="Collez votre CSV (1re ligne = en-têtes)"
          rows={8}
          placeholder={"Entreprise;Commune (à préciser);Type;Lien candidature / carrière\nAcme;Toulouse;ESN;https://acme.fr/jobs"}
          value={csvText}
          onChange={(event) => setCsvText(event.target.value)}
        />
        {headers.length > 0 && (
          <p className="small muted">
            Colonnes détectées : {headers.join(" · ")}
          </p>
        )}
        <div className="form-grid">
          <TextField
            label="Colonne contenant le nom"
            value={nameCol}
            onChange={(event) => setNameCol(event.target.value)}
          />
          <TextField
            label="Ville par défaut"
            value={defaultCity}
            onChange={(event) => setDefaultCity(event.target.value)}
          />
          <TextField
            label="Type par défaut"
            value={defaultType}
            onChange={(event) => setDefaultType(event.target.value)}
          />
        </div>
        <CheckboxField
          label="Créer aussi les sources « page carrières » quand une URL est fournie"
          checked={registerSources}
          onChange={setRegisterSources}
        />
        {importAction.error && (
          <p className="small text-danger" role="alert">
            {importAction.error.message}
          </p>
        )}
      </div>
    </Modal>
  );
}
