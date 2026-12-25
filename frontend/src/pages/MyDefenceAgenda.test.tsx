import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes, listRoute } from "../test/api";
import { makeSession, makeUserForRole } from "../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const session = makeSession(
  makeUserForRole("TEACHER", {
    id: "user-teacher",
    email: "teacher@example.com",
    display_name: "Tina Teacher",
    mfa_enabled: true,
    mfa_required: false,
  }),
);

const committeeMembership = {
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
    slot_date: "2027-01-12",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_id: "room-1",
    room_code: "AULA-1",
    room_name: "Aula 1",
  },
  issue: null,
  replacement: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2027-01-05",
  issue_window_open: true,
  version: 1,
  created_at: "2026-12-01T09:00:00Z",
  updated_at: "2026-12-01T09:00:00Z",
};

const upcomingCommittee = {
  id: "appt-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_name: "Ada Student",
  call_id: "call-1",
  call_name: "Ordinary call",
  slot_id: "slot-1",
  slot_date: "2027-01-12",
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

const upcomingSupervision = {
  ...upcomingCommittee,
  id: "appt-2",
  attempt_id: "attempt-2",
  thesis_id: "thesis-2",
  thesis_title: "Secure telemetry",
  student_name: "M. Puig",
  slot_id: "slot-2",
  slot_date: "2027-01-13",
  start_time: "10:30:00",
  end_time: "11:30:00",
  room_id: "room-2",
  room_code: "AULA-2",
  room_name: "Aula 2",
  committee_id: "committee-2",
  role_kind: "SUPERVISION",
  role: "ADVISOR",
};

const pastAppointment = {
  ...upcomingCommittee,
  id: "appt-3",
  attempt_id: "attempt-3",
  thesis_id: "thesis-3",
  thesis_title: "Energy-aware scheduling",
  student_name: "J. Soler",
  slot_id: "slot-3",
  slot_date: "2026-12-18",
  start_time: "11:00:00",
  end_time: "12:00:00",
  room_id: "room-3",
  room_code: "AULA-3",
  room_name: "Aula 3",
  committee_id: "committee-3",
  role: "SECOND_VOCAL",
  is_past: true,
};

const createObjectURL = vi.fn(() => "blob:agenda");
const revokeObjectURL = vi.fn();

function agendaRoutes(
  extra: ReturnType<typeof route>[] = [],
  items = [upcomingCommittee, upcomingSupervision, pastAppointment],
) {
  return appRoutes(session, [
    route("GET", "/api/v1/me/defence-agenda", () =>
      jsonResponse({
        items,
        total: items.length,
        limit: 100,
        offset: 0,
      }),
    ),
    route("GET", "/api/v1/me/committees", () =>
      jsonResponse({
        items: [committeeMembership],
        total: 1,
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
    listRoute("/api/v1/approver/submissions"),
    ...extra,
  ]);
}

describe("my defence Agenda page", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
    createObjectURL.mockClear();
    revokeObjectURL.mockClear();
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: createObjectURL,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      configurable: true,
      value: revokeObjectURL,
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("opens Agenda first, marks past rows, shows roles, and switches to Committee participation", async () => {
    installFetchMock(agendaRoutes());
    const { router } = renderRoute("/my-defence");

    expect(
      await screen.findByRole("heading", {
        name: "Your upcoming and recent duty",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Agenda" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Agenda" })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    expect(
      screen.getByRole("tab", { name: /Committee participation/ }),
    ).toHaveAttribute("aria-selected", "false");
    const primaryNav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(primaryNav).getByRole("link", { name: "Agenda" })).toHaveAttribute(
      "href",
      "/my-defence",
    );

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Secure telemetry")).toBeInTheDocument();
    expect(screen.getByText("President")).toBeInTheDocument();
    expect(screen.getByText("Advisor")).toBeInTheDocument();
    expect(screen.getByText("Second vocal")).toBeInTheDocument();
    expect(
      screen.queryByRole("link", {
        name: "Open thesis for Reliable systems",
      }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", {
        name: "Open dossier for Reliable systems",
      }),
    ).not.toBeInTheDocument();
    expect(document.querySelectorAll(".my-defence-agenda-table a")).toHaveLength(0);

    expect(
      screen.getByRole("heading", {
        name: /Past appointments · last 30 days/,
      }),
    ).toBeInTheDocument();
    const pastRow = screen
      .getByText("Energy-aware scheduling")
      .closest("tr") as HTMLElement;
    expect(pastRow).toHaveClass("is-past");
    expect(within(pastRow).getByText("Past")).toHaveClass("agenda-past-badge");

    fireEvent.click(
      screen.getByRole("tab", { name: /Committee participation/ }),
    );
    expect(
      await screen.findByRole("heading", {
        name: "Active committee memberships",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        name: "Approved availability exclusions",
      }),
    ).toBeInTheDocument();
    expect(screen.queryByText("Your upcoming and recent duty")).not.toBeInTheDocument();
    expect(router.state.location.search).toBe("?tab=committee");
  });

  it("downloads the authenticated .ics export from the Agenda action", async () => {
    const mock = installFetchMock(
      agendaRoutes([
        route("GET", "/api/v1/me/defence-agenda.ics", () =>
          new Response("BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n", {
            status: 200,
            headers: {
              "Content-Type": "text/calendar; charset=utf-8",
              "Content-Disposition": 'attachment; filename="tfe-duty-agenda.ics"',
              ETag: '"agenda-etag"',
            },
          }),
        ),
      ]),
    );
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    renderRoute("/my-defence");
    const button = await screen.findByRole("button", {
      name: "Download calendar (.ics)",
    });
    await userEvent.setup().click(button);
    await waitFor(() => expect(clickSpy).toHaveBeenCalledTimes(1));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:agenda");
    expect(
      mock.mock.calls.some(([input]) =>
        String(input).includes("/api/v1/me/defence-agenda.ics"),
      ),
    ).toBe(true);
  });

  it("shows the empty state when no appointments are in the window", async () => {
    installFetchMock(agendaRoutes([], []));
    renderRoute("/my-defence");
    expect(
      await screen.findByText(
        "No confirmed TFE duty appointments in this window.",
      ),
    ).toBeInTheDocument();
  });

  it("shows an action-specific error when the calendar download fails", async () => {
    installFetchMock(
      agendaRoutes([
        route("GET", "/api/v1/me/defence-agenda.ics", () =>
          jsonResponse(
            {
              type: "urn:tfemngr:problem:internal",
              title: "Internal Server Error",
              status: 500,
              detail: "ICS serializer failed.",
              instance: "/api/v1/me/defence-agenda.ics",
              code: "INTERNAL_ERROR",
              trace_id: "trace-ics",
              errors: [],
            },
            500,
          ),
        ),
      ]),
    );
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    renderRoute("/my-defence");
    await userEvent
      .setup()
      .click(
        await screen.findByRole("button", {
          name: "Download calendar (.ics)",
        }),
      );
    expect(
      await screen.findByText(
        "The calendar could not be downloaded. Try again.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("ICS serializer failed.")).not.toBeInTheDocument();
    expect(createObjectURL).not.toHaveBeenCalled();
    expect(clickSpy).not.toHaveBeenCalled();
  });

  it("shows the Agenda load failure in English instead of raw API detail", async () => {
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/me/defence-agenda", () =>
          jsonResponse(
            {
              type: "urn:tfemngr:problem:internal",
              title: "Internal Server Error",
              status: 500,
              detail: "Agenda query failed.",
              instance: "/api/v1/me/defence-agenda",
              code: "INTERNAL_ERROR",
              trace_id: "trace-agenda",
              errors: [],
            },
            500,
          ),
        ),
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/me/teacher-availability-exclusions"),
      ]),
    );
    renderRoute("/my-defence");
    expect(
      await screen.findByText(
        "Your agenda could not be loaded. Refresh and try again.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("Agenda query failed.")).not.toBeInTheDocument();
  });

  it("uses Catalan Agenda copy and Past marker", async () => {
    const caSession = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-ca",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        locale: "ca",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    window.localStorage.setItem("tfemngr.locale", "ca");
    installFetchMock(
      appRoutes(caSession, [
        route("GET", "/api/v1/me/defence-agenda", () =>
          jsonResponse({
            items: [pastAppointment],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
      ]),
    );
    renderRoute("/my-defence");
    expect(
      await screen.findByRole("button", {
        name: "Descarregar el calendari (.ics)",
      }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("heading", {
        name: /Defenses passades · darrers 30 dies/,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("Passada")).toBeInTheDocument();
  });
});
