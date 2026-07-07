import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { authApi } from "../../api/endpoints/auth";
import { cvApi } from "../../api/endpoints/cv";
import { githubApi } from "../../api/endpoints/github";
import { profileApi } from "../../api/endpoints/profile";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge, StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { openBlob } from "../../lib/download";
import {
  asArray,
  asNumber,
  asRecord,
  asString,
  pickList,
} from "../../lib/format";
import { useToast } from "../../state/ToastContext";

const TECH_KEYWORDS = [
  "developer",
  "developpeur",
  "developpeuse",
  "engineer",
  "ingenieur",
  "software",
  "frontend",
  "backend",
  "fullstack",
  "full-stack",
  "data",
  "ml",
  "python",
  "java",
  "javascript",
  "typescript",
  "react",
  "node",
  "devops",
  "cloud",
  "api",
];

const GAP_LABELS: Record<string, string> = {
  soft_skills: "soft skills",
  sectors: "secteurs cibles",
  skills: "competences techniques",
  experiences: "experiences detaillees",
  education: "formations",
  languages: "langues",
};

function inferTechnicalProfile(
  profilePayload: Record<string, unknown>,
  cvPayload: Record<string, unknown>,
): boolean {
  const haystack = [
    asString(cvPayload.headline, ""),
    asString(cvPayload.summary, ""),
    asString(profilePayload.github_username, ""),
    ...asArray<string>(cvPayload.target_roles),
    ...asArray<string>(cvPayload.core_skills),
    ...asArray<string>(profilePayload.skills_required),
    ...asArray<string>(profilePayload.skills_nice_to_have),
  ]
    .join(" ")
    .toLowerCase();
  return TECH_KEYWORDS.some((keyword) => haystack.includes(keyword));
}

export function CvNextStepsPanel() {
  const { notify } = useToast();
  const profileQuery = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const cvQuery = useQuery(() => cvApi.getProfile(), [], { cacheKey: "cv.profile" });
  const gateQuery = useQuery(() => authApi.onboardingGate(), [], {
    cacheKey: "auth.onboarding-gate",
  });
  const docsQuery = useQuery(() => cvApi.listDocuments({ limit: 1, offset: 0 }), [], {
    cacheKey: "cv.documents.latest",
  });
  const gapsQuery = useQuery(() => profileApi.skillGaps(), [], {
    cacheKey: "profile.skill-gaps",
  });
  const profileRecord = asRecord(profileQuery.data);
  const cvRecord = asRecord(cvQuery.data);
  const githubRelevant =
    Boolean(asString(profileRecord.github_username, "").trim()) ||
    inferTechnicalProfile(profileRecord, cvRecord);
  const githubStatusQuery = useQuery(() => githubApi.status(), [githubRelevant], {
    enabled: githubRelevant,
    cacheKey: "github.status",
  });
  const [username, setUsername] = useState("");
  const [token, setToken] = useState("");

  useEffect(() => {
    const profile = asRecord(profileQuery.data);
    if (!username.trim()) {
      setUsername(asString(profile.github_username, ""));
    }
  }, [profileQuery.data, username]);

  const extractGithub = useAction(
    () => githubApi.extract({ username, max_repos: 50 }),
    {
      onSuccess: () => {
        notify("Analyse GitHub lancee. FastJob va miner vos repos.", "success");
        githubStatusQuery.refetch();
      },
    },
  );

  const saveAndExtractGithub = useAction(
    async () => {
      const currentProfile = asRecord(profileQuery.data);
      const storedUsername = asString(currentProfile.github_username, "");
      const tokenConfigured = asRecord(githubStatusQuery.data).token
        ? asRecord(asRecord(githubStatusQuery.data).token).configured === true
        : false;

      const mustSave =
        Boolean(token.trim()) || (username.trim() && username.trim() !== storedUsername);
      if (mustSave) {
        const saved = await githubApi.saveToken({
          github_username: username,
          github_token: token,
        });
        if (!saved) {
          throw new Error("Impossible d'enregistrer les acces GitHub.");
        }
      } else if (!tokenConfigured || !username.trim()) {
        throw new Error("Renseignez votre username GitHub et un token d'acces.");
      }

      return githubApi.extract({ username, max_repos: 50 });
    },
    {
      onSuccess: () => {
        notify("GitHub enregistre puis analyse lancee.", "success");
        setToken("");
        profileQuery.refetch();
        githubStatusQuery.refetch();
      },
    },
  );

  const researchDiplomas = useAction(
    () => profileApi.researchDiplomas({ dry_run: false, confirm: true }),
    {
      onSuccess: (result) => {
        const payload = asRecord(result);
        notify(
          `${asNumber(payload.skills_added) ?? 0} competence(s) ajoutee(s) depuis vos formations.`,
          "success",
        );
        gapsQuery.refetch();
        cvQuery.refetch();
        profileQuery.refetch();
      },
    },
  );

  const openLatestPdf = useAction(
    async (documentId: number) => openBlob(await cvApi.documentPdf(documentId)),
    {
      onError: (error) => notify(`PDF indisponible : ${error.message}`, "error"),
    },
  );
  const openReferencePdf = useAction(
    async () => openBlob(await cvApi.profilePdf({ template: "modern", language: "fr" })),
    {
      onError: (error) =>
        notify(`Apercu PDF indisponible : ${error.message}`, "error"),
    },
  );

  const loading =
    profileQuery.loading ||
    cvQuery.loading ||
    gateQuery.loading ||
    docsQuery.loading ||
    gapsQuery.loading ||
    githubStatusQuery.loading;
  const error =
    profileQuery.error ||
    cvQuery.error ||
    gateQuery.error ||
    docsQuery.error ||
    gapsQuery.error ||
    githubStatusQuery.error;

  return (
    <AsyncView
      loading={loading}
      error={error}
      data={{
        profile: profileQuery.data,
        cv: cvQuery.data,
        gate: gateQuery.data,
        docs: docsQuery.data,
        gaps: gapsQuery.data,
        github: githubStatusQuery.data,
      }}
      onRetry={() => {
        profileQuery.refetch();
        cvQuery.refetch();
        gateQuery.refetch();
        docsQuery.refetch();
        gapsQuery.refetch();
        githubStatusQuery.refetch();
      }}
    >
      {(data) => {
        const profile = asRecord(data.profile);
        const cvProfile = asRecord(data.cv);
        const gate = asRecord(data.gate);
        const automationGate = asRecord(gate.automation_gate);
        const githubStatus = asRecord(data.github);
        const tokenMeta = asRecord(githubStatus.token);
        const latestJob = asRecord(githubStatus.latest_job);
        const gaps = asArray<string>(asRecord(data.gaps).skill_gaps);
        const documents = pickList<Record<string, unknown>>(data.docs, "documents");
        const latestDocument = documents[0] ? asRecord(documents[0]) : null;
        const documentsTotal = asNumber(asRecord(data.docs).total) ?? 0;
        const educationEntries = asArray<Record<string, unknown>>(cvProfile.education_entries);
        const technicalProfile = inferTechnicalProfile(profile, cvProfile);
        const hasReferenceCv =
          Boolean(asString(cvProfile.headline, "").trim()) ||
          Boolean(asString(cvProfile.summary, "").trim()) ||
          asArray<string>(cvProfile.core_skills).length > 0 ||
          asArray<Record<string, unknown>>(cvProfile.experiences).length > 0;

        return (
          <div className="grid-2">
            <Card
              title="Et maintenant ?"
              actions={
                automationGate.allowed === true ? (
                  <Badge tone="ok">Automatisation possible</Badge>
                ) : (
                  <Badge tone="warn">Profil encore incomplet</Badge>
                )
              }
            >
              <div className="stack">
                <p className="small muted">
                  Votre CV de reference est la base de travail de FastJob. Un
                  apercu PDF est disponible tout de suite pour verifier le
                  rendu, puis des versions ciblees seront generees pour chaque
                  offre utile.
                </p>
                <div className="row-wrap">
                  <Badge tone="brand">{documentsTotal} CV genere(s)</Badge>
                  <Badge tone={gaps.length === 0 ? "ok" : "warn"}>
                    {gaps.length} zone(s) a completer
                  </Badge>
                  <Badge tone={tokenMeta.configured === true ? "ok" : "neutral"}>
                    GitHub {tokenMeta.configured === true ? "configure" : "non configure"}
                  </Badge>
                </div>
                {automationGate.allowed !== true && (
                  <p className="small muted">
                    FastJob ne peut pas encore tout automatiser:{" "}
                    {asString(automationGate.reason, "certaines etapes manquent")}.
                  </p>
                )}
                {!latestDocument && hasReferenceCv && (
                  <p className="small muted">
                    L'apercu PDF ci-dessous montre votre CV de reference actuel.
                    Les CV generes s'ajouteront ensuite quand FastJob adaptera
                    ce profil a des offres concretes.
                  </p>
                )}
                <div className="row-wrap">
                  <Link className="btn" to="/autopilot">
                    Confier ma recherche a FastJob
                  </Link>
                  <Button
                    variant="outline"
                    busy={openReferencePdf.pending}
                    disabled={!hasReferenceCv}
                    onClick={() => void openReferencePdf.run()}
                  >
                    Ouvrir l'apercu PDF
                  </Button>
                  <Link className="btn btn--outline" to="/profile">
                    Corriger mon profil
                  </Link>
                  <Link className="btn btn--outline" to="/cv?tab=documents">
                    Voir mes CV generes
                  </Link>
                </div>
                {latestDocument && (
                  <div className="row-wrap">
                    <span className="small muted">
                      Dernier PDF disponible: {asString(latestDocument.template, "CV")} /{" "}
                      {asString(latestDocument.language, "fr")}
                    </span>
                    {asNumber(latestDocument.id) !== null && (
                      <Button
                        variant="outline"
                        size="sm"
                        busy={openLatestPdf.pending}
                        onClick={() => void openLatestPdf.run(asNumber(latestDocument.id)!)}
                      >
                        Ouvrir le dernier PDF
                      </Button>
                    )}
                  </div>
                )}
              </div>
            </Card>

            <Card
              title="GitHub et portfolio"
              actions={<StatusBadge status={latestJob.status ?? "idle"} />}
            >
              <div className="stack">
                <p className="small muted">
                  Si vous avez du code public utile, FastJob peut verifier vos
                  competences a partir de vos depots et enrichir votre profil.
                </p>
                {!technicalProfile && (
                  <p className="small muted">
                    Profil technique non detecte de facon certaine. Vous pouvez
                    quand meme brancher GitHub si vous avez des repos utiles.
                  </p>
                )}
                <TextField
                  label="Nom d'utilisateur GitHub"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  placeholder="ex. : octocat"
                />
                <TextField
                  label="Token GitHub"
                  type="password"
                  value={token}
                  onChange={(event) => setToken(event.target.value)}
                  hint={
                    tokenMeta.configured === true
                      ? `Token deja configure (${asString(tokenMeta.masked_value, "masque")})`
                      : "Un token lecture seule suffit pour analyser vos repos."
                  }
                />
                {(extractGithub.error || saveAndExtractGithub.error) && (
                  <p className="small text-danger">
                    {saveAndExtractGithub.error?.message ||
                      extractGithub.error?.message}
                  </p>
                )}
                <div className="row-wrap">
                  <Button
                    busy={saveAndExtractGithub.pending}
                    disabled={!username.trim() || (!token.trim() && tokenMeta.configured !== true)}
                    onClick={() => void saveAndExtractGithub.run()}
                  >
                    Enregistrer puis analyser GitHub
                  </Button>
                  <Button
                    variant="outline"
                    busy={extractGithub.pending}
                    disabled={!username.trim() || tokenMeta.configured !== true}
                    onClick={() => void extractGithub.run()}
                  >
                    Relancer l'analyse
                  </Button>
                </div>
                <div className="row-wrap">
                  <Badge tone="info">
                    {asNumber(githubStatus.repo_count) ?? 0} depot(s) analyses
                  </Badge>
                  <Badge tone="info">
                    {asNumber(githubStatus.skill_count) ?? 0} competence(s) prouvee(s)
                  </Badge>
                </div>
              </div>
            </Card>

            <Card title="Formations et competences implicites">
              <div className="stack">
                <p className="small muted">
                  Vos formations peuvent cacher des mots-cles utiles. FastJob
                  peut relire les programmes et recuperer des competences
                  implicites pour mieux cibler les offres.
                </p>
                <div className="row-wrap">
                  <Badge tone={educationEntries.length > 0 ? "brand" : "neutral"}>
                    {educationEntries.length} formation(s)
                  </Badge>
                  <Badge tone={gaps.length === 0 ? "ok" : "warn"}>
                    {gaps.length} gap(s) detecte(s)
                  </Badge>
                </div>
                {gaps.length > 0 && (
                  <p className="small muted">
                    A completer en priorite:{" "}
                    {gaps
                      .slice(0, 4)
                      .map((gap) => GAP_LABELS[gap] ?? gap)
                      .join(", ")}
                    .
                  </p>
                )}
                <RiskBanner kinds={["network", "llm"]} tone="info">
                  La recherche diplomes utilise internet et le moteur IA
                  FastJob pour recuperer les competences implicites de vos
                  formations.
                </RiskBanner>
                {researchDiplomas.error && (
                  <p className="small text-danger">{researchDiplomas.error.message}</p>
                )}
                <div className="row-wrap">
                  <Button
                    busy={researchDiplomas.pending}
                    disabled={educationEntries.length === 0}
                    onClick={() => void researchDiplomas.run()}
                  >
                    Chercher les competences de mes formations
                  </Button>
                  <Link className="btn btn--outline" to="/profile">
                    Voir l'analyse du profil
                  </Link>
                </div>
              </div>
            </Card>
          </div>
        );
      }}
    </AsyncView>
  );
}
