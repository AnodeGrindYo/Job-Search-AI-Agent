import { useEffect, useRef, useState, type DragEvent } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { ApiError } from "../../api/http";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { useViewMode } from "../../state/ViewModeContext";

type Phase = "source" | "processing" | "done";

const ACCEPTED = ".pdf,.docx,.doc,.odt,.txt,.md,.rtf";

const FR_BY_CODE: Record<string, string> = {
  CV_FILE_CONVERSION_EMPTY:
    "Je n'ai pas reussi a extraire de texte de ce fichier. Essayez un autre fichier PDF texte ou DOCX.",
  CV_FILE_IS_IMAGE:
    "Ce fichier est une image : FastJob ne peut pas en lire le texte. Essayez un PDF texte ou un DOCX.",
  CV_FILE_NO_TEXT_LAYER:
    "Ce PDF ne contient pas de texte selectionnable. Essayez le fichier CV original, un PDF texte ou un DOCX.",
  CV_FILE_DEPENDENCY_MISSING:
    "Un composant necessaire pour lire ce type de fichier n'est pas disponible cote serveur.",
  CV_FILE_CONVERSION_FAILED:
    "Je n'ai pas reussi a lire ce fichier. Essayez un autre fichier ou collez le texte du CV.",
  LOCAL_MODEL_UNAVAILABLE: "Le moteur IA FastJob n'est pas disponible pour le moment.",
  LOCAL_MODEL_OFFLINE: "Le service IA FastJob ne repond pas pour le moment.",
  LOCAL_MODEL_TIMEOUT: "Le moteur IA FastJob a mis trop de temps a repondre.",
  LOCAL_MODEL_ERROR: "Le service IA FastJob a renvoye une erreur.",
  CV_EXTRACTION_FAILED: "FastJob n'a pas reussi a analyser ce CV automatiquement.",
};

function errorCode(error: ApiError | null): string | null {
  if (!error) return null;
  const code = asRecord(error.body).code;
  return typeof code === "string" ? code : null;
}

function frenchError(error: ApiError | null): string {
  const code = errorCode(error);
  if (code && FR_BY_CODE[code]) return FR_BY_CODE[code];
  return error?.message ?? "Une erreur est survenue.";
}

function uploadDiagnostics(error: ApiError | null): string | null {
  const code = errorCode(error);
  if (!code || !code.startsWith("CV_FILE_")) {
    return null;
  }
  const body = asRecord(error?.body);
  const filename = asString(body.filename, "");
  const contentType = asString(body.content_type, "");
  const bytes = asNumber(body.bytes_received);
  const parts = [
    filename ? `fichier: ${filename}` : "",
    contentType ? `type: ${contentType}` : "",
    bytes !== null ? `taille recue: ${bytes} octets` : "",
  ].filter(Boolean);
  return parts.length > 0 ? parts.join(" - ") : null;
}

interface CvImportPanelProps {
  onImported?: () => void;
  onImportStateChange?: (active: boolean) => void;
}

function previewRecord(recap: Record<string, unknown> | null): Record<string, unknown> {
  return asRecord(asRecord(recap).preview);
}

function previewList(preview: Record<string, unknown>, key: string): string[] {
  return asArray(preview[key]).map(String).filter(Boolean);
}

function resultSummary(recap: Record<string, unknown> | null) {
  const preview = previewRecord(recap);
  const identity = asRecord(preview.identity);
  const name = [asString(identity.first_name, ""), asString(identity.last_name, "")]
    .filter(Boolean)
    .join(" ");
  const email = asString(identity.email, "");
  const phone = asString(identity.phone, "");
  const headline = asString(preview.headline, "");
  const summary = asString(preview.summary, "");
  const targetRoles = previewList(preview, "target_roles");
  const skills = previewList(preview, "skills");
  const workHistory = asArray<Record<string, unknown>>(preview.work_history);
  return { name, email, phone, headline, summary, targetRoles, skills, workHistory };
}

function ExtractedProfileSummary({ recap }: { recap: Record<string, unknown> | null }) {
  const extracted = resultSummary(recap);
  const hasIdentity = Boolean(extracted.name || extracted.email || extracted.phone);

  return (
    <div className="stack">
      {hasIdentity && (
        <div>
          <strong className="small">Identite</strong>
          <div className="stack-sm" style={{ marginTop: 6 }}>
            {extracted.name && <div>{extracted.name}</div>}
            {extracted.email && <div className="small muted">{extracted.email}</div>}
            {extracted.phone && <div className="small muted">{extracted.phone}</div>}
          </div>
        </div>
      )}

      {(extracted.headline || extracted.summary) && (
        <div>
          <strong className="small">Profil compris par FastJob</strong>
          <p className="small muted" style={{ marginTop: 6 }}>
            {extracted.headline || extracted.summary}
          </p>
        </div>
      )}

      {extracted.targetRoles.length > 0 && (
        <div>
          <strong className="small">Postes cibles reperes</strong>
          <div className="tags" style={{ marginTop: 6 }}>
            {extracted.targetRoles.slice(0, 8).map((role) => (
              <span key={role} className="tag">
                {role}
              </span>
            ))}
          </div>
        </div>
      )}

      {extracted.skills.length > 0 && (
        <div>
          <strong className="small">Competences extraites</strong>
          <div className="tags" style={{ marginTop: 6 }}>
            {extracted.skills.slice(0, 18).map((skill) => (
              <span key={skill} className="tag">
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {extracted.workHistory.length > 0 && (
        <div>
          <strong className="small">Experiences reperees</strong>
          <div className="stack-sm" style={{ marginTop: 6 }}>
            {extracted.workHistory.slice(0, 4).map((item, index) => {
              const title =
                asString(item.title, "") ||
                asString(item.job_title, "") ||
                asString(item.raw_text, "");
              const company = asString(item.company, "");
              const dates = asString(item.dates, "");
              return (
                <div key={`${title}-${index}`} className="small muted">
                  {[title, company, dates].filter(Boolean).join(" - ")}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

/** Direct CV import: file upload immediately creates a usable profile. */
export function CvImportPanel({ onImported, onImportStateChange }: CvImportPanelProps) {
  const { notify } = useToast();
  const { advanced } = useViewMode();
  const [phase, setPhase] = useState<Phase>("source");
  const [pasted, setPasted] = useState("");
  const [overwrite, setOverwrite] = useState(false);
  const [recap, setRecap] = useState<Record<string, unknown> | null>(null);
  const [dragging, setDragging] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  const finishImport = (result: unknown, successMessage: string) => {
    setRecap(asRecord(result));
    setPhase("done");
    invalidateQueryCache("profile.");
    invalidateQueryCache("assistant.");
    invalidateQueryCache("openings.");
    invalidateQueryCache("cv.");
    notify(successMessage, "success");
    onImported?.();
  };

  const importFile = useAction(
    (f: File) => profileApi.importCvFile(f, { overwrite, skipLlm: false, confirm: true }),
    {
      onSuccess: (result) => {
        const degraded = asRecord(result).degraded === true;
        finishImport(
          result,
          degraded
            ? "CV importe. FastJob a cree un profil exploitable sans attendre l'IA."
            : "CV importe et profil enrichi.",
        );
      },
      onError: () => setPhase("source"),
    },
  );

  const importText = useAction(
    () =>
      profileApi.importCvText({
        cv_text: pasted,
        overwrite,
        skip_llm: false,
        confirm: true,
      }),
    {
      onSuccess: (result) => finishImport(result, "CV importe et profil enrichi."),
    },
  );

  useEffect(() => {
    onImportStateChange?.(phase !== "source" || importFile.pending || importText.pending);
  }, [importFile.pending, importText.pending, onImportStateChange, phase]);

  const handleFiles = (files: FileList | null) => {
    const picked = files?.[0];
    if (!picked) return;
    setFileName(picked.name);
    setPhase("processing");
    void importFile.run(picked);
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    handleFiles(event.dataTransfer.files);
  };

  const reset = () => {
    setPhase("source");
    setPasted("");
    setRecap(null);
    setFileName(null);
    importFile.reset();
    importText.reset();
    onImportStateChange?.(false);
  };

  if (phase === "processing" || importFile.pending || importText.pending) {
    return (
      <Card title="Analyse du CV en cours">
        <div className="stack">
          <p className="small muted">
            FastJob lit {fileName ? `le fichier ${fileName}` : "le CV"}, extrait le profil,
            les experiences, les competences et les postes cibles, puis met a jour votre
            base de candidature.
          </p>
          <div className="grid-cards">
            <Badge tone="brand">Lecture du document</Badge>
            <Badge tone="brand">Extraction du profil</Badge>
            <Badge tone="brand">Mise a jour du CV</Badge>
          </div>
        </div>
      </Card>
    );
  }

  if (phase === "done") {
    const recapRecord = asRecord(recap);
    const fieldsUpdated = asArray<string>(recapRecord.fields_updated);
    const skillsFound = asNumber(recapRecord.skills_found) ?? 0;
    const warnings = asArray<string>(recapRecord.warnings);
    const wasDegraded = recapRecord.degraded === true;

    return (
      <Card
        title="CV importe"
        actions={
          <Button variant="outline" size="sm" onClick={reset}>
            Importer un autre CV
          </Button>
        }
      >
        <div className="stack">
          {wasDegraded && (
            <RiskBanner kinds={[]} tone="warn">
              FastJob a extrait un profil exploitable sans attendre le moteur IA.
              Vous pouvez corriger ou completer ensuite.
            </RiskBanner>
          )}
          <div className="row-wrap">
            <Badge tone="ok">{fieldsUpdated.length} champ(s) mis a jour</Badge>
            <Badge tone="brand">{skillsFound} competence(s) trouvee(s)</Badge>
            {warnings.length > 0 && (
              <Badge tone="warn">{warnings.length} point(s) a verifier</Badge>
            )}
          </div>
          <ExtractedProfileSummary recap={recap} />
          {warnings.length > 0 && (
            <div>
              <strong className="small">A verifier</strong>
              <ul className="small muted" style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                {warnings.slice(0, 4).map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            </div>
          )}
          <p className="small muted">
            FastJob peut maintenant utiliser ces informations pour trier les offres et
            preparer les candidatures.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <div className="stack">
      <Card title="Importer mon CV">
        <div className="stack">
          <div
            className={dragging ? "dropzone is-dragging" : "dropzone"}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => fileInput.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                fileInput.current?.click();
              }
            }}
          >
            <input
              ref={fileInput}
              type="file"
              accept={ACCEPTED}
              hidden
              onChange={(event) => handleFiles(event.target.files)}
            />
            <p className="dropzone__title">Deposez votre CV ici</p>
            <p className="dropzone__hint">
              PDF, DOCX, ODT ou TXT. FastJob lit le document, extrait votre profil et
              enrichit directement votre base de candidature.
            </p>
          </div>

          <CheckboxField
            label="Remplacer les informations existantes du profil"
            checked={overwrite}
            onChange={setOverwrite}
          />

          {importFile.error && (
            <RiskBanner kinds={[]} tone="warn">
              <div className="stack-sm">
                <strong>{frenchError(importFile.error)}</strong>
                <span className="small muted">
                  Reessayez avec le fichier CV original, un PDF texte ou un DOCX.
                </span>
                {uploadDiagnostics(importFile.error) && (
                  <span className="small muted">
                    Diagnostic: {uploadDiagnostics(importFile.error)}
                  </span>
                )}
              </div>
            </RiskBanner>
          )}
        </div>
      </Card>

      {advanced && (
        <details className="disclosure">
          <summary>Coller le texte du CV</summary>
          <div className="stack" style={{ marginTop: 12 }}>
            <TextAreaField
              label="Texte du CV"
              rows={10}
              placeholder="Collez ici le contenu complet de votre CV..."
              value={pasted}
              onChange={(event) => setPasted(event.target.value)}
            />
            {importText.error && (
              <p className="small text-danger">{frenchError(importText.error)}</p>
            )}
            <div>
              <Button
                busy={importText.pending}
                disabled={!pasted.trim()}
                onClick={() => void importText.run()}
              >
                Importer ce texte
              </Button>
            </div>
          </div>
        </details>
      )}
    </div>
  );
}
