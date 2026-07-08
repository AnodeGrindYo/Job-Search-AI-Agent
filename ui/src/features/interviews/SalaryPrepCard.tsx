import { interviewApi } from "../../api/endpoints/interview";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { StructuredKeyValueList } from "../../components/ui/KeyValueList";
import { useAction } from "../../hooks/useAction";
import { unwrap } from "../../lib/format";

/** Salary negotiation preparation built from profile + offer context. */
export function SalaryPrepCard({ sessionId }: { sessionId: number }) {
  const prep = useAction(() => interviewApi.salaryPrep(sessionId));
  const result = prep.result ? unwrap(prep.result) : null;

  return (
    <Card title="Preparation salaire">
      <div className="stack">
        <p className="small muted">
          Construit vos arguments de negociation a partir de votre profil, de
          l'offre et du contexte entreprise.
        </p>
        {prep.error && <p className="small text-danger">{prep.error.message}</p>}
        <div>
          <Button busy={prep.pending} onClick={() => void prep.run()}>
            Preparer la negociation
          </Button>
        </div>
        {result && <StructuredKeyValueList data={result} />}
      </div>
    </Card>
  );
}
