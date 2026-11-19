import type { components } from "../../api/schema";
import type { TranslationKey } from "../../i18n/resources";

export type StudentAcademicStatus =
  components["schemas"]["StudentAcademicStatus"];
export type TeacherAvailabilityReason =
  components["schemas"]["TeacherAvailabilityReason"];

export const STATE_OPTIONS: Array<{
  value: StudentAcademicStatus;
  key: TranslationKey;
}> = [
  { value: "ENROLLED", key: "people.policy.state.enrolled" },
  { value: "TFE_PENDING_ENROLMENT", key: "people.policy.state.pending" },
  { value: "SUSPENDED", key: "people.policy.state.suspended" },
  { value: "ON_LEAVE", key: "people.policy.state.onLeave" },
  { value: "GRADUATED", key: "people.policy.state.graduated" },
  { value: "NOT_ELIGIBLE", key: "people.policy.state.notEligible" },
];

export const REASON_OPTIONS: Array<{
  value: TeacherAvailabilityReason;
  key: TranslationKey;
}> = [
  { value: "LEAVE", key: "people.policy.reason.leave" },
  { value: "SABBATICAL", key: "people.policy.reason.sabbatical" },
  { value: "REDUCED_LOAD", key: "people.policy.reason.reducedLoad" },
  { value: "OTHER", key: "people.policy.reason.other" },
];

export function reasonKey(value: TeacherAvailabilityReason): TranslationKey {
  return (
    REASON_OPTIONS.find((option) => option.value === value)?.key ??
    "people.policy.reason.other"
  );
}
