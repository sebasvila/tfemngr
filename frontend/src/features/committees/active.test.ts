import { describe, expect, it } from "vitest";

import type { MyCommittee } from "./active";
import { activeCommitteeMemberships } from "./active";

function committee(overrides: Partial<MyCommittee>): MyCommittee {
  return {
    committee_id: "committee-1",
    call_id: "call-1",
    term_id: "term-1",
    attempt_id: "attempt-1",
    thesis_id: "thesis-1",
    thesis_title: "Reliable systems",
    modality: "A",
    student_id: "student-1",
    student_name: "A. Student",
    student_full_name: "Ada Student",
    call_name: "Ordinary call",
    role: "PRESIDENT",
    member_id: "member-1",
    committee_status: "ACTIVE",
    member_count: 3,
    other_members: [
      {
        teacher_id: "teacher-2",
        role: "FIRST_VOCAL",
        short_name: "M. Puig",
        full_name: "Marta Puig",
      },
      {
        teacher_id: "teacher-3",
        role: "SECOND_VOCAL",
        short_name: "J. Serra",
        full_name: "Jordi Serra",
      },
    ],
    is_past: false,
    appointment: null,
    issue: null,
    replacement: null,
    issue_cutoff_weeks: 2,
    issue_cutoff_date: "2026-11-17",
    issue_window_open: true,
    version: 1,
    created_at: "2026-10-01T09:00:00Z",
    updated_at: "2026-10-01T09:00:00Z",
    ...overrides,
  };
}

describe("activeCommitteeMemberships", () => {
  it("keeps active memberships and drops student, superseded, and past rows", () => {
    const items = activeCommitteeMemberships([
      committee({ committee_id: "keep" }),
      committee({
        committee_id: "student",
        member_id: null,
        role: null,
      }),
      committee({
        committee_id: "superseded",
        committee_status: "SUPERSEDED",
      }),
      committee({ committee_id: "past", is_past: true }),
    ]);

    expect(items.map((item) => item.committee_id)).toEqual(["keep"]);
  });

  it("orders scheduled services first and leaves unscheduled rows last", () => {
    const items = activeCommitteeMemberships([
      committee({
        committee_id: "unscheduled",
        appointment: null,
      }),
      committee({
        committee_id: "later",
        appointment: {
          id: "appointment-2",
          state: "CONFIRMED",
          slot_id: "slot-2",
          slot_date: "2027-01-12",
          start_time: "10:00:00",
          end_time: "11:00:00",
          room_id: "room-2",
          room_code: "HV-R2",
          room_name: "HV-R2",
        },
      }),
      committee({
        committee_id: "sooner",
        appointment: {
          id: "appointment-1",
          state: "CONFIRMED",
          slot_id: "slot-1",
          slot_date: "2026-12-21",
          start_time: "09:00:00",
          end_time: "10:00:00",
          room_id: "room-1",
          room_code: "HV-R1",
          room_name: "HV-R1",
        },
      }),
    ]);

    expect(items.map((item) => item.committee_id)).toEqual([
      "sooner",
      "later",
      "unscheduled",
    ]);
  });
});
