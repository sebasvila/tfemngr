import type { components } from "../../api/schema";
import type { TranslationKey } from "../../i18n/resources";

export type TopicRequestAccessStatus =
  components["schemas"]["TopicRequestAccessStatus"];
export type TeacherAvailabilityReason =
  components["schemas"]["TeacherAvailabilityReason"];

export const ACCESS_OPTIONS: Array<{
  value: TopicRequestAccessStatus;
  key: TranslationKey;
}> = [
  { value: "ALLOWED", key: "people.policy.topicRequest.allowed" },
  { value: "BLOCKED", key: "people.policy.topicRequest.blocked" },
];

export function accessKey(status: TopicRequestAccessStatus): TranslationKey {
  return (
    ACCESS_OPTIONS.find((option) => option.value === status)?.key ??
    "people.policy.topicRequest.blocked"
  );
}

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
