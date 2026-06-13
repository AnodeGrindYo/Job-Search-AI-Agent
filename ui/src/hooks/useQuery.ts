import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "../api/http";

export interface QueryState<T> {
  data: T | null;
  loading: boolean;
  error: ApiError | null;
  refetch: () => void;
  /** Refetch without flipping the loading flag (for realtime refreshes). */
  refresh: () => void;
}

/**
 * Minimal data-fetching hook: tracks loading/error/data, refetches when
 * `deps` change, ignores out-of-order responses.
 */
export function useQuery<T>(
  fetcher: () => Promise<T>,
  deps: unknown[] = [],
): QueryState<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const requestSeq = useRef(0);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const execute = useCallback((silent: boolean) => {
    const seq = ++requestSeq.current;
    if (!silent) {
      setLoading(true);
    }
    setError(null);
    fetcherRef
      .current()
      .then((result) => {
        if (seq === requestSeq.current) {
          setData(result);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (seq === requestSeq.current) {
          setError(
            err instanceof ApiError
              ? err
              : new ApiError(0, "Erreur inattendue", err),
          );
          setLoading(false);
        }
      });
  }, []);

  useEffect(() => {
    execute(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return {
    data,
    loading,
    error,
    refetch: useCallback(() => execute(false), [execute]),
    refresh: useCallback(() => execute(true), [execute]),
  };
}
