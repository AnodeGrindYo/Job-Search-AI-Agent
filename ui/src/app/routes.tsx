import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "../components/layout/AppShell";
import { useAuth } from "../state/AuthContext";
import { useViewMode } from "../state/ViewModeContext";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { ChatHomePage } from "../features/assistant/ChatHomePage";
import { OnboardingPage } from "../features/onboarding/OnboardingPage";
import { ProfilePage } from "../features/profile/ProfilePage";
import { CvPage } from "../features/cv/CvPage";
import { OpeningsPage } from "../features/openings/OpeningsPage";
import { OpeningDetailPage } from "../features/openings/OpeningDetailPage";
import { QualificationPage } from "../features/qualification/QualificationPage";
import { CompaniesPage } from "../features/companies/CompaniesPage";
import { CompanyDetailPage } from "../features/companies/CompanyDetailPage";
import { ApplicationsPage } from "../features/applications/ApplicationsPage";
import { ApplicationDetailPage } from "../features/applications/ApplicationDetailPage";
import { LearningPage } from "../features/learning/LearningPage";
import { InterviewsPage } from "../features/interviews/InterviewsPage";
import { InterviewDetailPage } from "../features/interviews/InterviewDetailPage";
import { FormsPage } from "../features/forms/FormsPage";
import { AutopilotPage } from "../features/autopilot/AutopilotPage";
import { SourcesPage } from "../features/sources/SourcesPage";
import { SourceDetailPage } from "../features/sources/SourceDetailPage";
import { DiscoveryPage } from "../features/discovery/DiscoveryPage";
import { ExportsPage } from "../features/exports/ExportsPage";
import { SettingsPage } from "../features/settings/SettingsPage";
import { AnalyticsPage } from "../features/analytics/AnalyticsPage";

function AdvancedRoute({
  children,
  adminOnly = false,
}: {
  children: JSX.Element;
  adminOnly?: boolean;
}) {
  const { me } = useAuth();
  const { advanced } = useViewMode();
  if (!advanced || (adminOnly && !me?.is_admin)) {
    return <Navigate to="/" replace />;
  }
  return children;
}

/** Authenticated route table. Every page of the product is declared here. */
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<ChatHomePage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/onboarding" element={<OnboardingPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/cv" element={<CvPage />} />
        <Route path="/openings" element={<OpeningsPage />} />
        <Route path="/openings/:openingId" element={<OpeningDetailPage />} />
        <Route path="/qualification" element={<QualificationPage />} />
        <Route path="/companies" element={<CompaniesPage />} />
        <Route path="/companies/:companyId" element={<CompanyDetailPage />} />
        <Route path="/applications" element={<ApplicationsPage />} />
        <Route path="/applications/:applicationId" element={<ApplicationDetailPage />} />
        <Route path="/learning" element={<LearningPage />} />
        <Route path="/interviews" element={<InterviewsPage />} />
        <Route path="/interviews/:interviewId" element={<InterviewDetailPage />} />
        <Route path="/forms" element={<FormsPage />} />
        <Route path="/autopilot" element={<AutopilotPage />} />
        <Route
          path="/sources"
          element={
            <AdvancedRoute>
              <SourcesPage />
            </AdvancedRoute>
          }
        />
        <Route
          path="/sources/:sourceId"
          element={
            <AdvancedRoute>
              <SourceDetailPage />
            </AdvancedRoute>
          }
        />
        <Route
          path="/discovery"
          element={
            <AdvancedRoute adminOnly>
              <DiscoveryPage />
            </AdvancedRoute>
          }
        />
        <Route
          path="/exports"
          element={
            <AdvancedRoute adminOnly>
              <ExportsPage />
            </AdvancedRoute>
          }
        />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
