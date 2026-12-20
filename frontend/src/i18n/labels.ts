import type { components } from "../api/schema";
import type { Role } from "../auth/session";
import type { Locale, TranslationKey } from "./resources";

export type HomeScope = "STUDENT" | "TEACHER" | "VICEDEAN" | "REGISTRAR";
export type ThesisModality = components["schemas"]["ThesisModality"];
export type ThesisVisibleState =
  components["schemas"]["ThesisVisibleState"];
export type ThesisCallKind = components["schemas"]["DefenceCallKind"];
export type ConfidentialityReason =
  components["schemas"]["ConfidentialityReason"];
export type SupervisorRole =
  | components["schemas"]["ThesisSupervisorRole"]
  | "EXTERNAL_ADVISOR";

export const LANGUAGE_KEYS: Record<Locale, TranslationKey> = {
  ca: "language.ca",
  en: "language.en",
};

export const MODALITY_KEYS: Record<ThesisModality, TranslationKey> = {
  A: "tfe.modality.A",
  B: "tfe.modality.B",
};

export const CALL_KIND_KEYS: Record<ThesisCallKind, TranslationKey> = {
  ORDINARY: "reference.call.ordinary",
  ADDITIONAL: "reference.call.additional",
};

export const VISIBLE_STATE_KEYS: Record<ThesisVisibleState, TranslationKey> = {
  STUDENT_AGREEMENT_PENDING: "tfe.visibleState.STUDENT_AGREEMENT_PENDING",
  AWAITING_INSCRIPTION: "tfe.visibleState.AWAITING_INSCRIPTION",
  ENROLMENT_PENDING: "tfe.visibleState.ENROLMENT_PENDING",
  SUBMISSION_PENDING: "tfe.visibleState.SUBMISSION_PENDING",
  UNDER_REVIEW: "tfe.visibleState.UNDER_REVIEW",
  APPROVED_FOR_DEFENCE: "tfe.visibleState.APPROVED_FOR_DEFENCE",
  DEFENDED: "tfe.visibleState.DEFENDED",
  CLOSED: "tfe.visibleState.CLOSED",
};

export const CONFIDENTIALITY_REASON_KEYS: Record<
  ConfidentialityReason,
  TranslationKey
> = {
  NON_ANONYMIZABLE_PERSONAL_DATA:
    "tfe.confidentiality.reason.NON_ANONYMIZABLE_PERSONAL_DATA",
  CONFIDENTIAL_INDUSTRY_CONTRACT:
    "tfe.confidentiality.reason.CONFIDENTIAL_INDUSTRY_CONTRACT",
  INVENTION_OR_PATENT: "tfe.confidentiality.reason.INVENTION_OR_PATENT",
};

export const SUPERVISOR_KEYS: Record<SupervisorRole, TranslationKey> = {
  ADVISOR: "tfe.supervisor.ADVISOR",
  CO_ADVISOR: "tfe.supervisor.CO_ADVISOR",
  TUTOR: "tfe.supervisor.TUTOR",
  EXTERNAL_ADVISOR: "tfe.supervisor.EXTERNAL_ADVISOR",
};

export const REGISTRAR_REASON_KEYS: Record<string, TranslationKey> = {
  STUDENT_NOT_ELIGIBLE: "tfe.registrar.reason.STUDENT_NOT_ELIGIBLE",
  THESIS_DATA_MISMATCH: "tfe.registrar.reason.THESIS_DATA_MISMATCH",
  ACADEMIC_YEAR_INVALID: "tfe.registrar.reason.ACADEMIC_YEAR_INVALID",
  OTHER: "tfe.registrar.reason.OTHER",
};

export const DEGREE_LEVEL_KEYS: Record<string, TranslationKey> = {
  UNDERGRADUATE: "tfe.degreeLevel.UNDERGRADUATE",
  MASTER: "tfe.degreeLevel.MASTER",
};

export const ROLE_DESCRIPTION_KEYS: Record<Role, TranslationKey> = {
  SUPERUSER: "role.SUPERUSER.description",
  CLERK_ADMIN: "role.CLERK_ADMIN.description",
  CLERK_PLAIN: "role.CLERK_PLAIN.description",
  VICEDEAN: "role.VICEDEAN.description",
  TEACHER: "role.TEACHER.description",
  DEGREE_COORDINATOR: "role.DEGREE_COORDINATOR.description",
  STUDENT: "role.STUDENT.description",
};

export const HOME_SCOPE_KEYS: Record<HomeScope, TranslationKey> = {
  STUDENT: "home.scope.STUDENT",
  TEACHER: "home.scope.TEACHER",
  VICEDEAN: "home.scope.VICEDEAN",
  REGISTRAR: "home.scope.REGISTRAR",
};

export const STATUS_KEYS: Record<string, TranslationKey> = {
  DRAFT: "status.DRAFT",
  CONFIDENTIALITY_APPROVAL: "status.CONFIDENTIALITY_APPROVAL",
  ACTIVE: "status.ACTIVE",
  OPEN: "status.OPEN",
  ASSIGNED: "status.ASSIGNED",
  PENDING: "status.PENDING",
  ACCEPTED: "status.ACCEPTED",
  REJECTED: "status.REJECTED",
  CANCELLED: "status.CANCELLED",
  AGREED: "status.AGREED",
  PENDING_REGISTRAR_INSCRIPTION: "status.PENDING_REGISTRAR_INSCRIPTION",
  INSCRIBED: "status.INSCRIBED",
  REGISTRAR_INSCRIPTION_REJECTED:
    "status.REGISTRAR_INSCRIPTION_REJECTED",
  APPROVED: "status.APPROVED",
  WITHDRAWN: "status.WITHDRAWN",
  CLAIMED: "status.CLAIMED",
  COMPLETED: "status.COMPLETED",
  ENROLLED: "status.ENROLLED",
  UNDER_REVIEW: "status.UNDER_REVIEW",
  APPROVED_FOR_DEFENCE: "status.APPROVED_FOR_DEFENCE",
  DEFENDED: "status.DEFENDED",
  EXPIRED: "status.EXPIRED",
  CLOSED: "status.CLOSED",
  PROVISIONAL: "status.PROVISIONAL",
  CONFIRMED: "status.CONFIRMED",
  SUPERSEDED: "status.SUPERSEDED",
  FROZEN: "status.FROZEN",
  LOCKED: "status.LOCKED",
  RUNNING: "status.RUNNING",
  INFEASIBLE: "status.INFEASIBLE",
  UNKNOWN: "status.UNKNOWN",
  FAILED: "status.FAILED",
  APPLIED: "status.APPLIED",
  RECONCILIATION: "status.RECONCILIATION",
  RECEIVED: "status.RECEIVED",
  DEAD_LETTER: "status.DEAD_LETTER",
  unknown: "status.unknown",
};

export function statusKey(status: string): TranslationKey {
  return STATUS_KEYS[status] ?? "status.unknown";
}
