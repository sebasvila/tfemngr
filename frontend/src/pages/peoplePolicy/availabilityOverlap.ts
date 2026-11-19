import type { components } from "../../api/schema";

type AvailabilityExclusion =
  components["schemas"]["TeacherAvailabilityExclusionRead"];
type DefenceCall = components["schemas"]["DefenceCallRead"];

export type AvailabilityConflict = "whole_term" | "same_call" | "overlap" | null;

export function findAvailabilityConflict({
  teacherId,
  termId,
  callId,
  availability,
  calls,
}: {
  teacherId: string;
  termId: string;
  callId: string;
  availability: AvailabilityExclusion[];
  calls: DefenceCall[];
}): AvailabilityConflict {
  if (!teacherId || !termId) return null;

  const active = availability.filter(
    (item) =>
      item.status === "ACTIVE" &&
      item.teacher_id === teacherId &&
      item.term_id === termId,
  );
  if (active.length === 0) return null;
  if (!callId) return "whole_term";

  const newCall = calls.find((call) => call.id === callId);
  for (const item of active) {
    if (!item.defence_call_id) return "whole_term";
    if (item.defence_call_id === callId) return "same_call";

    const otherCall = calls.find((call) => call.id === item.defence_call_id);
    if (
      newCall &&
      otherCall &&
      newCall.defence_starts_on <= otherCall.defence_ends_on &&
      otherCall.defence_starts_on <= newCall.defence_ends_on
    ) {
      return "overlap";
    }
  }
  return null;
}
