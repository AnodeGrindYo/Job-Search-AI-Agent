import { BrowserRouter } from "react-router-dom";
import { AuthProvider, useAuth } from "../state/AuthContext";
import { RealtimeProvider } from "../state/RealtimeContext";
import { ToastProvider } from "../state/ToastContext";
import { TelemetryProvider } from "../state/TelemetryProvider";
import { ViewModeProvider } from "../state/ViewModeContext";
import { LoginPage } from "../features/login/LoginPage";
import { Spinner } from "../components/ui/Spinner";
import { AppRoutes } from "./routes";

/** Routes between login and the authenticated app shell. */
function AuthGate() {
  const { status } = useAuth();

  if (status === "loading") {
    return (
      <div className="login-screen">
        <Spinner />
      </div>
    );
  }

  if (status === "unauthenticated") {
    return <LoginPage />;
  }

  return (
    <ViewModeProvider>
      <RealtimeProvider>
        <AppRoutes />
      </RealtimeProvider>
    </ViewModeProvider>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <TelemetryProvider>
            <AuthGate />
          </TelemetryProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
