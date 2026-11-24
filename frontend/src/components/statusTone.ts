const ERROR_STATUSES = new Set([
  "CLOSED",
  "REJECTED",
  "REGISTRAR_INSCRIPTION_REJECTED",
  "CANCELLED",
  "FAILED",
  "WITHDRAWN",
  "DEAD_LETTER",
]);

const OK_STATUSES = new Set([
  "APPROVED_FOR_DEFENCE",
  "DEFENDED",
  "OPEN",
  "ACCEPTED",
  "APPROVED",
  "AGREED",
  "INSCRIBED",
  "COMPLETED",
  "APPLIED",
]);

const PENDING_STATUSES = new Set([
  "AWAITING_INSCRIPTION",
  "ENROLMENT_PENDING",
  "STUDENT_AGREEMENT_PENDING",
  "SUBMISSION_PENDING",
  "UNDER_REVIEW",
  "CONFIDENTIALITY_APPROVAL",
  "PENDING",
  "PENDING_REGISTRAR_INSCRIPTION",
  "CLAIMED",
  "RECONCILIATION",
  "REPLACEMENT_PENDING",
]);

export type StatusTone = "ok" | "pending" | "error" | "neutral";

export function statusTone(status: string): StatusTone {
  if (ERROR_STATUSES.has(status)) return "error";
  if (OK_STATUSES.has(status)) return "ok";
  if (PENDING_STATUSES.has(status)) return "pending";
  return "neutral";
}

export function committeeIssueTone(status: string): StatusTone {
  if (status === "OPEN" || status === "REPLACEMENT_PENDING") return "pending";
  if (status === "RESOLVED") return "ok";
  if (status === "DISMISSED" || status === "WITHDRAWN") return "neutral";
  return statusTone(status);
}

export function committeeReplacementTone(status: string): StatusTone {
  if (status === "PENDING") return "pending";
  if (status === "COMPLETED") return "ok";
  if (status === "REJECTED") return "error";
  return statusTone(status);
}
