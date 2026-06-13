import { useCallback, useState } from "react";
import { ApiError } from "../api/http";

export interface ActionState<TArgs extends unknown[], TResult> {
  run: (...args: TArgs) => Promise<TResult | null>;
  pending: boolean;
  error: ApiError | null;
  result: TResult | null;
  reset: () => void;
}

/**
 * Mutation hook: wraps an async API call with pending/error/result state.
 * `run` resolves with the result, or null when the call failed.
 */
export function useAction<TArgs extends unknown[], TResult>(
  action: (...args: TArgs) => Promise<TResult>,
  options?: {
    onSuccess?: (result: TResult) => void;
    onError?: (error: ApiError) => void;
  },
): ActionState<TArgs, TResult> {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [result, setResult] = useState<TResult | null>(null);

  const run = useCallback(
    async (...args: TArgs): Promise<TResult | null> => {
      setPending(true);
      setError(null);
      try {
        const value = await action(...args);
        setResult(value);
        options?.onSuccess?.(value);
        return value;
      } catch (err) {
        const apiError =
          err instanceof ApiError ? err : new ApiError(0, "Erreur inattendue", err);
        setError(apiError);
        options?.onError?.(apiError);
        return null;
      } finally {
        setPending(false);
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [action],
  );

  return {
    run,
    pending,
    error,
    result,
    reset: useCallback(() => {
      setError(null);
      setResult(null);
    }, []),
  };
}
