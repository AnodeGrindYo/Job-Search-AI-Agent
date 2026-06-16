import { CvImportPanel } from "../../profile/CvImportPanel";

export function CvImportWidget({ onRefreshContext }: { onRefreshContext?: () => void }) {
  return <CvImportPanel onImported={() => onRefreshContext?.()} />;
}
