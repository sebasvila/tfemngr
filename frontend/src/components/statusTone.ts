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
]);

export function statusTone(status: string): string {
  if (ERROR_STATUSES.has(status)) return "error";
  if (OK_STATUSES.has(status)) return "ok";
  if (PENDING_STATUSES.has(status)) return "pending";
  return "neutral";
}
