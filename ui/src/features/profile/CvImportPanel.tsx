import { useState } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

/**
 * CV import: paste text or upload a file. Without consent the server only
 * previews the converted text; with consent the local LLM enriches the profile.
 */
export function CvImportPanel() {
  const { notify } = useToast();
  const [cvText, setCvText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [useLlm, setUseLlm] = useState(false);
  const [overwrite, setOverwrite] = useState(false);
  const [preview, setPreview] = useState<Record<string, unknown> | null>(null);

  const importText = useAction(
    () =>
      profileApi.importCvText({
        cv_text: cvText,
        overwrite,
        skip_llm: !useLlm,
        confirm: useLlm,
      }),
    {
      onSuccess: (result) => {
        setPreview(result);
        notify(
          useLlm ? "CV importé et profil enrichi ✓" : "Aperçu généré (aucune modification)",
          "success",
        );
      },
    },
  );

  const importFile = useAction(
    () =>
      profileApi.importCvFile(file!, {
        overwrite,
        skipLlm: !useLlm,
        confirm: useLlm,
      }),
    {
      onSuccess: (result) => {
        setPreview(result);
        notify(
          useLlm ? "Fichier importé et profil enrichi ✓" : "Texte converti (aucune modification)",
          "success",
        );
      },
    },
  );

  return (
    <div className="grid-2">
      <Card title="Coller le texte de votre CV">
        <div className="stack">
          <TextAreaField
            label="Texte du CV"
            rows={10}
            placeholder="Collez ici le contenu complet de votre CV…"
            value={cvText}
            onChange={(event) => setCvText(event.target.value)}
          />
          <ImportOptions
            useLlm={useLlm}
            overwrite={overwrite}
            onUseLlm={setUseLlm}
            onOverwrite={setOverwrite}
          />
          {importText.error && (
            <p className="small text-danger" role="alert">
              {importText.error.message}
            </p>
          )}
          <Button
            busy={importText.pending}
            disabled={!cvText.trim()}
            onClick={() => void importText.run()}
          >
            {useLlm ? "Importer et enrichir mon profil" : "Prévisualiser sans modifier"}
          </Button>
        </div>
      </Card>

      <Card title="Importer un fichier (PDF, DOCX…)">
        <div className="stack">
          <label className="field">
            <span className="field__label">Fichier CV</span>
            <input
              className="input"
              type="file"
              accept=".pdf,.docx,.doc,.odt,.txt,.md"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
            <span className="field__hint">
              Le fichier est converti localement puis supprimé.
            </span>
          </label>
          <ImportOptions
            useLlm={useLlm}
            overwrite={overwrite}
            onUseLlm={setUseLlm}
            onOverwrite={setOverwrite}
          />
          {importFile.error && (
            <p className="small text-danger" role="alert">
              {importFile.error.message}
            </p>
          )}
          <Button
            busy={importFile.pending}
            disabled={!file}
            onClick={() => void importFile.run()}
          >
            {useLlm ? "Importer et enrichir mon profil" : "Convertir sans modifier"}
          </Button>
          {preview && (
            <details>
              <summary className="small">Voir le résultat brut</summary>
              <pre className="mono prewrap small" style={{ maxHeight: 280, overflow: "auto" }}>
                {JSON.stringify(preview, null, 2)}
              </pre>
            </details>
          )}
        </div>
      </Card>
    </div>
  );
}

function ImportOptions({
  useLlm,
  overwrite,
  onUseLlm,
  onOverwrite,
}: {
  useLlm: boolean;
  overwrite: boolean;
  onUseLlm: (value: boolean) => void;
  onOverwrite: (value: boolean) => void;
}) {
  return (
    <div className="stack-sm">
      <CheckboxField
        label="Extraire automatiquement avec l'IA locale (et enrichir mon profil)"
        checked={useLlm}
        onChange={onUseLlm}
      />
      <CheckboxField
        label="Remplacer les informations existantes du profil"
        checked={overwrite}
        onChange={onOverwrite}
      />
      {useLlm && (
        <RiskBanner kinds={["llm"]} tone="info">
          L'extraction utilise le modèle local. Vérifiez ensuite le résultat dans
          vos préférences et votre CV.
        </RiskBanner>
      )}
    </div>
  );
}
