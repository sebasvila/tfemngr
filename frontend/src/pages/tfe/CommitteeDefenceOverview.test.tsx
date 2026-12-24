import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../../test/api";
import { makeSession, makeUser } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";

function sessionFor(roles: string[]) {
  return makeSession(
    makeUser({
      id: "user-committee-defence",
      person_id: "person-committee-defence",
      login_id: "committee-defence",
      first_name: "Vera",
      last_name: "Dean",
      display_name: "Vera Dean",
      email: "vera.dean@example.com",
      roles: roles as never,
    }),
  );
}

const committee = {
  id: "committee-1",
  status: "ACTIVE",
  created_at: "2026-12-05T10:00:00Z",
  reused_from_committee_id: null,
  superseded_by_id: null,
  members: [
    {
      role: "PRESIDENT",
      teacher_id: "teacher-1",
      display_name: "Anna Ferrer",
      short_name: "A. Ferrer",
    },
    {
      role: "FIRST_VOCAL",
      teacher_id: "teacher-2",
      display_name: "Marta Puig",
      short_name: "M. Puig",
    },
    {
      role: "SECOND_VOCAL",
      teacher_id: "teacher-3",
      display_name: "Jordi Serra",
      short_name: "J. Serra",
    },
  ],
};

const appointment = {
  id: "appointment-1",
  state: "CONFIRMED",
  source: "SCHEDULING_RUN",
  slot_date: "2027-01-21",
  start_time: "09:00:00",
  end_time: "10:00:00",
  room_code: "HV-R1",
  room_name: "Room 1",
  call_code: "HV-ORD",
  call_name: "Ordinary call",
  confirmed_at: "2027-01-15T10:00:00Z",
  cancelled_at: null,
  cancel_reason: null,
  superseded_by_id: null,
  created_at: "2027-01-08T10:00:00Z",
};

const row = {
  thesis_id: "thesis-1",
  title: "Reliable systems in industrial environments",
  visible_state: "APPROVED_FOR_DEFENCE",
  student_name: "Ada Student",
  student_short_name: "A. Student",
  degree_id: "degree-1",
  primary_degree_code: "GINF",
  call_id: "call-1",
  call_kind: "ORDINARY",
  term_code: "T1",
  term_name: "First term",
  academic_year_code: "2026-2027",
  committee,
  appointment,
};

const overview = {
  items: [row],
  total: 1,
  limit: 500,
  offset: 0,
  summary: {
    enrolled: 1,
    committee_assigned: 1,
    defence_scheduled: 1,
    needs_attention: 0,
  },
  degrees: [{ degree_id: "degree-1", code: "GINF" }],
  calls: [
    {
      call_id: "call-1",
      call_kind: "ORDINARY",
      term_code: "T1",
      term_name: "First term",
      academic_year_code: "2026-2027",
    },
  ],
};

const history = {
  thesis_id: "thesis-1",
  title: row.title,
  student_name: row.student_name,
  student_short_name: row.student_short_name,
  degree_id: row.degree_id,
  primary_degree_code: row.primary_degree_code,
  call_id: row.call_id,
  call_kind: row.call_kind,
  term_code: row.term_code,
  term_name: row.term_name,
  academic_year_code: row.academic_year_code,
  committees: [
    committee,
    {
      ...committee,
      id: "committee-0",
      status: "SUPERSEDED",
      superseded_by_id: "committee-1",
      members: [
        committee.members[0],
        {
          role: "FIRST_VOCAL",
          teacher_id: "teacher-4",
          display_name: "Núria Costa",
          short_name: "N. Costa",
        },
        committee.members[2],
      ],
    },
  ],
  replacements: [
    {
      id: "replacement-1",
      created_at: "2026-12-12T10:00:00Z",
      status: "COMPLETED",
      mode: "PRE_SCHEDULING",
      scope: "SINGLE_MEMBER",
      old_committee_id: "committee-0",
      new_committee_id: "committee-1",
      replaced_member_role: "FIRST_VOCAL",
      replaced_member_name: "Marta Puig",
      requested_teacher_name: "Núria Costa",
      reason: "Documented committee issue.",
    },
  ],
  appointments: [
    appointment,
    {
      ...appointment,
      id: "appointment-0",
      state: "PROVISIONAL",
      slot_date: "2027-01-20",
      start_time: "12:00:00",
      end_time: "13:00:00",
      room_code: "HV-R2",
      superseded_by_id: "appointment-1",
      created_at: "2027-01-02T10:00:00Z",
      confirmed_at: null,
    },
  ],
};

describe("committee and defence overview", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows enrolled theses, committees, appointments, and the history drawer", async () => {
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        route("GET", "/api/v1/tfe-overview/committee-defence", () =>
          jsonResponse(overview),
        ),
        route(
          "GET",
          "/api/v1/tfe-overview/committee-defence/thesis-1/history",
          () => jsonResponse(history),
        ),
      ]),
    );

    renderRoute("/committee-defence");

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Committee and defence overview",
      }),
    ).toBeInTheDocument();
    const panel = await screen.findByRole("region", {
      name: "Committee and defence",
    });
    expect(within(panel).getByText("Committee and defence")).toHaveAttribute(
      "id",
      "committee-defence-title",
    );
    expect(within(panel).queryByText("Oversight")).not.toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByText("Oversight")).toBeInTheDocument();
    const table = await screen.findByRole("table");
    expect(
      within(table).getByText("Reliable systems in industrial environments"),
    ).toBeInTheDocument();
    expect(within(table).getByText("A. Student")).toBeInTheDocument();
    expect(within(table).getByText("Ord. (T1)")).toBeInTheDocument();
    expect(within(table).getByText("A. Ferrer")).toBeInTheDocument();
    expect(within(table).getByText("M. Puig")).toBeInTheDocument();
    expect(within(table).getByText("J. Serra")).toBeInTheDocument();
    expect(within(table).getByText("Confirmed")).toBeInTheDocument();
    expect(within(table).getByText("21 Jan 2027 · 09:00")).toBeInTheDocument();

    const historyButton = within(table).getByRole("button", {
      name: /Open committee and appointment history/,
    });
    expect(historyButton).toHaveAttribute("title", "Open history");
    expect(
      historyButton.querySelector('svg[data-icon="history"]'),
    ).not.toBeNull();
    const thesisLink = within(table).getByRole("link", {
      name: "Open thesis for Reliable systems in industrial environments",
    });
    expect(thesisLink).toHaveAttribute("title", "Open thesis");
    expect(
      thesisLink.querySelector('svg[data-icon="thesis"]'),
    ).not.toBeNull();
    fireEvent.click(historyButton);

    const drawer = await screen.findByRole("dialog");
    expect(
      await within(drawer).findByText("Committee history"),
    ).toBeInTheDocument();
    expect(
      within(drawer).getByText("Defence appointment history"),
    ).toBeInTheDocument();
    expect(within(drawer).getByText("Member replacement")).toBeInTheDocument();
    expect(within(drawer).getByText("Marta Puig → Núria Costa")).toBeInTheDocument();
    expect(within(drawer).getByText("Documented committee issue.")).toBeInTheDocument();
  });

  it("uses the specific committee and defence panel label in Catalan", async () => {
    const session = sessionFor(["VICEDEAN", "TEACHER"]);
    const catalanSession = {
      ...session,
      user: { ...session.user, locale: "ca" as const },
    };
    installFetchMock(
      appRoutes(catalanSession, [
        route("GET", "/api/v1/tfe-overview/committee-defence", () =>
          jsonResponse(overview),
        ),
      ]),
    );

    renderRoute("/committee-defence");

    const panel = await screen.findByRole("region", {
      name: "Tribunals i defenses",
    });
    expect(within(panel).getByText("Tribunals i defenses")).toHaveAttribute(
      "id",
      "committee-defence-title",
    );
    expect(within(panel).queryByText("Supervisió")).not.toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Principal" });
    expect(within(nav).getByText("Supervisió")).toBeInTheDocument();
  });

  it("allows a degree coordinator to open the overview", async () => {
    installFetchMock(
      appRoutes(sessionFor(["DEGREE_COORDINATOR", "TEACHER"]), [
        route("GET", "/api/v1/tfe-overview/committee-defence", () =>
          jsonResponse(overview),
        ),
      ]),
    );

    renderRoute("/committee-defence");

    expect(await screen.findByText("Reliable systems in industrial environments")).toBeInTheDocument();
  });

  it("hides the page from unrelated teachers", async () => {
    installFetchMock(appRoutes(sessionFor(["TEACHER"])));

    renderRoute("/committee-defence");

    expect(
      await screen.findByRole("heading", {
        name: "Not available for this account",
      }),
    ).toBeInTheDocument();
  });
  it("appends more committee-defence rows with a load more control", async () => {
    const offsets: number[] = [];
    const limits: number[] = [];
    const secondRow = {
      ...row,
      thesis_id: "thesis-2",
      title: "Second enrolled thesis",
      student_name: "Bea Student",
      student_short_name: "B. Student",
    };
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        route("GET", "/api/v1/tfe-overview/committee-defence", (request) => {
          const params = new URL(request.url).searchParams;
          const offset = Number(params.get("offset") ?? 0);
          offsets.push(offset);
          limits.push(Number(params.get("limit") ?? 0));
          return jsonResponse({
            ...overview,
            items: offset === 0 ? [row] : [secondRow],
            total: 2,
            limit: 50,
            offset,
          });
        }),
      ]),
    );
    renderRoute("/committee-defence");

    expect(
      await screen.findByText("Reliable systems in industrial environments"),
    ).toBeInTheDocument();
    expect(screen.getByText("Showing 1 of 2")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Load more" }));
    expect(
      await screen.findByText("Second enrolled thesis"),
    ).toBeInTheDocument();
    await waitFor(() => expect(offsets).toContain(1));
    expect(limits.every((limit) => limit === 50)).toBe(true);
    expect(screen.getByText("Showing 2 of 2")).toBeInTheDocument();
  });

});
