import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { makeSession, makeThesis, makeUserForRole } from "../test/fixtures";
import { appRoutes } from "../test/api";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const call = {
  id: "call-1",
  term_id: "term-1",
  code: "T1-ORD",
  name: "Ordinary call",
  kind: "ORDINARY",
  submission_deadline: "2026-11-15T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-11-15T23:59:00Z",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-18",
  consecutive_service_limit: null,
  max_simultaneous_defences: null,
  solver_time_limit_seconds: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-01T09:00:00Z",
  updated_at: "2026-10-01T09:00:00Z",
};

const runSummary = {
  id: "run-1",
  call_id: "call-1",
  term_id: "term-1",
  scope: "CALL",
  trigger: "MAIN",
  status: "COMPLETED",
  solver_status: "FEASIBLE",
  policy_version: "scheduling-policy-v1",
  target_count: 1,
  assigned_count: 1,
  created_count: 1,
  changed_count: 0,
  diagnostic_count: 0,
  requested_by_user_id: "user-admin",
  error_code: null,
  error_message: null,
  started_at: "2026-10-02T09:00:00Z",
  completed_at: "2026-10-02T09:01:00Z",
  version: 1,
  created_at: "2026-10-02T09:00:00Z",
  updated_at: "2026-10-02T09:01:00Z",
};

const runDetail = {
  ...runSummary,
  parameters: {},
  diagnostics: [],
  appointments: [],
};

const appointment = {
  id: "appt-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_id: "student-1",
  student_name: "Ada Student",
  committee_id: "committee-1",
  call_id: "call-1",
  slot_id: "slot-1",
  slot_date: "2026-12-02",
  start_time: "09:00:00",
  end_time: "10:00:00",
  room_id: "room-1",
  room_code: "AULA-1",
  room_name: "Aula 1",
  state: "PROVISIONAL",
  source: "SCHEDULING_RUN",
  pinned: false,
  run_id: "run-1",
  confirmed_by_user_id: null,
  confirmed_at: null,
  cancelled_by_user_id: null,
  cancelled_at: null,
  cancel_reason: null,
  superseded_by_id: null,
  version: 1,
  created_at: "2026-10-02T09:00:00Z",
  updated_at: "2026-10-02T09:00:00Z",
};

const committee = {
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
  appointment: {
    id: "appt-1",
    state: "CONFIRMED",
    slot_id: "slot-1",
    slot_date: "2026-12-02",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_id: "room-1",
    room_code: "AULA-1",
    room_name: "Aula 1",
  },
  issue: null,
  replacement: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  issue_window_open: true,
  version: 1,
  created_at: "2026-10-01T09:00:00Z",
  updated_at: "2026-10-01T09:00:00Z",
};

const myAppointment = {
  id: "appt-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_name: "Ada Student",
  call_id: "call-1",
  call_name: "Ordinary call",
  slot_id: "slot-1",
  slot_date: "2026-12-02",
  start_time: "09:00:00",
  end_time: "10:00:00",
  room_id: "room-1",
  room_code: "AULA-1",
  room_name: "Aula 1",
  committee_id: "committee-1",
  state: "CONFIRMED",
  version: 1,
  role_kind: "COMMITTEE",
  role: "PRESIDENT",
  is_past: false,
};

const issueSummary = {
  id: "issue-1",
  committee_id: "committee-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  call_name: "Ordinary call",
  committee_member_id: "member-1",
  teacher_id: "teacher-1",
  teacher_name: "Tina Teacher",
  member_role: "PRESIDENT",
  reason: "I cannot continue serving.",
  status: "OPEN",
  decided_by_user_id: null,
  decided_at: null,
  decision_reason: null,
  replacement_id: null,
  replacement_status: null,
  replacement_mode: null,
  version: 1,
  created_at: "2026-10-05T09:00:00Z",
  updated_at: "2026-10-05T09:00:00Z",
};

const replacementSummary = {
  id: "replacement-1",
  issue_id: "issue-1",
  old_committee_id: "committee-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  call_name: "Ordinary call",
  replaced_teacher_name: "Tina Teacher",
  replaced_member_role: "PRESIDENT",
  new_committee_id: null,
  old_appointment_id: null,
  new_appointment_id: null,
  run_id: null,
  mode: "PRE_SCHEDULING",
  scope: "SINGLE_MEMBER",
  replaced_committee_member_id: "member-1",
  requested_teacher_id: null,
  requested_teacher_name: null,
  status: "PENDING",
  reason: "The president cannot continue.",
  decision_reason: null,
  requested_by_user_id: "user-vicedean",
  completed_by_user_id: null,
  completed_at: null,
  diagnostic_count: 1,
  version: 1,
  created_at: "2026-10-06T09:00:00Z",
  updated_at: "2026-10-06T09:00:00Z",
};

const replacementDetail = {
  ...replacementSummary,
  issue: issueSummary,
  revalidation: {},
  diagnostics: [
    {
      code: "COMMITTEE_REPLACEMENT_INFEASIBLE",
      attempt_id: null,
      thesis_id: "thesis-1",
      message: "No eligible teacher can replace this committee member.",
      blocking_rules: ["NO_ELIGIBLE_REPLACEMENT"],
    },
  ],
  old_committee: null,
  new_committee: null,
};

const orderThesis = makeThesis({
  id: "thesis-1",
  title: "Reliable systems",
  visible_state: "APPROVED_FOR_DEFENCE",
  committee: {
    id: "committee-1",
    status: "ACTIVE",
    created_at: "2026-10-01T09:00:00Z",
    members: [
      {
        member_id: "member-1",
        teacher_id: "teacher-1",
        display_name: "Tina Teacher",
        role: "PRESIDENT",
      },
    ],
  },
  defence: {
    id: "defence-1",
    state: "PROVISIONAL",
    slot_date: "2026-12-02",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_code: "AULA-1",
    room_name: "Aula 1",
    call_code: "T1-ORD",
    call_name: "Ordinary call",
    confirmed_at: null,
  },
});

const orderThesisOverview = {
  id: "thesis-1",
  title: "Reliable systems",
  owner_name: "Terry Teacher",
  owner_short_name: "T. Teacher",
  student_name: "Ada Student",
  student_short_name: "A. Student",
  student_email: "ada@example.com",
  degree_codes: ["GINF"],
  primary_degree_code: "GINF",
  status: "INSCRIBED",
  visible_state: "APPROVED_FOR_DEFENCE",
  progress_visible: true,
  modality: "A",
  your_role: null,
  student_accepted_at: null,
  approver_accepted_at: null,
  supervisors: [],
  committee: { status: "ACTIVE", member_count: 3 },
  defence: {
    id: "defence-1",
    state: "PROVISIONAL",
    slot_date: "2026-12-02",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_code: "AULA-1",
    room_name: "Aula 1",
    call_code: "T1-ORD",
    call_name: "Ordinary call",
    confirmed_at: null,
  },
  registrar_reference: null,
  registrar_confirmed_at: null,
  confidentiality_status: null,
  embargo_months: null,
  updated_at: "2026-11-05T10:00:00Z",
};

function schedulingConsoleRoute(overrides: Record<string, unknown> = {}) {
  return route("GET", "/api/v1/scheduling-console", () =>
    jsonResponse({
      calls: { items: [call], total: 1, limit: 100, offset: 0 },
      rooms: { items: [], total: 0, limit: 100, offset: 0 },
      default_call_id: "call-1",
      runs: { items: [runSummary], total: 1, limit: 50, offset: 0 },
      appointments: {
        items: [appointment],
        total: 1,
        limit: 50,
        offset: 0,
      },
      ...overrides,
    }),
  );
}

function baseRoutes(session: ReturnType<typeof makeSession>, extra: ReturnType<typeof route>[] = []) {
  return appRoutes(session, [...extra, schedulingConsoleRoute()]);
}

describe("P2.7 scheduling and committee screens", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("lets a clerk inspect a run and confirm a provisional appointment", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerk",
        email: "clerk@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    let confirmBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse({ items: [call], total: 1, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/scheduling-runs", () =>
          jsonResponse({ items: [runSummary], total: 1, limit: 50, offset: 0 }),
        ),
        route("GET", "/api/v1/scheduling-runs/run-1", () =>
          jsonResponse(runDetail),
        ),
        route("GET", "/api/v1/defence-calls/call-1/appointments", () =>
          jsonResponse({ items: [appointment], total: 1, limit: 100, offset: 0 }),
        ),
        route("POST", "/api/v1/defence-appointments/appt-1/confirm", async (request) => {
          confirmBody = await request.clone().json();
          return jsonResponse({
            ...appointment,
            state: "CONFIRMED",
            pinned: true,
            confirmed_at: "2026-10-07T09:00:00Z",
            version: 2,
          });
        }),
      ]),
    );

    renderRoute("/scheduling");
    expect(
      await screen.findByRole("heading", {
        name: "Scheduling runs and appointments",
      }),
    ).toBeInTheDocument();
    const reviewRun = await screen.findByRole("button", { name: "Review plan" });
    fireEvent.click(reviewRun);
    expect(await screen.findByText("Plan diagnostics")).toBeInTheDocument();
    expect(
      document.querySelector("#scheduling-run-detail .thesis-facts"),
    ).not.toBeNull();
    const appointmentRow = await screen.findByRole("row", {
      name: /Reliable systems/,
    });
    fireEvent.click(
      within(appointmentRow).getByRole("button", { name: "Confirm" }),
    );
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(confirmBody).toEqual({ version: 1 }));
    expect(
      await screen.findByText("The appointment was confirmed."),
    ).toBeInTheDocument();
    fireEvent.click(
      await screen.findByRole("button", { name: "Close run details" }),
    );
    await waitFor(() =>
      expect(screen.queryByText("Plan diagnostics")).not.toBeInTheDocument(),
    );
    expect(reviewRun).toHaveFocus();
  });

  it("confirms a completed plan only from its reviewed detail", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerk",
        email: "clerk@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    let confirmBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse({ items: [call], total: 1, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/scheduling-runs", () =>
          jsonResponse({ items: [runSummary], total: 1, limit: 50, offset: 0 }),
        ),
        route("GET", "/api/v1/scheduling-runs/run-1", () =>
          jsonResponse({
            ...runDetail,
            appointments: [appointment],
          }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/appointments", () =>
          jsonResponse({ items: [appointment], total: 1, limit: 100, offset: 0 }),
        ),
        route("POST", "/api/v1/scheduling-runs/run-1/confirm", async (request) => {
          confirmBody = await request.clone().json();
          return jsonResponse({ ...runDetail, appointments: [appointment] });
        }),
      ]),
    );

    renderRoute("/scheduling");
    expect(
      await screen.findByRole("heading", {
        name: "Scheduling runs and appointments",
      }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Confirm plan" }),
    ).not.toBeInTheDocument();

    fireEvent.click(
      await screen.findByRole("button", { name: "Review plan" }),
    );
    expect(await screen.findByText("Plan diagnostics")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Review the provisional appointments and diagnostics before confirming this plan.",
      ),
    ).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: "Confirm plan" }),
    );

    const dialog = await screen.findByRole("alertdialog");
    expect(dialog).toHaveTextContent("Confirm this run?");
    fireEvent.click(within(dialog).getByRole("button", { name: "Confirm plan" }));
    await waitFor(() => expect(confirmBody).toEqual({ version: 1 }));
    expect(
      await screen.findByText("The plan was confirmed."),
    ).toBeInTheDocument();
  });

  it("defaults the scheduler to the ordinary call when the additional call comes first", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerk",
        email: "clerk@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    const futureCall = {
      ...call,
      id: "call-future",
      code: "T2-ORD",
      name: "Future ordinary call",
      submission_deadline: "2027-05-15T23:59:00Z",
      defence_starts_on: "2027-06-01",
      defence_ends_on: "2027-06-19",
    };
    const additionalCall = {
      ...call,
      id: "call-add",
      code: "HV-ADD",
      name: "Additional call",
      kind: "ADDITIONAL" as const,
      submission_deadline: "2026-12-15T23:59:00Z",
      defence_starts_on: "2026-12-19",
      defence_ends_on: "2026-12-31",
    };
    installFetchMock(
      baseRoutes(session, [
        schedulingConsoleRoute({
          calls: {
            items: [futureCall, additionalCall, call],
            total: 3,
            limit: 100,
            offset: 0,
          },
        }),
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse({
            items: [futureCall, additionalCall, call],
            total: 3,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/scheduling-runs", () =>
          jsonResponse({ items: [runSummary], total: 1, limit: 50, offset: 0 }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/appointments", () =>
          jsonResponse({ items: [appointment], total: 1, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/scheduling");
    expect(
      await screen.findByRole("heading", {
        name: "Scheduling runs and appointments",
      }),
    ).toBeInTheDocument();
    expect(
      await screen.findByDisplayValue("T1-ORD · Ordinary call"),
    ).toBeInTheDocument();
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(
      screen.queryByText("No scheduling runs have been requested for this call."),
    ).not.toBeInTheDocument();
  });

  it("denies the scheduling page to a coordinator", async () => {
    const session = makeSession(
      makeUserForRole("DEGREE_COORDINATOR", {
        id: "user-coordinator",
        email: "coordinator@example.com",
        display_name: "Coordinator",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    installFetchMock(baseRoutes(session));
    renderRoute("/scheduling");
    expect(
      await screen.findByRole("heading", {
        name: "Not available for this account",
      }),
    ).toBeInTheDocument();
  });

  it("lets a teacher file a self-scoped committee issue", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    let issueBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({
            items: [
              committee,
              {
                ...committee,
                committee_id: "committee-2",
                thesis_id: "thesis-2",
                thesis_title:
                  "A very long thesis title that must truncate inside the committee participation table",
                member_id: "member-2",
                role: "FIRST_VOCAL",
                issue_window_open: false,
              },
              {
                ...committee,
                committee_id: "committee-superseded",
                thesis_id: "thesis-superseded",
                thesis_title: "Superseded thesis",
                committee_status: "SUPERSEDED",
                member_id: "member-3",
              },
              {
                ...committee,
                committee_id: "committee-past",
                thesis_id: "thesis-past",
                thesis_title: "Past thesis",
                member_id: "member-4",
                is_past: true,
              },
              {
                ...committee,
                committee_id: "committee-student",
                thesis_id: "thesis-student",
                thesis_title: "My own student thesis",
                member_id: null,
                role: null,
              },
            ],
            total: 5,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse({
            items: [
              {
                id: "availability-1",
                term_code: "T1",
                defence_call_code: null,
                reason_category: "LEAVE",
                capacity_factor: "0.00",
                private_note: "Medical leave.",
              },
            ],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/me/defence-agenda", () =>
          jsonResponse({
            items: [myAppointment],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("POST", "/api/v1/committees/committee-1/issues", async (request) => {
          issueBody = await request.clone().json();
          return jsonResponse(
            {
              id: "issue-2",
              committee_id: "committee-1",
              committee_member_id: "member-1",
              teacher_id: "teacher-1",
              created_by_user_id: "user-teacher",
              reason: "I cannot continue serving.",
              status: "OPEN",
              version: 1,
              created_at: "2026-10-07T09:00:00Z",
              updated_at: "2026-10-07T09:00:00Z",
            },
            201,
          );
        }),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    const committeeHeading = await screen.findByRole("heading", {
      name: "Active committee memberships",
    });
    const availabilityHeading = await screen.findByRole("heading", {
      name: "Approved availability exclusions",
    });
    const availabilityLine = availabilityHeading.closest(".title-with-count");
    expect(availabilityLine).not.toBeNull();
    expect(within(availabilityLine as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    expect(
      committeeHeading.compareDocumentPosition(availabilityHeading) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(await screen.findByText("Medical leave.")).toBeInTheDocument();
    expect((await screen.findAllByText("2 Dec 2026")).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/09:00 – 10:00/).length).toBeGreaterThan(0);
    expect(
      screen.getByRole("columnheader", { name: "Issue" }),
    ).toBeInTheDocument();
    const table = document.querySelector(
      ".my-defence-committees-table",
    ) as HTMLElement;
    expect(table).not.toBeNull();
    expect(
      within(table).getByRole("columnheader", { name: "Committee" }),
    ).toBeInTheDocument();
    expect(within(table).getAllByText("Appointed").length).toBeGreaterThan(0);
    expect(within(table).getAllByTitle("Marta Puig").length).toBeGreaterThan(0);
    expect(within(table).getAllByTitle("Jordi Serra").length).toBeGreaterThan(0);
    expect(within(table).queryByText("3 members")).not.toBeInTheDocument();
    const title = within(table).getByText("Reliable systems");
    expect(title).toHaveClass("overview-title");
    expect(title).toHaveAttribute("title", "Reliable systems");
    const longTitle = within(table).getByText(
      "A very long thesis title that must truncate inside the committee participation table",
    );
    expect(longTitle).toHaveClass("overview-title");
    expect(longTitle).toHaveAttribute(
      "title",
      "A very long thesis title that must truncate inside the committee participation table",
    );
    const students = within(table).getAllByText("A. Student");
    expect(students.length).toBeGreaterThan(0);
    for (const student of students) {
      expect(student.tagName).toBe("SPAN");
      expect(student).toHaveClass("overview-cell-text");
    }
    const dossierLink = within(table).getByRole("link", {
      name: "Open dossier for Reliable systems",
    });
    expect(dossierLink).toHaveAttribute(
      "href",
      "/my-defence/dossier/attempt-1?from=committee",
    );
    expect(dossierLink).toHaveClass("icon-action");
    expect(dossierLink).toHaveAttribute("title", "Open dossier");
    expect(dossierLink.querySelector('svg[data-icon="dossier"]')).not.toBeNull();
    expect(screen.getByText("Closes 17 Nov 2026")).toBeInTheDocument();
    const thesisLink = screen.getByRole("link", {
      name: "Open thesis for Reliable systems",
    });
    expect(thesisLink).toHaveAttribute("href", "/theses/thesis-1?from=committee");
    expect(thesisLink).toHaveAttribute("title", "Open thesis");
    expect(thesisLink.querySelector('svg[data-icon="thesis"]')).not.toBeNull();
    expect(screen.queryByText("Closed on 17 Nov 2026")).not.toBeInTheDocument();
    expect(screen.queryByText("Superseded thesis")).not.toBeInTheDocument();
    expect(screen.queryByText("Past thesis")).not.toBeInTheDocument();
    expect(screen.queryByText("My own student thesis")).not.toBeInTheDocument();
    const primaryNav = screen.getByRole("navigation", { name: "Primary" });
    const agendaLink = within(primaryNav).getByRole("link", {
      name: "Agenda",
    });
    expect(agendaLink).toHaveAttribute("href", "/my-defence");
    expect(
      within(screen.getByRole("tab", { name: /Committee participation/ })).getByText("2"),
    ).toHaveClass("count-chip");
    const reportButtons = screen.getAllByRole("button", {
      name: /^Report issue:/,
    });
    expect(reportButtons).toHaveLength(1);
    expect(reportButtons[0].closest("td")).toHaveAttribute(
      "data-label",
      "Issue",
    );
    expect(
      screen.getByText(/The issue window is closed/).closest("td"),
    ).toHaveAttribute("data-label", "Issue");
    fireEvent.click(reportButtons[0]);
    const dialog = await screen.findByRole("dialog");
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "I cannot continue serving." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Report issue" }));
    await waitFor(() =>
      expect(issueBody).toEqual({ reason: "I cannot continue serving." }),
    );
    expect(
      await screen.findByText("The issue was filed."),
    ).toBeInTheDocument();
  });

  it("uses Catalan Informar incidència copy on committee participation", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        locale: "ca",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({
            items: [committee],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    const button = await screen.findByRole("button", {
      name: /^Informar incidència:/,
    });
    expect(button).toHaveTextContent("Informar incidència");
    fireEvent.click(button);
    const dialog = await screen.findByRole("dialog");
    expect(
      within(dialog).getByRole("heading", {
        name: "Informar incidència sobre la vostra participació",
      }),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Informar incidència" }),
    ).toBeInTheDocument();
  });

  it("shows replacement pending and hides the issue action", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    const pendingCommittee = {
      ...committee,
      issue: {
        id: "issue-1",
        status: "REPLACEMENT_PENDING",
        reason: "I cannot continue serving.",
        decision_reason: null,
        created_at: "2026-10-05T09:00:00Z",
      },
      replacement: {
        id: "replacement-1",
        status: "PENDING",
        mode: "PRE_SCHEDULING",
        scope: "SINGLE_MEMBER",
        old_committee_id: "committee-1",
        new_committee_id: null,
        old_appointment_id: null,
        new_appointment_id: null,
        created_at: "2026-10-06T09:00:00Z",
        completed_at: null,
      },
    };
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({
            items: [pendingCommittee],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    expect(
      await screen.findByText("Replacement pending"),
    ).toBeInTheDocument();
    expect(screen.getByText("Replacement pending").closest("td")).toHaveAttribute(
      "data-label",
      "Issue",
    );
    expect(
      screen.getByText("The Registrar's Office is resolving the replacement."),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Committee replacement: Pending"),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /^Report issue:/ }),
    ).not.toBeInTheDocument();
  });

  it("lets a new member file an issue despite committee replacement history", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    const replacementCommittee = {
      ...committee,
      issue: null,
      replacement: {
        id: "replacement-1",
        status: "COMPLETED",
        mode: "POST_SCHEDULING_FIXED",
        scope: "SINGLE_MEMBER",
        old_committee_id: "committee-1",
        new_committee_id: "committee-2",
        old_appointment_id: "appt-1",
        new_appointment_id: "appt-2",
        created_at: "2026-10-06T09:00:00Z",
        completed_at: "2026-10-06T10:00:00Z",
      },
    };
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({
            items: [replacementCommittee],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    expect(
      await screen.findByRole("button", { name: /^Report issue:/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Committee replacement: Completed"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Committee replacement: Completed").closest("td"),
    ).toHaveAttribute("data-label", "Committee");
    expect(
      screen.queryByRole("heading", {
        name: "Approved availability exclusions",
      }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Availability")).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Current approved exclusions/),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText("No current approved exclusions."),
    ).not.toBeInTheDocument();
  });

  it("shows multiple approved availability exclusions with their count", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse({
            items: [
              {
                id: "availability-1",
                term_code: "T1",
                defence_call_code: null,
                reason_category: "LEAVE",
                capacity_factor: "0.00",
                private_note: "Medical leave.",
              },
              {
                id: "availability-2",
                term_code: "T1",
                defence_call_code: "HV-ORD",
                reason_category: "REDUCED_LOAD",
                capacity_factor: "0.50",
                private_note: null,
              },
            ],
            total: 2,
            limit: 100,
            offset: 0,
          }),
        ),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    const availabilityHeading = await screen.findByRole("heading", {
      name: "Approved availability exclusions",
    });
    const availabilityLine = availabilityHeading.closest(
      ".title-with-count",
    ) as HTMLElement;
    expect(within(availabilityLine).getByText("2")).toHaveClass("count-chip");
    expect(screen.getByText("Whole term")).toBeInTheDocument();
    expect(screen.getByText("HV-ORD")).toBeInTheDocument();
    expect(screen.getByText("Leave")).toBeInTheDocument();
    expect(screen.getByText("Reduced load")).toBeInTheDocument();
    expect(screen.getByText("0%")).toBeInTheDocument();
    expect(screen.getByText("50%")).toBeInTheDocument();
    expect(screen.getByText("Medical leave.")).toBeInTheDocument();
  });

  it("shows availability load failures without rendering an empty panel", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({
            items: [committee],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse(
            {
              type: "urn:tfemngr:problem:internal",
              title: "Internal Server Error",
              status: 500,
              detail: "Availability lookup failed.",
              instance: "/api/v1/me/teacher-availability-exclusions",
              code: "INTERNAL_ERROR",
              trace_id: "trace-availability",
              errors: [],
            },
            500,
          ),
        ),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    expect(
      await screen.findByText(
        "Your availability exclusions could not be loaded.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", {
        name: "Approved availability exclusions",
      }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Availability")).not.toBeInTheDocument();
    expect(
      screen.queryByText("No current approved exclusions."),
    ).not.toBeInTheDocument();
  });

  it("hides availability exclusions from non-teaching staff", async () => {
    const session = makeSession(
      makeUserForRole("SUPERUSER", {
        id: "user-superuser",
        email: "superuser@example.com",
        display_name: "Super User",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    let availabilityRequested = false;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () => {
          availabilityRequested = true;
          return jsonResponse({
            items: [
              {
                id: "availability-1",
                term_code: "T1",
                defence_call_code: null,
                reason_category: "LEAVE",
                capacity_factor: "0.00",
                private_note: "Medical leave.",
              },
            ],
            total: 1,
            limit: 100,
            offset: 0,
          });
        }),
      ]),
    );
    renderRoute("/my-defence?tab=committee");
    expect(
      await screen.findByRole("heading", {
        name: "Active committee memberships",
      }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", {
        name: "Approved availability exclusions",
      }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Availability")).not.toBeInTheDocument();
    expect(availabilityRequested).toBe(false);
  });

  it("does not expose my-defence to students", async () => {
    const session = makeSession(
      makeUserForRole("STUDENT", {
        id: "user-student",
        email: "student@example.com",
        display_name: "Ada Student",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(baseRoutes(session));

    renderRoute("/my-defence?tab=committee");

    expect(
      await screen.findByRole("heading", {
        name: "Not available for this account",
      }),
    ).toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(
      within(nav).queryByRole("link", { name: "Agenda" }),
    ).not.toBeInTheDocument();
  });

  it("lets a vice-dean accept an issue and execute the replacement", async () => {
    const session = makeSession(
      makeUserForRole("VICEDEAN", {
        id: "user-vicedean",
        email: "vicedean@example.com",
        display_name: "Vice Dean",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    let acceptBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-issues", () =>
          jsonResponse({ items: [issueSummary], total: 1, limit: 100, offset: 0 }),
        ),
        route(
          "POST",
          "/api/v1/committee-issues/issue-1/accept",
          async (request) => {
            acceptBody = await request.clone().json();
            return jsonResponse({
              issue: { ...issueSummary, status: "RESOLVED", version: 2 },
              replacement: {
                ...replacementSummary,
                status: "COMPLETED",
                completed_at: "2026-10-06T10:00:00Z",
                version: 2,
              },
            });
          },
        ),
      ]),
    );
    renderRoute("/committee-review");
    expect(
      await screen.findByText("Reliable systems"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Open thesis for Reliable systems" }),
    ).toHaveAttribute("href", "/theses/thesis-1?from=committee-review");
    fireEvent.click(screen.getByRole("button", { name: "Accept" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Accept" }));
    await waitFor(() => expect(acceptBody).toEqual({ version: 1 }));
    expect(
      await screen.findByText("Issue accepted; replacement completed."),
    ).toBeInTheDocument();
  });

  it("lets a vice-dean dismiss an issue with an optional reason", async () => {
    const session = makeSession(
      makeUserForRole("VICEDEAN", {
        id: "user-vicedean",
        email: "vicedean@example.com",
        display_name: "Vice Dean",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    let dismissBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-issues", () =>
          jsonResponse({ items: [issueSummary], total: 1, limit: 100, offset: 0 }),
        ),
        route(
          "POST",
          "/api/v1/committee-issues/issue-1/dismiss",
          async (request) => {
            dismissBody = await request.clone().json();
            return jsonResponse({
              ...issueSummary,
              status: "DISMISSED",
              decision_reason: "Not a committee matter.",
              version: 2,
            });
          },
        ),
      ]),
    );
    renderRoute("/committee-review");
    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "Not a committee matter." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Dismiss" }));
    await waitFor(() =>
      expect(dismissBody).toEqual({
        version: 1,
        reason: "Not a committee matter.",
      }),
    );
    expect(
      await screen.findByText(
        "Issue dismissed; the teacher was notified.",
      ),
    ).toBeInTheDocument();
  });

  it("lets a clerk retry a pending replacement", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerkadmin",
        email: "clerkadmin@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    let retryBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-replacements", () =>
          jsonResponse({
            items: [replacementSummary],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/committee-replacements/replacement-1", () =>
          jsonResponse(replacementDetail),
        ),
        route(
          "POST",
          "/api/v1/committee-replacements/replacement-1/retry",
          async (request) => {
            retryBody = await request.clone().json();
            return jsonResponse({
              ...replacementSummary,
              status: "COMPLETED",
              completed_at: "2026-10-06T10:00:00Z",
              version: 2,
            });
          },
        ),
      ]),
    );
    renderRoute("/committee-replacements");
    expect(
      await screen.findByText("Reliable systems"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Open thesis for Reliable systems" }),
    ).toHaveAttribute(
      "href",
      "/theses/thesis-1?from=committee-replacements",
    );
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    const dialog = await screen.findByRole("dialog");
    await within(dialog).findByText("The president cannot continue.");
    fireEvent.click(within(dialog).getByRole("button", { name: "Retry" }));
    await waitFor(() => expect(retryBody).toEqual({ version: 1 }));
    expect(
      await screen.findByText(
        "Replacement completed; the affected people were notified.",
      ),
    ).toBeInTheDocument();
  });

  it("orders a replacement from the clerk queue", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerkadmin",
        email: "clerkadmin@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-replacements", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/tfe-overview/theses", () =>
          jsonResponse({
            items: [orderThesisOverview],
            total: 1,
            limit: 500,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(orderThesis),
        ),
        route(
          "GET",
          "/api/v1/committees/committee-1/replacement-candidates",
          () => jsonResponse({ items: [], total: 0 }),
        ),
      ]),
    );
    renderRoute("/committee-replacements");
    const orderButton = await screen.findByRole("button", {
      name: "Order replacement",
    });
    fireEvent.click(orderButton);
    const picker = await screen.findByRole("dialog");
    expect(
      await within(picker).findByText("Reliable systems"),
    ).toBeInTheDocument();
    fireEvent.click(within(picker).getByRole("button", { name: "Continue" }));
    expect(within(picker).getByRole("alert")).toHaveTextContent(
      "Select a thesis to continue.",
    );
    fireEvent.click(
      within(picker).getByRole("radio", { name: /Reliable systems/ }),
    );
    fireEvent.click(within(picker).getByRole("button", { name: "Continue" }));
    expect(
      await screen.findByRole("heading", { name: "Exceptional replacement" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to committee replacements" }),
    ).toHaveAttribute("href", "/committee-replacements");
  });

  it("explains why a retry remains pending", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerkadmin",
        email: "clerkadmin@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-replacements", () =>
          jsonResponse({
            items: [replacementSummary],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/committee-replacements/replacement-1", () =>
          jsonResponse(replacementDetail),
        ),
        route(
          "POST",
          "/api/v1/committee-replacements/replacement-1/retry",
          () =>
            jsonResponse({
              ...replacementSummary,
              status: "PENDING",
              version: 2,
              diagnostics: [
                {
                  code: "COMMITTEE_REPLACEMENT_INFEASIBLE",
                  attempt_id: null,
                  thesis_id: "thesis-1",
                  message: "No eligible teacher can replace this committee member.",
                  blocking_rules: [
                    "MAIN_AREA_COVERAGE",
                    "TEACHER_UNAVAILABLE",
                  ],
                },
              ],
            }),
        ),
      ]),
    );
    renderRoute("/committee-replacements");
    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    const dialog = await screen.findByRole("dialog");
    await within(dialog).findByText("The president cannot continue.");
    fireEvent.click(within(dialog).getByRole("button", { name: "Retry" }));
    expect(
      await screen.findByText("Replacement not completed yet"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "The remaining committee would no longer cover the thesis’s main area.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText("The teacher is unavailable for this call or term."),
    ).toBeInTheDocument();
    expect(screen.getByText("Technical details")).toBeInTheDocument();
    expect(
      screen.queryByText("Still pending; no valid replacement was found."),
    ).not.toBeInTheDocument();
  });

  it("explains a pending issue acceptance to the vice-dean", async () => {
    const session = makeSession(
      makeUserForRole("VICEDEAN", {
        id: "user-vicedean",
        email: "vicedean@example.com",
        display_name: "Vice Dean",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-issues", () =>
          jsonResponse({ items: [issueSummary], total: 1, limit: 100, offset: 0 }),
        ),
        route(
          "POST",
          "/api/v1/committee-issues/issue-1/accept",
          () =>
            jsonResponse({
              issue: {
                ...issueSummary,
                status: "REPLACEMENT_PENDING",
                version: 2,
              },
              replacement: {
                ...replacementSummary,
                status: "PENDING",
                version: 2,
                diagnostics: [
                  {
                    code: "COMMITTEE_REPLACEMENT_INFEASIBLE",
                    attempt_id: null,
                    thesis_id: "thesis-1",
                    message:
                      "No eligible teacher can replace this committee member.",
                    blocking_rules: ["NO_ELIGIBLE_REPLACEMENT"],
                  },
                ],
              },
            }),
        ),
      ]),
    );
    renderRoute("/committee-review");
    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Accept" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Accept" }));
    expect(
      await screen.findByText("Replacement not completed yet"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Clerk administration will review the blocking rules and retry or reject the replacement. You do not need to act.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Retry" }),
    ).not.toBeInTheDocument();
  });

  it("lets a clerk reject a pending replacement", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerkadmin",
        email: "clerkadmin@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    let rejectBody: unknown = null;
    installFetchMock(
      baseRoutes(session, [
        route("GET", "/api/v1/committee-replacements", () =>
          jsonResponse({
            items: [replacementSummary],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/committee-replacements/replacement-1", () =>
          jsonResponse(replacementDetail),
        ),
        route(
          "POST",
          "/api/v1/committee-replacements/replacement-1/reject",
          async (request) => {
            rejectBody = await request.clone().json();
            return jsonResponse({
              ...replacementSummary,
              status: "REJECTED",
              decision_reason: "No reconciliation is possible.",
              version: 2,
            });
          },
        ),
      ]),
    );
    renderRoute("/committee-replacements");
    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Reject" }));
    const dialog = await screen.findByRole("dialog");
    const note = await within(dialog).findByRole("textbox");
    fireEvent.change(note, {
      target: { value: "No reconciliation is possible." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Reject" }));
    await waitFor(() =>
      expect(rejectBody).toEqual({
        version: 1,
        reason: "No reconciliation is possible.",
      }),
    );
    expect(
      await screen.findByText("Replacement rejected."),
    ).toBeInTheDocument();
  });

  it.each([
    ["CLERK_ADMIN", "/committee-review"],
    ["VICEDEAN", "/committee-replacements"],
    ["TEACHER", "/committee-replacements"],
    ["CLERK_PLAIN", "/committee-replacements"],
  ] as const)("forbids %s from %s", async (role, path) => {
    const user = makeUserForRole(role, {
      id: `user-${role.toLowerCase()}`,
      email: `${role.toLowerCase()}@example.com`,
      display_name: role,
      mfa_enabled: true,
      mfa_required: role !== "TEACHER",
    });
    installFetchMock(baseRoutes(makeSession(user)));
    renderRoute(path);
    expect(
      await screen.findByText("Not available for this account"),
    ).toBeInTheDocument();
  });

  it("forbids a teacher from the committee review queue", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(baseRoutes(session));
    renderRoute("/committee-review");
    expect(await screen.findByText("Not available for this account")).toBeInTheDocument();
  });
  it("filters and pages the defence schedule on the server", async () => {
    const session = makeSession(
      makeUserForRole("CLERK_ADMIN", {
        id: "user-clerk",
        email: "clerk@example.com",
        display_name: "Clerk Admin",
        mfa_enabled: true,
        mfa_required: true,
      }),
    );
    const room = {
      id: "room-1",
      code: "AULA-1",
      name: "Aula 1",
      concurrent_defences: 1,
      status: "ACTIVE",
      version: 1,
      created_at: "2026-10-01T09:00:00Z",
      updated_at: "2026-10-01T09:00:00Z",
    };
    const appointmentCalls: URLSearchParams[] = [];
    installFetchMock(
      baseRoutes(session, [
        schedulingConsoleRoute({
          rooms: { items: [room], total: 1, limit: 100, offset: 0 },
          appointments: {
            items: [appointment],
            total: 101,
            limit: 50,
            offset: 0,
          },
        }),
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse({ items: [call], total: 1, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/rooms", () =>
          jsonResponse({ items: [room], total: 1, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/scheduling-runs", () =>
          jsonResponse({ items: [runSummary], total: 1, limit: 50, offset: 0 }),
        ),
        route(
          "GET",
          "/api/v1/defence-calls/call-1/appointments",
          (request) => {
            const params = new URL(request.url).searchParams;
            appointmentCalls.push(params);
            const offset = Number(params.get("offset") ?? 0);
            return jsonResponse({
              items:
                offset === 0
                  ? [appointment]
                  : [
                      {
                        ...appointment,
                        id: "appt-2",
                        thesis_id: "thesis-2",
                        thesis_title: "Second thesis",
                        student_name: "Bea Student",
                      },
                    ],
              total: 101,
              limit: 50,
              offset,
            });
          },
        ),
      ]),
    );
    renderRoute("/scheduling");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(await screen.findByText("1–50 of 101")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("State"), {
      target: { value: "PROVISIONAL" },
    });
    fireEvent.change(screen.getByLabelText("Defence date"), {
      target: { value: "2026-12-02" },
    });
    fireEvent.change(screen.getByLabelText("Room"), {
      target: { value: "room-1" },
    });
    await waitFor(() => {
      const last = appointmentCalls.at(-1);
      expect(last?.get("state")).toBe("PROVISIONAL");
      expect(last?.get("slot_date")).toBe("2026-12-02");
      expect(last?.get("room_id")).toBe("room-1");
      expect(last?.get("offset")).toBe("0");
    });
    expect(await screen.findByText("1–50 of 101")).toBeInTheDocument();
    const nextButtons = screen.getAllByRole("button", { name: "Next" });
    fireEvent.click(nextButtons[nextButtons.length - 1]);
    await waitFor(() =>
      expect(appointmentCalls.at(-1)?.get("offset")).toBe("50"),
    );
    expect(await screen.findByText("Second thesis")).toBeInTheDocument();
  });

});
