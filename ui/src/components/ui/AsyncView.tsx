import type { ReactNode } from "react";
import type { ApiError } from "../../api/http";
import { Button } from "./Button";
import { Icon } from "./Icon";
import { Spinner } from "./Spinner";

interface AsyncViewProps<T> {
  loading: boolean;
  error: ApiError | null;
  data: T | null;
  onRetry?: () => void;
  /** Return true when the loaded payload should show the empty state. */
  isEmpty?: (data: T) => boolean;
  emptyTitle?: string;
  emptyHint?: string;
  emptyAction?: ReactNode;
  children: (data: T) => ReactNode;
}

/** Switches between loading / error / empty / content states for a query. */
export function AsyncView<T>({
  loading,
  error,
  data,
  onRetry,
  isEmpty,
  emptyTitle = "Rien a afficher pour le moment",
  emptyHint,
  emptyAction,
  children,
}: AsyncViewProps<T>) {
  if (loading && data === null) {
    return (
      <div className="state-block">
        <Spinner />
        <span>Chargement...</span>
      </div>
    );
  }

  if (error && data === null) {
    return (
      <div className="state-block" role="alert">
        <Icon name="warning" size={26} />
        <span className="state-block__title">Une erreur est survenue</span>
        <span className="small">{error.message}</span>
        {onRetry && (
          <Button variant="outline" onClick={onRetry}>
            Reessayer
          </Button>
        )}
      </div>
    );
  }

  if (data === null || (isEmpty && isEmpty(data))) {
    return (
      <div className="state-block">
        <Icon name="search" size={26} />
        <span className="state-block__title">{emptyTitle}</span>
        {emptyHint && <span className="small">{emptyHint}</span>}
        {emptyAction}
      </div>
    );
  }

  return <>{children(data)}</>;
}
