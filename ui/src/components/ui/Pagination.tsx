import { Button } from "./Button";

interface PaginationProps {
  offset: number;
  limit: number;
  /** Number of items on the current page (drives the "next" availability). */
  count: number;
  total?: number | null;
  onChange: (offset: number) => void;
}

export function Pagination({ offset, limit, count, total, onChange }: PaginationProps) {
  const hasPrev = offset > 0;
  const hasNext = total != null ? offset + count < total : count >= limit;
  if (!hasPrev && !hasNext) {
    return null;
  }
  const rangeEnd = offset + count;
  return (
    <div className="pagination">
      <Button
        variant="outline"
        size="sm"
        disabled={!hasPrev}
        onClick={() => onChange(Math.max(0, offset - limit))}
      >
        ← Précédent
      </Button>
      <span>
        {offset + 1}–{rangeEnd}
        {total != null ? ` sur ${total}` : ""}
      </span>
      <Button
        variant="outline"
        size="sm"
        disabled={!hasNext}
        onClick={() => onChange(offset + limit)}
      >
        Suivant →
      </Button>
    </div>
  );
}
