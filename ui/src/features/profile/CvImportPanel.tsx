import { useState } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

type Phase = "source" | "review" | "done";

interface CvImportPanelProps {
  /** Refresh the profile/CV tabs once extraction has enriched the profile. */
  onImported?: () => void;
}

/**
 * Two-step CV import that mirrors the backend flow:
 *   1. Convert a file (skip_llm) or paste text  → editable preview text.
 *   2. Confirm extraction (skip_llm=false, confirm=true) → LLM enriches the
 *      profile and returns fields_updated / skills_found / warnings.
 */
export function CvImportPanel({ onImported }: CvImportPanelProps) {
  const { notify } = useToast();
  const [phase, setPhase] = useState<Phase>("source");
  const [pasted, setPasted] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [reviewText, setReviewText] = useState("");
  const [overwrite, setOverwrite] = useState(false);
  const [recap, setRecap] = useState<Record<string, unknown> | null>(null);

  const convertFile = useAction(
    () => profileApi.importCvFile(file!, { overwrite, skipLlm: true, confirm: false }),
    {
      onSuccess: (result) => {
        const text = asString(asRecord(result).cv_text, "");
        setReviewText(text);
        setPhase("review");
        notify("Fichier converti — relisez le texte avant l'extraction.", "success");
      },
    },
  );

  const extract = useAction(
    () =>
      profileApi.importCvText({
        cv_text: reviewText,
        overwrite,
        skip_llm: false,
        confirm: true,
      }),
    {
      onSuccess: (result) => {
        setRecap(asRecord(result));
        setPhase("done");
        notify("Profil enrichi depuis le CV ✓", "success");
        onImported?.();
      },
    },
  );

  const reset = () => {
    setPhase("source");
    setPasted("");
    setFile(null);
    setReviewText("");
    setRecap(null);
    convertFile.reset();
    extract.reset();
  };

  // ---- Phase 1: choose a source -------------------------------------------
  if (phase === "source") {
    return (
      <div className="grid-2">
        <Card title="Coller le texte de mon CV">
          <div className="stack">
            <TextAreaField
              label="Texte du CV"
              rows={10}
              placeholder="Collez ici le contenu complet de votre CV…"
              value={pasted}
              onChange={(event) => setPasted(event.target.value)}
            />
            <Button
              disabled={!pasted.trim()}
              onClick={() => {
                setReviewText(pasted);
                setPhase("review");
              }}
            >
              Continuer →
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
                Converti localement (MarkItDown) puis supprimé. Aucune
                modification du profil à cette étape.
              </span>
            </label>
            {convertFile.error && (
              <p className="small text-danger">{convertFile.error.message}</p>
            )}
            <Button
              busy={convertFile.pending}
              disabled={!file}
              onClick={() => void convertFile.run()}
            >
              Convertir le fichier →
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  // ---- Phase 2: review the converted text ---------------------------------
  if (phase === "review") {
    return (
      <Card
        title="Relisez le texte avant l'extraction"
        actions={
          <Button variant="ghost" size="sm" onClick={reset}>
            ← Changer de source
          </Button>
        }
      >
        <div className="stack">
          <p className="small muted">
            Corrigez le texte si la conversion a introduit des erreurs. À
            l'étape suivante, le modèle local en extraira votre profil.
          </p>
          <TextAreaField
            label="Texte du CV"
            rows={14}
            value={reviewText}
            onChange={(event) => setReviewText(event.target.value)}
          />
          <CheckboxField
            label="Remplacer les informations existantes du profil"
            checked={overwrite}
            onChange={setOverwrite}
          />
          <RiskBanner kinds={["llm"]} tone="info">
            L'extraction utilise le modèle local (Ollama). Vérifiez ensuite le
            résultat dans vos préférences et votre CV.
          </RiskBanner>
          {extract.error && (
            <p className="small text-danger">{extract.error.message}</p>
          )}
          <div>
            <Button
              busy={extract.pending}
              disabled={!reviewText.trim()}
              onClick={() => void extract.run()}
            >
              ✨ Extraire et enrichir mon profil
            </Button>
          </div>
        </div>
      </Card>
    );
  }

  // ---- Phase 3: recap ------------------------------------------------------
  const fieldsUpdated = asArray<string>(asRecord(recap).fields_updated);
  const skillsFound = asNumber(asRecord(recap).skills_found) ?? 0;
  const warnings = asArray<string>(asRecord(recap).warnings);

  return (
    <Card
      title="Import terminé"
      actions={
        <Button variant="outline" size="sm" onClick={reset}>
          Importer un autre CV
        </Button>
      }
    >
      <div className="stack">
        <div className="row-wrap">
          <Badge tone="ok">{fieldsUpdated.length} champ(s) mis à jour</Badge>
          <Badge tone="brand">{skillsFound} compétence(s) trouvée(s)</Badge>
          {warnings.length > 0 && (
            <Badge tone="warn">{warnings.length} avertissement(s)</Badge>
          )}
        </div>
        {fieldsUpdated.length > 0 && (
          <div>
            <strong className="small">Champs enrichis</strong>
            <div className="tags" style={{ marginTop: 6 }}>
              {fieldsUpdated.map((field) => (
                <span key={field} className="tag" style={{ paddingRight: 10 }}>
                  {field.split("_").join(" ")}
                </span>
              ))}
            </div>
          </div>
        )}
        {warnings.length > 0 && (
          <div>
            <strong className="small text-danger">Avertissements</strong>
            <ul className="small muted" style={{ margin: "6px 0 0", paddingLeft: 18 }}>
              {warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        )}
        <p className="small muted">
          Vérifiez le résultat dans l'onglet « Mon CV de référence ».
        </p>
      </div>
    </Card>
  );
}
