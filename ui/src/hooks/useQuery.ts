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

interface QueryOptions {
  enabled?: boolean;
  cacheKey?: string;
}

const queryCache = new Map<string, unknown>();

export function invalidateQueryCache(prefix?: string): void {
  if (!prefix) {
    queryCache.clear();
    return;
  }
  for (const key of queryCache.keys()) {
    if (key.startsWith(prefix)) {
      queryCache.delete(key);
    }
  }
}

/**
 * Minimal data-fetching hook: tracks loading/error/data, refetches when
 * `deps` change, ignores out-of-order responses.
 */
export function useQuery<T>(
  fetcher: () => Promise<T>,
  deps: unknown[] = [],
  options: QueryOptions = {},
): QueryState<T> {
  const enabled = options.enabled ?? true;
  const cacheKey = options.cacheKey;
  const cachedData = cacheKey ? (queryCache.get(cacheKey) as T | undefined) : undefined;
  const [data, setData] = useState<T | null>(cachedData ?? null);
  const [loading, setLoading] = useState(enabled && cachedData === undefined);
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
          if (cacheKey) {
            queryCache.set(cacheKey, result);
          }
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
  }, [cacheKey]);

  useEffect(() => {
    if (!enabled) {
      setLoading(false);
      return;
    }
    if (cacheKey && queryCache.has(cacheKey)) {
      setData(queryCache.get(cacheKey) as T);
      setLoading(false);
      return;
    }
    execute(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, enabled, cacheKey]);

  return {
    data,
    loading,
    error,
    refetch: useCallback(() => execute(false), [execute]),
    refresh: useCallback(() => execute(true), [execute]),
  };
}
