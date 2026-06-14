import { useState } from "react";
import type { QueryParams } from "../../api/http";
import type { Loose } from "../../api/types";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge, type BadgeTone } from "../../components/ui/Badge";
import { Pagination } from "../../components/ui/Pagination";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, pickList } from "../../lib/format";
import { OpeningCard } from "../openings/OpeningCard";

const PAGE_SIZE = 8;

interface QualificationColumnProps {
  title: string;
  tone: BadgeTone;
  fetcher: (query: QueryParams) => Promise<Loose>;
  /** Bump to force a refetch after a qualification run. */
  version: number;
  emptyHint: string;
}

/** One status column of the triage board, independently paginated. */
export function QualificationColumn({
  title,
  tone,
  fetcher,
  version,
  emptyHint,
}: QualificationColumnProps) {
  const [offset, setOffset] = useState(0);
  const query = useQuery(
    () => fetcher({ limit: PAGE_SIZE, offset }),
    [offset, version],
  );

  const openings = pickList<Record<string, unknown>>(query.data, "openings");
  const total = asNumber(asRecord(query.data).total);

  return (
    <section className="stack-sm">
      <div className="row">
        <h2 style={{ fontSize: "1rem" }}>{title}</h2>
        <Badge tone={tone}>{total ?? openings.length}</Badge>
      </div>
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => openings.length === 0}
        emptyTitle="Rien ici"
        emptyHint={emptyHint}
      >
        {() => (
          <>
            <div className="stack-sm">
              {openings.map((opening) => (
                <OpeningCard key={String(opening.id)} opening={opening} />
              ))}
            </div>
            <Pagination
              offset={offset}
              limit={PAGE_SIZE}
              count={openings.length}
              total={total}
              onChange={setOffset}
            />
          </>
        )}
      </AsyncView>
    </section>
  );
}
