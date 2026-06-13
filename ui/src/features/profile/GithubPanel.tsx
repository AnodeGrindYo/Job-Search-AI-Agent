import { useState } from "react";
import { githubApi } from "../../api/endpoints/github";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge, StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asRecord, asString, formatScore, pickList } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Render the languages object ({Python: 1234, ...}) as a short label. */
function formatLanguages(value: unknown): string {
  const record = asRecord(value);
  const names = Object.keys(record);
  if (names.length === 0) {
    return "—";
  }
  return names.slice(0, 3).join(", ");
}

/** GitHub portfolio mining: credentials, extraction job, repos and proven skills. */
export function GithubPanel() {
  const { notify } = useToast();
  const [username, setUsername] = useState("");
  const [token, setToken] = useState("");
  const [category, setCategory] = useState("");

  const statusQuery = useQuery(() => githubApi.status(), []);
  const reposQuery = useQuery(() => githubApi.repos(30), []);
  const skillsQuery = useQuery(
    () => githubApi.skills(category || undefined, 100),
    [category],
  );

  const saveToken = useAction(
    () => githubApi.saveToken({ github_username: username, github_token: token }),
    {
      onSuccess: () => {
        notify("Accès GitHub enregistrés ", "success");
        setToken("");
      },
    },
  );

  const extract = useAction(() => githubApi.extract({ max_repos: 50 }), {
    onSuccess: () => {
      notify("Analyse GitHub lancée — suivez l'avancement ci-dessous.", "success");
      statusQuery.refetch();
      reposQuery.refetch();
      skillsQuery.refetch();
    },
  });

  // The status endpoint returns the payload flat (no `data` wrapper);
  // repos and skills are wrapped as { data: [...], total }.
  const status = asRecord(statusQuery.data);
  const job = asRecord(status.latest_job);
  const repos = pickList<Record<string, unknown>>(reposQuery.data);
  const skills = pickList<Record<string, unknown>>(skillsQuery.data);

  return (
    <div className="stack">
      <div className="grid-2">
        <Card title="Connexion GitHub">
          <div className="stack">
            <TextField
              label="Nom d'utilisateur GitHub"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="ex. : octocat"
            />
            <TextField
              label="Token d'accès personnel"
              type="password"
              value={token}
              onChange={(event) => setToken(event.target.value)}
              hint="Stocké localement, jamais affiché. Portée « repo » en lecture suffit."
            />
            {saveToken.error && (
              <p className="small text-danger">{saveToken.error.message}</p>
            )}
            <Button
              busy={saveToken.pending}
              disabled={!username.trim() || !token.trim()}
              onClick={() => void saveToken.run()}
            >
              Enregistrer mes accès
            </Button>
          </div>
        </Card>

        <Card
          title="Analyse du portfolio"
          actions={<StatusBadge status={job.status ?? "jamais lancée"} />}
        >
          <div className="stack">
            <p className="small muted">
              FastJob lit vos dépôts publics pour prouver vos compétences :
              langages, sujets, descriptions.
            </p>
            <div className="row-wrap">
              <span className="badge">
                {formatScore(status.repo_count)} dépôts analysés
              </span>
              <span className="badge">
                {formatScore(status.skill_count)} compétences trouvées
              </span>
            </div>
            {extract.error && (
              <p className="small text-danger">{extract.error.message}</p>
            )}
            <div className="row-wrap">
              <Button busy={extract.pending} onClick={() => void extract.run()}>
                Analyser mon GitHub
              </Button>
              <Button variant="outline" onClick={statusQuery.refetch}>
                Actualiser le statut
              </Button>
            </div>
          </div>
        </Card>
      </div>

      <Card
        title="Compétences prouvées par votre code"
        actions={
          <select
            className="select"
            style={{ width: "auto" }}
            value={category}
            aria-label="Filtrer par catégorie"
            onChange={(event) => setCategory(event.target.value)}
          >
            <option value="">Toutes catégories</option>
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
          emptyTitle="Aucune compétence extraite pour l'instant"
          emptyHint="Lancez l'analyse GitHub pour alimenter ce tableau."
        >
          {() => (
            <DataTable
              rows={skills}
              rowKey={(row) => asString(row.id ?? row.skill, String(Math.random()))}
              columns={[
                {
                  key: "name",
                  header: "Compétence",
                  render: (row) => <strong>{asString(row.skill)}</strong>,
                },
                {
                  key: "category",
                  header: "Catégorie",
                  render: (row) => <Badge>{asString(row.category, "—")}</Badge>,
                },
                {
                  key: "score",
                  header: "Score",
                  render: (row) => formatScore(row.score),
                },
                {
                  key: "repos",
                  header: "Dépôts",
                  render: (row) => asString(row.repo_count, "0"),
                },
                {
                  key: "evidence",
                  header: "Preuves",
                  render: (row) => asArray(row.evidence).length || "—",
                },
              ]}
            />
          )}
        </AsyncView>
      </Card>

      <Card title="Dépôts analysés">
        <AsyncView
          loading={reposQuery.loading}
          error={reposQuery.error}
          data={reposQuery.data}
          onRetry={reposQuery.refetch}
          isEmpty={() => repos.length === 0}
          emptyTitle="Aucun dépôt analysé"
        >
          {() => (
            <DataTable
              rows={repos}
              rowKey={(row) => asString(row.id ?? row.repo_name, String(Math.random()))}
              columns={[
                {
                  key: "name",
                  header: "Dépôt",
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
    </div>
  );
}
