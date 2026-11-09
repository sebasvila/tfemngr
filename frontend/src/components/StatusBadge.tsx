import { useI18n } from "../i18n";
import type { TranslationKey } from "../i18n/resources";

const ERROR_STATUSES = new Set([
  "REJECTED",
  "REGISTRAR_INSCRIPTION_REJECTED",
  "CANCELLED",
  "FAILED",
  "WITHDRAWN",
  "DEAD_LETTER",
]);

const OK_STATUSES = new Set([
  "OPEN",
  "ACCEPTED",
  "APPROVED",
  "AGREED",
  "INSCRIBED",
  "COMPLETED",
  "APPLIED",
]);

const PENDING_STATUSES = new Set([
  "CONFIDENTIALITY_APPROVAL",
  "PENDING",
  "PENDING_REGISTRAR_INSCRIPTION",
  "CLAIMED",
  "RECONCILIATION",
  "ASSIGNED",
]);

function tone(status: string): string {
  if (ERROR_STATUSES.has(status)) return "status-badge-error";
  if (OK_STATUSES.has(status)) return "status-badge-ok";
  if (PENDING_STATUSES.has(status)) return "status-badge-pending";
  return "status-badge-neutral";
}

export function StatusBadge({
  status,
  label,
}: {
  status: string;
  label?: string;
}) {
  const { t } = useI18n();
  const text = label ?? t(`status.${status}` as TranslationKey);
  return <span className={`status-badge ${tone(status)}`}>{text}</span>;
}
