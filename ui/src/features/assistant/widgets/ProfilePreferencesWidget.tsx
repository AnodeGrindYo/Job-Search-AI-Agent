import { PreferencesForm } from "../../profile/PreferencesForm";

export function ProfilePreferencesWidget({
  onRefreshContext,
}: {
  onRefreshContext?: () => void;
}) {
  return <PreferencesForm onSaved={() => onRefreshContext?.()} />;
}
