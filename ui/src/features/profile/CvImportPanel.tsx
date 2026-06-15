import { useEffect, useRef, useState, type DragEvent } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { systemApi } from "../../api/endpoints/system";
import { ApiError } from "../../api/http";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

type Phase = "source" | "review" | "done";

const ACCEPTED = ".pdf,.docx,.doc,.odt,.txt,.md,.rtf";
export const DRAFT_KEY = "fastjob.cv_import.draft.v1";

interface CvImportDraft {
  phase?: Phase;
  pasted?: string;
  reviewText?: string;
  overwrite?: boolean;
  fileName?: string | null;
}

function readDraft(): CvImportDraft | null {
  try {
    const raw = window.localStorage.getItem(DRAFT_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

function writeDraft(draft: CvImportDraft): void {
  const hasText = Boolean(draft.pasted?.trim() || draft.reviewText?.trim());
  if (!hasText) {
    window.localStorage.removeItem(DRAFT_KEY);
    return;
  }
  window.localStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
}

function clearDraft(): void {
  window.localStorage.removeItem(DRAFT_KEY);
}

/** Plain-French explanations keyed by the backend's typed error codes, so the
 *  user never sees a raw "Erreur HTTP 500" or an English technical string. */
const FR_BY_CODE: Record<string, string> = {
  CV_FILE_CONVERSION_EMPTY:
    "Je n'ai pas réussi à extraire de texte de ce fichier. Essayez un autre fichier (PDF texte ou DOCX) ou collez le texte de votre CV.",
  CV_FILE_IS_IMAGE:
    "Ce fichier est une image : je ne peux pas en lire le texte. Essayez un PDF texte, un DOCX, ou collez le texte de votre CV.",
  CV_FILE_NO_TEXT_LAYER:
    "Ce PDF ne contient pas de texte sélectionnable (souvent un scan). Essayez un PDF texte, un DOCX, ou collez le texte de votre CV.",
  CV_FILE_DEPENDENCY_MISSING:
    "Un composant nécessaire pour lire ce type de fichier n'est pas disponible. Essayez un PDF texte, un DOCX, ou collez le texte de votre CV.",
  CV_FILE_CONVERSION_FAILED:
    "Je n'ai pas réussi à lire ce fichier (format non pris en charge ou fichier abîmé). Essayez un autre fichier ou collez le texte.",
  LOCAL_MODEL_UNAVAILABLE:
    "Le modèle d'IA local n'est pas disponible sur cette machine.",
  LOCAL_MODEL_OFFLINE:
    "Le service d'IA local ne répond pas. Il n'est probablement pas démarré.",
  LOCAL_MODEL_TIMEOUT:
    "Le modèle d'IA local a mis trop de temps à répondre.",
  LOCAL_MODEL_ERROR: "Le service d'IA local a renvoyé une erreur.",
  CV_EXTRACTION_FAILED: "FastJob n'a pas réussi à analyser ce CV automatiquement.",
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

/** True when the failure is a local-model issue the user can step past without AI. */
function isModelIssue(error: ApiError | null): boolean {
  const code = errorCode(error);
  return Boolean(code && code.startsWith("LOCAL_MODEL"));
}

function hasDegradedFallback(error: ApiError | null): boolean {
  return asRecord(error?.body).degraded_available === true;
}

/**
 * Tolerant Ollama model-name match. Ollama tags pulled models as `name:latest`,
 * so a config value of `qwen3.5` must still match an installed `qwen3.5:latest`.
 * A tag-less configured name matches any tag of the same base, and vice versa.
 */
function modelNameMatches(configured: string, available: string): boolean {
  const strip = (s: string) => {
    const t = s.trim();
    return t.endsWith(":latest") ? t.slice(0, -7) : t;
  };
  const c = strip(configured);
  const a = strip(available);
  if (!c || !a) return false;
  if (c === a) return true;
  if (!configured.includes(":") && a.split(":")[0] === c) return true;
  if (!available.includes(":") && c.split(":")[0] === a) return true;
  return false;
}

function modelPreflight(settings: unknown) {
  const data = asRecord(asRecord(settings).data);
  const ollama = asRecord(data.ollama);
  const configured = asRecord(ollama.configured_models);
  const primaryModel = asString(configured.primary_model, "");
  const availableModels = asArray<Record<string, unknown>>(ollama.available_models);
  const availableNames = availableModels
    .flatMap((model) => [asString(model.name, ""), asString(model.model, "")])
    .filter(Boolean);
  const reachable = ollama.reachable === true;
  const modelDetected =
    primaryModel.length > 0 &&
    availableNames.some((name) => modelNameMatches(primaryModel, name));
  return { reachable, primaryModel, modelDetected };
}

interface CvImportPanelProps {
  /** Refresh the profile/CV tabs once extraction has enriched the profile. */
  onImported?: () => void;
}

/**
 * CV import that keeps the user moving:
 *   1. Drop a file (primary) or paste text (secondary) → editable preview.
 *   2. Extract with the local model → enriched profile.
 * If the local model is down or missing, the user is never blocked: the CV
 * text is preserved and a degraded, model-free extraction is offered.
 */
export function CvImportPanel({ onImported }: CvImportPanelProps) {
  const { notify } = useToast();
  const modelStatus = useQuery(() => systemApi.settings(), []);
  const [initialDraft] = useState(readDraft);
  const initialPhase =
    initialDraft?.phase === "review" && initialDraft.reviewText ? "review" : "source";
  const [phase, setPhase] = useState<Phase>(initialPhase);
  const [pasted, setPasted] = useState(initialDraft?.pasted ?? "");
  const [reviewText, setReviewText] = useState(initialDraft?.reviewText ?? "");
  const [overwrite, setOverwrite] = useState(initialDraft?.overwrite ?? false);
  const [recap, setRecap] = useState<Record<string, unknown> | null>(null);
  const [dragging, setDragging] = useState(false);
  const [fileName, setFileName] = useState<string | null>(initialDraft?.fileName ?? null);
  const [draftRestored, setDraftRestored] = useState(
    Boolean(initialDraft?.pasted?.trim() || initialDraft?.reviewText?.trim()),
  );
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (phase === "done") return;
    writeDraft({ phase, pasted, reviewText, overwrite, fileName });
  }, [phase, pasted, reviewText, overwrite, fileName]);

  const convertFile = useAction(
    (f: File) =>
      profileApi.importCvFile(f, { overwrite, skipLlm: true, confirm: false }),
    {
      onSuccess: (result) => {
        const text = asString(asRecord(result).cv_text, "");
        setReviewText(text);
        setPhase("review");
        notify("Fichier lu - relisez le texte avant l'analyse.", "success");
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
        clearDraft();
        setDraftRestored(false);
        notify("Profil enrichi depuis le CV.", "success");
        onImported?.();
      },
    },
  );

  const degraded = useAction(
    () =>
      profileApi.importCvText({ cv_text: reviewText, overwrite, degraded: true }),
    {
      onSuccess: (result) => {
        setRecap(asRecord(result));
        setPhase("done");
        clearDraft();
        setDraftRestored(false);
        notify("Profil minimal créé sans IA.", "success");
        onImported?.();
      },
    },
  );

  const handleFiles = (files: FileList | null) => {
    const picked = files?.[0];
    if (!picked) return;
    setFileName(picked.name);
    void convertFile.run(picked);
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    handleFiles(event.dataTransfer.files);
  };

  const reset = () => {
    setPhase("source");
    setPasted("");
    setReviewText("");
    setRecap(null);
    setFileName(null);
    clearDraft();
    setDraftRestored(false);
    convertFile.reset();
    extract.reset();
    degraded.reset();
  };

  // ---- Phase 1: choose a source -------------------------------------------
  if (phase === "source") {
    return (
      <div className="stack">
        {draftRestored && (
          <RiskBanner kinds={[]} tone="info">
            Brouillon restauré : le texte de CV saisi précédemment est conservé
            sur cette machine.
          </RiskBanner>
        )}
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
              {convertFile.pending ? (
                <p className="dropzone__title">Lecture de {fileName}…</p>
              ) : (
                <>
                  <p className="dropzone__title">Déposez votre CV ici</p>
                  <p className="dropzone__hint">
                    ou cliquez pour choisir un fichier - PDF, DOCX, ODT, TXT.
                    Lu localement puis supprimé, sans modifier votre profil.
                  </p>
                </>
              )}
            </div>

            {convertFile.error && (
              <RiskBanner kinds={[]} tone="warn">
                <div className="stack-sm">
                  <strong>{frenchError(convertFile.error)}</strong>
                  <span className="small muted">
                    Essayez un autre fichier, ou collez le texte de votre CV
                    ci-dessous.
                  </span>
                </div>
              </RiskBanner>
            )}
          </div>
        </Card>

        <details className="disclosure">
          <summary>Je n'ai pas de fichier - coller le texte de mon CV</summary>
          <div className="stack" style={{ marginTop: 12 }}>
            <TextAreaField
              label="Texte du CV"
              rows={10}
              placeholder="Collez ici le contenu complet de votre CV…"
              value={pasted}
              onChange={(event) => setPasted(event.target.value)}
            />
            <div>
              <Button
                disabled={!pasted.trim()}
                onClick={() => {
                  setReviewText(pasted);
                  setPhase("review");
                }}
              >
                Continuer
              </Button>
            </div>
          </div>
        </details>
      </div>
    );
  }

  // ---- Phase 2: review the converted text ---------------------------------
  if (phase === "review") {
    const modelDown = isModelIssue(extract.error);
    const preflight = modelPreflight(modelStatus.data);
    const modelCheckPending = modelStatus.loading;
    const checkLoaded = Boolean(modelStatus.data);
    // Hard block only when Ollama itself is unreachable. A "model not detected"
    // result is a fragile heuristic (tags, custom names) and must never block:
    // the real call gives a precise error and the degraded path is the fallback.
    const ollamaDown = checkLoaded && !preflight.reachable;
    const modelMaybeMissing =
      checkLoaded && preflight.reachable && !preflight.modelDetected;
    const canContinueWithoutAi =
      ollamaDown || modelMaybeMissing || hasDegradedFallback(extract.error) || degraded.error;
    return (
      <Card
        title="Relisez le texte avant l'analyse"
        actions={
          <Button variant="ghost" size="sm" onClick={reset}>
            Changer de source
          </Button>
        }
      >
        <div className="stack">
          {draftRestored && (
            <RiskBanner kinds={[]} tone="info">
              Brouillon restauré : vous pouvez reprendre l'import sans recoller
              votre CV.
            </RiskBanner>
          )}
          <p className="small muted">
            Corrigez le texte si besoin. À l'étape suivante, FastJob en extrait
            votre profil.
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
          {modelCheckPending && (
            <RiskBanner kinds={["llm"]} tone="info">
              FastJob vérifie le modèle local avant de proposer l'analyse IA.
            </RiskBanner>
          )}
          {ollamaDown && (
            <RiskBanner kinds={[]} tone="warn">
              <div className="stack-sm">
                <strong>Le service d'IA local ne répond pas.</strong>
                <span className="small muted">
                  Ollama ne semble pas démarré. Vous pouvez créer un profil sans
                  IA et relancer l'analyse plus tard.
                </span>
              </div>
            </RiskBanner>
          )}
          {modelMaybeMissing && (
            <RiskBanner kinds={[]} tone="warn">
              <div className="stack-sm">
                <strong>Modèle d'IA non détecté.</strong>
                <span className="small muted">
                  {`Le modèle ${preflight.primaryModel || "configuré"} ne figure pas dans la liste d'Ollama. `}
                  Vous pouvez quand même lancer l'analyse, ou créer un profil sans
                  IA.
                </span>
              </div>
            </RiskBanner>
          )}
          {!modelCheckPending && !ollamaDown && !modelMaybeMissing && (
          <RiskBanner kinds={["llm"]} tone="info">
            L'analyse utilise le modèle local. Vérifiez ensuite le résultat dans
            vos préférences et votre CV.
          </RiskBanner>
          )}

          {extract.error && (
            <RiskBanner kinds={[]} tone="warn">
              <div className="stack-sm">
                <strong>{frenchError(extract.error)}</strong>
                {modelDown ? (
                  <span className="small muted">
                    Votre texte est conservé. FastJob peut créer un profil
                    minimal sans IA (nom, email, téléphone, compétences), que
                    vous pourrez compléter ou ré-analyser plus tard.
                  </span>
                ) : (
                  <span className="small muted">
                    Votre texte est conservé. Vous pouvez réessayer.
                  </span>
                )}
              </div>
            </RiskBanner>
          )}

          <div className="row-wrap">
            <Button
              busy={extract.pending}
              disabled={
                !reviewText.trim() ||
                degraded.pending ||
                modelCheckPending ||
                ollamaDown
              }
              onClick={() => void extract.run()}
            >
              {extract.error ? "Réessayer l'analyse" : "Analyser et enrichir mon profil"}
            </Button>
            {canContinueWithoutAi && (
              <Button
                variant="outline"
                busy={degraded.pending}
                disabled={!reviewText.trim() || extract.pending}
                onClick={() => void degraded.run()}
              >
                Continuer sans IA
              </Button>
            )}
          </div>
        </div>
      </Card>
    );
  }

  // ---- Phase 3: recap ------------------------------------------------------
  const recapRecord = asRecord(recap);
  const fieldsUpdated = asArray<string>(recapRecord.fields_updated);
  const skillsFound = asNumber(recapRecord.skills_found) ?? 0;
  const warnings = asArray<string>(recapRecord.warnings);
  const wasDegraded = recapRecord.degraded === true;

  return (
    <Card
      title={wasDegraded ? "Profil minimal créé" : "Import terminé"}
      actions={
        <Button variant="outline" size="sm" onClick={reset}>
          Importer un autre CV
        </Button>
      }
    >
      <div className="stack">
        {wasDegraded && (
          <RiskBanner kinds={[]} tone="info">
            Créé sans IA à partir de ce que FastJob a pu lire. Complétez-le dans
            vos préférences, ou relancez l'analyse IA quand le modèle local sera
            disponible.
          </RiskBanner>
        )}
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
