import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { authApi } from "../api/endpoints/auth";
import {
  ApiError,
  clearStoredToken,
  getStoredToken,
  storeToken,
} from "../api/http";
import type { Me } from "../api/types";
import { invalidateQueryCache } from "../hooks/useQuery";

export type AuthStatus = "loading" | "authenticated" | "unauthenticated";

interface AuthContextValue {
  status: AuthStatus;
  me: Me | null;
  /** Last auth bootstrap error (server unreachable, etc.). */
  error: string | null;
  loginWithToken: (token: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const ME_STORAGE_KEY = "fastjob.me";

function readCachedMe(): Me | null {
  const token = getStoredToken();
  if (!token) {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(ME_STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") {
      return null;
    }
    const record = parsed as { token?: unknown; identity?: unknown };
    if (record.token !== token || !record.identity || typeof record.identity !== "object") {
      return null;
    }
    return record.identity as Me;
  } catch {
    return null;
  }
}

function storeCachedMe(identity: Me): void {
  const token = getStoredToken();
  if (!token) {
    clearCachedMe();
    return;
  }
  try {
    window.localStorage.setItem(ME_STORAGE_KEY, JSON.stringify({ token, identity }));
  } catch {
    // Auth still works without the local fast-path cache.
  }
}

function clearCachedMe(): void {
  try {
    window.localStorage.removeItem(ME_STORAGE_KEY);
  } catch {
    // Nothing else to clean.
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(() => readCachedMe());
  const [status, setStatus] = useState<AuthStatus>(() =>
    readCachedMe() ? "authenticated" : "loading",
  );
  const [error, setError] = useState<string | null>(null);

  const bootstrap = useCallback(async () => {
    setError(null);
    try {
      const identity = await authApi.me();
      storeCachedMe(identity);
      setMe(identity);
      setStatus("authenticated");
    } catch (err) {
      setMe(null);
      if (err instanceof ApiError && err.status === 401) {
        clearStoredToken();
        clearCachedMe();
        invalidateQueryCache();
        setStatus("unauthenticated");
      } else {
        setStatus("unauthenticated");
        setError(
          err instanceof ApiError ? err.message : "Connexion au serveur impossible",
        );
      }
    }
  }, []);

  useEffect(() => {
    void bootstrap();
  }, [bootstrap]);

  const loginWithToken = useCallback(
    async (token: string) => {
      invalidateQueryCache();
      clearCachedMe();
      storeToken(token.trim());
      try {
        const identity = await authApi.me();
        storeCachedMe(identity);
        setMe(identity);
        setStatus("authenticated");
        setError(null);
      } catch (err) {
        clearStoredToken();
        clearCachedMe();
        invalidateQueryCache();
        throw err;
      }
    },
    [],
  );

  const logout = useCallback(async () => {
    if (getStoredToken()) {
      try {
        await authApi.revokeCurrentSession();
      } catch {
        // Token may already be invalid — local logout is still correct.
      }
    }
    clearStoredToken();
    clearCachedMe();
    invalidateQueryCache();
    setMe(null);
    setStatus("unauthenticated");
  }, []);

  const value = useMemo(
    () => ({
      status,
      me,
      error,
      loginWithToken,
      logout,
      refreshMe: bootstrap,
    }),
    [status, me, error, loginWithToken, logout, bootstrap],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth doit être utilisé sous <AuthProvider>");
  }
  return context;
}
