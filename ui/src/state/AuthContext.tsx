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
  if (!getStoredToken()) {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(ME_STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? (parsed as Me) : null;
  } catch {
    return null;
  }
}

function storeCachedMe(identity: Me): void {
  try {
    window.localStorage.setItem(ME_STORAGE_KEY, JSON.stringify(identity));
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
