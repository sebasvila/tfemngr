import { useI18n } from "../i18n";
import { statusKey } from "../i18n/labels";
import { statusTone } from "./statusTone";

export function StatusBadge({
  status,
  label,
}: {
  status: string;
  label?: string;
}) {
  const { t } = useI18n();
  const text = label ?? t(statusKey(status));
  return (
    <span className={`status-badge status-badge-${statusTone(status)}`}>
      {text}
    </span>
  );
}
