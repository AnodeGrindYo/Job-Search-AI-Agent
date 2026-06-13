import { interviewApi } from "../../api/endpoints/interview";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { useAction } from "../../hooks/useAction";
import { asString, unwrap } from "../../lib/format";

/** Salary negotiation preparation built from profile + offer context. */
export function SalaryPrepCard({ sessionId }: { sessionId: number }) {
  const prep = useAction(() => interviewApi.salaryPrep(sessionId));
  const result = prep.result ? unwrap(prep.result) : null;

  return (
    <Card title="Préparation salaire">
      <div className="stack">
        <p className="small muted">
          Construit vos arguments de négociation à partir de votre profil, de
          l'offre et du contexte entreprise.
        </p>
        {prep.error && <p className="small text-danger">{prep.error.message}</p>}
        <div>
          <Button busy={prep.pending} onClick={() => void prep.run()}>
            💶 Préparer la négociation
          </Button>
        </div>
        {result && (
          <dl className="kv">
            {Object.entries(result)
              .filter(([, value]) => value !== null && value !== "")
              .map(([key, value]) => (
                <div key={key} style={{ display: "contents" }}>
                  <dt>{key.split("_").join(" ")}</dt>
                  <dd className="prewrap">
                    {typeof value === "object"
                      ? JSON.stringify(value, null, 1)
                      : asString(value)}
                  </dd>
                </div>
              ))}
          </dl>
        )}
      </div>
    </Card>
  );
}
