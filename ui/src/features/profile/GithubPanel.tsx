import { useState } from "react";
import { githubApi } from "../../api/endpoints/github";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge, StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../hooks/useQuery";
import { asArray, asRecord, asString, formatScore, pickList } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

function formatLanguages(value: unknown): string {
  const record = asRecord(value);
  const names = Object.keys(record);
  if (names.length === 0) {
    return "-";
  }
  return names.slice(0, 3).join(", ");
}

/** Optional GitHub portfolio mining, loaded only after explicit user intent. */
export function GithubPanel() {
  const { notify } = useToast();
  const [username, setUsername] = useState("");
  const [token, setToken] = useState("");
  const [category, setCategory] = useState("");
  const [detailsLoaded, setDetailsLoaded] = useState(false);

  const statusQuery = useQuery(() => githubApi.status(), [], {
    enabled: detailsLoaded,
    cacheKey: "github.status",
  });
  const reposQuery = useQuery(() => githubApi.repos(30), [], {
    enabled: detailsLoaded,
    cacheKey: "github.repos.30",
  });
  const skillsQuery = useQuery(
    () => githubApi.skills(category || undefined, 100),
    [category],
    {
      enabled: detailsLoaded,
      cacheKey: `github.skills.${category || "all"}.100`,
    },
  );

  const saveToken = useAction(
    () => githubApi.saveToken({ github_username: username, github_token: token }),
    {
      onSuccess: () => {
        invalidateQueryCache("github.");
        notify("Acces GitHub enregistres", "success");
        setToken("");
        setDetailsLoaded(true);
      },
    },
  );

  const extract = useAction(() => githubApi.extract({ max_repos: 50 }), {
    onSuccess: () => {
      invalidateQueryCache("github.");
      notify("Analyse GitHub lancee. FastJob suivra les resultats ici.", "success");
      setDetailsLoaded(true);
      statusQuery.refetch();
      reposQuery.refetch();
      skillsQuery.refetch();
    },
  });

  const loadDetails = () => {
    setDetailsLoaded(true);
    statusQuery.refetch();
    reposQuery.refetch();
    skillsQuery.refetch();
  };

  const status = asRecord(statusQuery.data);
  const job = asRecord(status.latest_job);
  const repos = pickList<Record<string, unknown>>(reposQuery.data);
  const skills = pickList<Record<string, unknown>>(skillsQuery.data);

  return (
    <div className="stack">
      <div className="grid-2">
        <Card title="Connexion GitHub">
          <div className="stack">
            <p className="small muted">
              Option utile seulement si vos depots prouvent vraiment votre
              travail. Sinon, FastJob utilise votre CV, vos experiences et vos
              preferences.
            </p>
            <TextField
              label="Nom d'utilisateur GitHub"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="ex. : octocat"
            />
            <TextField
              label="Token d'acces personnel"
              type="password"
              value={token}
              onChange={(event) => setToken(event.target.value)}
              hint="Stocke de facon protegee, jamais affiche. Une portee lecture suffit."
            />
            {saveToken.error && (
              <p className="small text-danger">{saveToken.error.message}</p>
            )}
            <Button
              busy={saveToken.pending}
              disabled={!username.trim() || !token.trim()}
              onClick={() => void saveToken.run()}
            >
              Enregistrer mes acces
            </Button>
          </div>
        </Card>

        <Card
          title="Analyse du portfolio"
          actions={
            detailsLoaded ? (
              <StatusBadge status={job.status ?? "jamais lancee"} />
            ) : undefined
          }
        >
          <div className="stack">
            {detailsLoaded ? (
              <div className="row-wrap">
                <span className="badge">
                  {formatScore(status.repo_count)} depots analyses
                </span>
                <span className="badge">
                  {formatScore(status.skill_count)} competences trouvees
                </span>
              </div>
            ) : (
              <p className="small muted">
                Aucun tableau GitHub n'est charge tant que vous ne demandez pas
                cette analyse.
              </p>
            )}
            {extract.error && (
              <p className="small text-danger">{extract.error.message}</p>
            )}
            <div className="row-wrap">
              <Button busy={extract.pending} onClick={() => void extract.run()}>
                Analyser mon GitHub
              </Button>
              <Button variant="outline" onClick={loadDetails}>
                Afficher les donnees GitHub
              </Button>
            </div>
          </div>
        </Card>
      </div>

      {detailsLoaded && (
        <Card
          title="Competences prouvees par votre code"
          actions={
            <select
              className="select"
              style={{ width: "auto" }}
              value={category}
              aria-label="Filtrer par categorie"
              onChange={(event) => setCategory(event.target.value)}
            >
              <option value="">Toutes categories</option>
              <option value="language">Langages</option>
              <option value="framework">Frameworks</option>
              <option value="tool">Outils</option>
              <option value="domain">Domaines</option>
            </select>
          }
        >
          <AsyncView
            loading={skillsQuery.loading}
            error={skillsQuery.error}
            data={skillsQuery.data}
            onRetry={skillsQuery.refetch}
            isEmpty={() => skills.length === 0}
            emptyTitle="Aucune competence extraite pour l'instant"
            emptyHint="Lancez l'analyse GitHub pour alimenter ce tableau."
          >
            {() => (
              <DataTable
                rows={skills}
                rowKey={(row) => asString(row.id ?? row.skill, "skill")}
                columns={[
                  {
                    key: "name",
                    header: "Competence",
                    render: (row) => <strong>{asString(row.skill)}</strong>,
                  },
                  {
                    key: "category",
                    header: "Categorie",
                    render: (row) => <Badge>{asString(row.category, "-")}</Badge>,
                  },
                  {
                    key: "score",
                    header: "Score",
                    render: (row) => formatScore(row.score),
                  },
                  {
                    key: "repos",
                    header: "Depots",
                    render: (row) => asString(row.repo_count, "0"),
                  },
                  {
                    key: "evidence",
                    header: "Preuves",
                    render: (row) => asArray(row.evidence).length || "-",
                  },
                ]}
              />
            )}
          </AsyncView>
        </Card>
      )}

      {detailsLoaded && (
        <Card title="Depots analyses">
          <AsyncView
            loading={reposQuery.loading}
            error={reposQuery.error}
            data={reposQuery.data}
            onRetry={reposQuery.refetch}
            isEmpty={() => repos.length === 0}
            emptyTitle="Aucun depot analyse"
          >
            {() => (
              <DataTable
                rows={repos}
                rowKey={(row) => asString(row.id ?? row.repo_name, "repo")}
                columns={[
                  {
                    key: "name",
                    header: "Depot",
                    render: (row) => (
                      <strong>{asString(row.repo_name ?? row.full_name)}</strong>
                    ),
                  },
                  {
                    key: "language",
                    header: "Langages",
                    render: (row) => formatLanguages(row.languages),
                  },
                  {
                    key: "stars",
                    header: "Stars",
                    render: (row) => asString(row.stars, "0"),
                  },
                  {
                    key: "description",
                    header: "Description",
                    render: (row) => (
                      <span className="muted">
                        {asString(row.summary ?? row.description, "")}
                      </span>
                    ),
                  },
                ]}
              />
            )}
          </AsyncView>
        </Card>
      )}
    </div>
  );
}
