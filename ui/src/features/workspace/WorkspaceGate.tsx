import { useEffect, useMemo, useState, type ReactNode } from "react";
import { applicationsApi } from "../../api/endpoints/applications";
import { cvApi } from "../../api/endpoints/cv";
import { dashboardApi } from "../../api/endpoints/dashboard";
import { profileApi } from "../../api/endpoints/profile";
import { workspaceApi } from "../../api/endpoints/workspace";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { Spinner } from "../../components/ui/Spinner";
import { useAction } from "../../hooks/useAction";
import { asNumber, asRecord, asString, pickList } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";

type GateStatus = "loading" | "clear" | "blocked" | "error";

interface WorkspaceGateProps {
  children: ReactNode;
}

interface WorkspaceProbe {
  hasExistingData: boolean;
  signals: string[];
}

const STORAGE_PREFIX = "fastjob.workspace.confirmed.v1";

const profileFields = [
  "first_name",
  "last_name",
  "email",
  "phone",
  "address",
  "github_username",
  "linkedin_url",
  "portfolio_url",
  "skills_required",
  "skills_nice_to_have",
  "onsite_zones",
];

const cvFields = [
  "headline",
  "summary",
  "target_roles",
  "core_skills",
  "experiences",
  "education_entries",
  "languages",
  "certifications",
  "projects",
];

function hasValue(value: unknown): boolean {
  if (value === null || value === undefined) {
    return false;
  }
  if (typeof value === "string") {
    return value.trim().length > 0;
  }
  if (Array.isArray(value)) {
    return value.length > 0;
  }
  if (typeof value === "object") {
    return Object.keys(value).length > 0;
  }
  return Boolean(value);
}

function countDashboardItems(payload: unknown): number {
  const counts = asRecord(asRecord(payload).counts);
  return Object.values(counts).reduce<number>(
    (total, value) => total + (asNumber(value) ?? 0),
    0,
  );
}

async function probeWorkspace(): Promise<WorkspaceProbe> {
  const [profile, cvProfile, applications, dashboard] = await Promise.all([
    profileApi.get(),
    cvApi.getProfile(),
    applicationsApi.list({ limit: 1 }),
    dashboardApi.get(),
  ]);

  const signals: string[] = [];
  const profileRecord = asRecord(profile);
  if (profileFields.some((field) => hasValue(profileRecord[field]))) {
    signals.push("profil");
  }

  const cvRecord = asRecord(cvProfile);
  if (cvFields.some((field) => hasValue(cvRecord[field]))) {
    signals.push("CV");
  }

  const applicationTotal = asNumber(asRecord(applications).total);
  if ((applicationTotal ?? pickList(applications, "applications").length) > 0) {
    signals.push("candidatures");
  }

  if (countDashboardItems(dashboard) > 0) {
    signals.push("activité");
  }

  return {
    hasExistingData: signals.length > 0,
    signals,
  };
}

/** Blocks private local data until the user confirms workspace ownership. */
export function WorkspaceGate({ children }: WorkspaceGateProps) {
  const { me } = useAuth();
  const storageKey = useMemo(
    () => `${STORAGE_PREFIX}.${asString(me?.user_id, "anonymous")}`,
    [me?.user_id],
  );
  const [status, setStatus] = useState<GateStatus>("loading");
  const [signals, setSignals] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const resetWorkspace = useAction(() => workspaceApi.reset(), {
    onSuccess: () => {
      window.localStorage.removeItem(storageKey);
      window.location.assign("/cv?tab=import");
    },
  });

  const inspect = () => {
    if (window.localStorage.getItem(storageKey) === "confirmed") {
      setStatus("clear");
      return;
    }
    setStatus("loading");
    setError(null);
    void probeWorkspace()
      .then((probe) => {
        setSignals(probe.signals);
        setStatus(probe.hasExistingData ? "blocked" : "clear");
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Inspection impossible.");
        setStatus("error");
      });
  };

  useEffect(() => {
    inspect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [storageKey]);

  if (status === "clear") {
    return <>{children}</>;
  }

  if (status === "loading") {
    return (
      <div className="workspace-gate">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="workspace-gate">
      <Card title="Ce workspace contient déjà des données">
        <div className="stack">
          <p className="muted">
            Avant d'afficher le profil, les candidatures ou les compteurs locaux,
            FastJob doit savoir si ces données sont bien les vôtres.
          </p>
          {status === "blocked" && signals.length > 0 && (
            <p className="small muted">
              Données détectées : {signals.join(", ")}.
            </p>
          )}
          {status === "error" && (
            <p className="small text-danger">
              {error ?? "FastJob n'a pas pu inspecter ce workspace."}
            </p>
          )}
          <div className="row-wrap">
            <Button
              onClick={() => {
                window.localStorage.setItem(storageKey, "confirmed");
                setStatus("clear");
              }}
            >
              C'est mon profil
            </Button>
            <Button
              variant="outline"
              onClick={() => {
                window.localStorage.setItem(storageKey, "confirmed");
                window.location.assign("/cv?tab=import");
              }}
            >
              Importer un autre CV
            </Button>
            <Button
              variant="outline"
              busy={resetWorkspace.pending}
              onClick={() => {
                const confirmed = window.confirm(
                  "Réinitialiser ce workspace local supprimera le profil, les candidatures et les brouillons associés à cet utilisateur. Continuer ?",
                );
                if (confirmed) {
                  void resetWorkspace.run();
                }
              }}
            >
              Réinitialiser
            </Button>
            <Button
              variant="outline"
              onClick={() => window.location.assign("/demo.html")}
            >
              Ouvrir en démo
            </Button>
            <Button variant="ghost" onClick={inspect}>
              Réessayer
            </Button>
          </div>
          {resetWorkspace.error && (
            <p className="small text-danger">{resetWorkspace.error.message}</p>
          )}
          <p className="small muted">
            Réinitialiser agit seulement sur ce workspace local. Ouvrir la démo
            permet d'explorer FastJob sans afficher ces données.
          </p>
        </div>
      </Card>
    </div>
  );
}
