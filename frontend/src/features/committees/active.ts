import type { components } from "../../api/schema";

export type MyCommittee = components["schemas"]["MyCommitteeRead"];

/** Query key shared by the rail counter and the committee participation page. */
export function myCommitteesQueryKey(userId: string | undefined) {
  return ["my-defence", userId, "committees"] as const;
}

/**
 * Active memberships where the caller actually serves on the committee.
 * Student committees and supervised theses are excluded by `member_id`, and
 * past or non-active committees are filtered out.
 */
export function activeCommitteeMemberships(
  items: MyCommittee[],
): MyCommittee[] {
  return items
    .filter(
      (item) =>
        item.member_id !== null &&
        item.committee_status === "ACTIVE" &&
        !item.is_past,
    )
    .sort((left, right) => {
      const leftDate = left.appointment?.slot_date ?? "9999-12-31";
      const rightDate = right.appointment?.slot_date ?? "9999-12-31";
      if (leftDate !== rightDate) return leftDate.localeCompare(rightDate);
      return left.thesis_title.localeCompare(right.thesis_title);
    });
}
