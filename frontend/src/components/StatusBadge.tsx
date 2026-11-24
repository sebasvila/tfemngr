import { useI18n } from "../i18n";
import { statusKey } from "../i18n/labels";
import { statusTone, type StatusTone } from "./statusTone";

export function StatusBadge({
  status,
  label,
  tone,
}: {
  status: string;
  label?: string;
  tone?: StatusTone;
}) {
  const { t } = useI18n();
  const text = label ?? t(statusKey(status));
  return (
    <span className={`status-badge status-badge-${tone ?? statusTone(status)}`}>
      {text}
    </span>
  );
}
