import { useState } from "react";
import { githubApi } from "../../api/endpoints/github";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asRecord, asString, formatScore } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** GitHub portfolio mining: credentials, extraction job, repos and proven skills. */
export function GithubPanel() {
  const { notify } = useToast();
  const [username, setUsername] = useState("");
  const [token, setToken] = useState("");

  const statusQuery = useQuery(() => githubApi.status(), []);
  const reposQuery = useQuery(() => githubApi.repos(30), []);
  const skillsQuery = useQuery(() => githubApi.skills(undefined, 50), []);

  const saveToken = useAction(
    () => githubApi.saveToken({ github_username: username, github_token: token }),
    {
      onSuccess: () => {
        notify("Accès GitHub enregistrés ✓", "success");
        setToken("");
      },
    },
  );

  const extract = useAction(() => githubApi.extract({ max_repos: 50 }), {
    onSuccess: () => {
      notify("Analyse GitHub lancée — suivez l'avancement ci-dessous.", "success");
      statusQuery.refetch();
    },
  });

  const status = asRecord(statusQuery.data);
  const job = asRecord(status.latest_job);
  const repos = asArray<Record<string, unknown>>(
    asRecord(reposQuery.data).repos ?? reposQuery.data,
  );
  const skills = asArray<Record<string, unknown>>(
    asRecord(skillsQuery.data).skills ?? skillsQuery.data,
  );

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
                🔍 Analyser mon GitHub
              </Button>
              <Button variant="outline" onClick={statusQuery.refetch}>
                Actualiser le statut
              </Button>
            </div>
          </div>
        </Card>
      </div>

      <Card title="Compétences prouvées par votre code">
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
              rowKey={(row) => asString(row.skill_name ?? row.name, String(Math.random()))}
              columns={[
                {
                  key: "name",
                  header: "Compétence",
                  render: (row) => <strong>{asString(row.skill_name ?? row.name)}</strong>,
                },
                {
                  key: "category",
                  header: "Catégorie",
                  render: (row) => asString(row.category),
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
              rowKey={(row) => asString(row.repo_name ?? row.name, String(Math.random()))}
              columns={[
                {
                  key: "name",
                  header: "Dépôt",
                  render: (row) => <strong>{asString(row.repo_name ?? row.name)}</strong>,
                },
                {
                  key: "language",
                  header: "Langage",
                  render: (row) => asString(row.primary_language ?? row.language),
                },
                {
                  key: "description",
                  header: "Description",
                  render: (row) => (
                    <span className="muted">{asString(row.description, "")}</span>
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
