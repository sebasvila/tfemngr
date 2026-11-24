import type { components } from "../../api/schema";
import type { TranslationKey } from "../../i18n/resources";

export type ReplacementDiagnostic =
  components["schemas"]["CommitteeDiagnosticRead"];

type Translate = (
  key: TranslationKey,
  params?: Record<string, string | number>,
) => string;

const RULE_KEYS: Record<string, TranslationKey> = {
  FULL_TIME: "p27.replacementWhy.fullTime",
  DEGREE: "p27.replacementWhy.degree",
  MAIN_AREA_COVERAGE: "p27.replacementWhy.mainArea",
  SUPERVISOR: "p27.replacementWhy.supervisor",
  AVAILABILITY: "p27.replacementWhy.availability",
  TEACHER_UNAVAILABLE: "p27.replacementWhy.unavailable",
  COMMITTEE_CONFLICT: "p27.replacementWhy.committeeConflict",
  SUPERVISOR_CONFLICT: "p27.replacementWhy.supervisorConflict",
  CONSECUTIVE_LIMIT: "p27.replacementWhy.consecutiveLimit",
  CALL_CAPACITY: "p27.replacementWhy.callCapacity",
  SLOT_INVALID: "p27.replacementWhy.slotInvalid",
  ROOM_INVALID: "p27.replacementWhy.roomInvalid",
  ROOM_BLACKOUT: "p27.replacementWhy.blackout",
  ROOM_CAPACITY: "p27.replacementWhy.roomCapacity",
  REQUESTED_TEACHER_INELIGIBLE: "p27.replacementWhy.requestedTeacher",
  PREVIOUS_MEMBER_EXCLUDED: "p27.replacementWhy.previousMember",
  NO_ELIGIBLE_REPLACEMENT: "p27.replacementWhy.noCandidate",
  INCOMPLETE_COMMITTEE: "p27.replacementWhy.incompleteCommittee",
  REPLACED_MEMBER_NOT_FOUND: "p27.replacementWhy.dataChanged",
  INACTIVE_MEMBER: "p27.replacementWhy.inactiveMember",
  ACTIVE_APPOINTMENT_CONFLICT: "p27.replacementWhy.appointmentConflict",
  COMMITTEE_INVALID: "p27.replacementWhy.committeeInvalid",
  COMMITTEE_MISSING: "p27.replacementWhy.committeeMissing",
  TARGET_NOT_SCHEDULABLE: "p27.replacementWhy.targetNotSchedulable",
  SERVICE_CAPACITY: "p27.replacementWhy.serviceCapacity",
};

export function replacementRuleKey(code: string): TranslationKey {
  if (code.endsWith("_AREA")) {
    return "p27.replacementWhy.roleArea";
  }
  return RULE_KEYS[code] ?? "p27.replacementWhy.other";
}

export function replacementReasons(
  diagnostics: ReplacementDiagnostic[],
  t: Translate,
): string[] {
  const codes = new Set<string>();
  for (const diagnostic of diagnostics) {
    if (diagnostic.blocking_rules.length === 0) {
      codes.add("NO_ELIGIBLE_REPLACEMENT");
    }
    for (const code of diagnostic.blocking_rules) {
      codes.add(code);
    }
  }
  if (codes.size === 0) {
    codes.add("NO_ELIGIBLE_REPLACEMENT");
  }
  return [...codes].map((code) => t(replacementRuleKey(code)));
}
