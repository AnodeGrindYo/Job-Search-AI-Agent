import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

/**
 * Simple vs advanced view mode.
 *
 * Product promise: the default experience must not look like an operator
 * cockpit. Simple mode (default) shows only the agent-led path; advanced mode
 * reveals inspection/operator surfaces (sources, discovery, stats, exports,
 * admin) for users who explicitly opt in to take back fine-grained control.
 */

const STORAGE_KEY = "fastjob.viewMode";

function readInitial(): boolean {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "advanced";
  } catch {
    return false;
  }
}

interface ViewModeValue {
  advanced: boolean;
  setAdvanced: (value: boolean) => void;
  toggle: () => void;
}

const ViewModeContext = createContext<ViewModeValue | null>(null);

export function ViewModeProvider({ children }: { children: ReactNode }) {
  const [advanced, setAdvancedState] = useState<boolean>(readInitial);

  const setAdvanced = useCallback((value: boolean) => {
    setAdvancedState(value);
    try {
      window.localStorage.setItem(STORAGE_KEY, value ? "advanced" : "simple");
    } catch {
      // Persistence is best-effort; the in-memory value still applies.
    }
  }, []);

  const toggle = useCallback(() => {
    setAdvancedState((current) => {
      const next = !current;
      try {
        window.localStorage.setItem(STORAGE_KEY, next ? "advanced" : "simple");
      } catch {
        // best-effort
      }
      return next;
    });
  }, []);

  const value = useMemo(
    () => ({ advanced, setAdvanced, toggle }),
    [advanced, setAdvanced, toggle],
  );

  return (
    <ViewModeContext.Provider value={value}>{children}</ViewModeContext.Provider>
  );
}

export function useViewMode(): ViewModeValue {
  const context = useContext(ViewModeContext);
  if (!context) {
    throw new Error("useViewMode doit être utilisé sous <ViewModeProvider>");
  }
  return context;
}
