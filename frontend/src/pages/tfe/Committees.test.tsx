import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../../test/api";
import { makeSession, makeUserForRole } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";

const runSummary = {
  id: "run-1",
  call_id: "call-1",
  term_id: "term-1",
  scope: "CALL",
  trigger: "MAIN",
  status: "COMPLETED",
  policy_version: "committee-policy-v1",
  target_count: 1,
  assigned_count: 1,
  reused_count: 0,
  diagnostic_count: 0,
  requested_by_user_id: null,
  started_at: "2026-11-25T09:00:00Z",
  completed_at: "2026-11-25T09:00:02Z",
  version: 1,
  created_at: "2026-11-25T09:00:00Z",
  updated_at: "2026-11-25T09:00:02Z",
};

const committeeSummary = {
  id: "committee-1",
  run_id: "run-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_id: "student-1",
  student_name: "Ada Student",
  term_id: "term-1",
  call_id: "call-1",
  status: "ACTIVE",
  policy_version: "committee-policy-v1",
  reused_from_committee_id: null,
  superseded_by_id: null,
  member_count: 3,
  members: [
    {
      id: "member-1",
      teacher_id: "teacher-1",
      display_name: "Tina Teacher",
      role: "PRESIDENT",
    },
    {
      id: "member-2",
      teacher_id: "teacher-2",
      display_name: "Terry Teacher",
      role: "FIRST_VOCAL",
    },
    {
      id: "member-3",
      teacher_id: "teacher-3",
      display_name: "Tara Teacher",
      role: "SECOND_VOCAL",
    },
  ],
  version: 1,
  created_at: "2026-11-25T09:00:02Z",
  updated_at: "2026-11-25T09:00:02Z",
};

const committeeDetail = {
  id: "committee-1",
  run_id: "run-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  term_id: "term-1",
  call_id: "call-1",
  status: "ACTIVE",
  policy_version: "committee-policy-v1",
  reused_from_committee_id: null,
  superseded_by_id: null,
  members: committeeSummary.members.map((member) => ({
    ...member,
    committee_id: "committee-1",
    full_time_snapshot: true,
    area_ids: ["area-1"],
    degree_ids: ["degree-1"],
    service_count: 1,
    weighted_load: "0.500000",
    rule_trace: { full_time: true, degree: true, main_area: true },
    version: 1,
    created_at: "2026-11-25T09:00:02Z",
    updated_at: "2026-11-25T09:00:02Z",
  })),
  version: 1,
  created_at: "2026-11-25T09:00:02Z",
  updated_at: "2026-11-25T09:00:02Z",
};

const runDetail = {
  ...runSummary,
  parameters: {},
  diagnostics: [],
  committees: [committeeDetail],
  scope_limited: false,
};

function clerkSession() {
  return makeSession(
    makeUserForRole("CLERK_ADMIN", {
      id: "user-clerkadmin",
      email: "clerkadmin@example.com",
      display_name: "Clerk Admin",
      mfa_enabled: true,
      mfa_required: true,
    }),
  );
}

function coordinatorSession() {
  return makeSession(
    makeUserForRole("DEGREE_COORDINATOR", {
      id: "user-coordinator",
      email: "coordinator@example.com",
      display_name: "Degree Coordinator",
      mfa_enabled: true,
      mfa_required: true,
    }),
  );
}

function baseRoutes(
  session: ReturnType<typeof clerkSession>,
  extra: ReturnType<typeof route>[] = [],
) {
  return appRoutes(session, [
    ...extra,
    route("GET", "/api/v1/committee-console", () =>
      jsonResponse({
        calls: {
          items: [
            {
              id: "call-1",
              code: "T1-ORD",
              name: "Ordinary call",
              term_id: "term-1",
              status: "ACTIVE",
            },
          ],
        },
        default_call_id: "call-1",
        runs: {
          items: [runSummary],
          total: 1,
          limit: 25,
          offset: 0,
        },
        committees: {
          items: [committeeSummary],
          total: 1,
          limit: 50,
          offset: 0,
        },
      }),
    ),
    route("GET", "/api/v1/committee-calls", () =>
      jsonResponse({
        items: [
          {
            id: "call-1",
            code: "T1-ORD",
            name: "Ordinary call",
            term_id: "term-1",
            status: "ACTIVE",
          },
        ],
      }),
    ),
    route("GET", "/api/v1/defence-calls/call-1/committee-runs", () =>
      jsonResponse({
        items: [runSummary],
        total: 1,
        limit: 25,
        offset: 0,
      }),
    ),
    route("GET", "/api/v1/defence-calls/call-1/committees", () =>
      jsonResponse({
        items: [committeeSummary],
        total: 1,
        limit: 50,
        offset: 0,
      }),
    ),
    route("GET", "/api/v1/committee-runs/run-1", () =>
      jsonResponse(runDetail),
    ),
    route("GET", "/api/v1/committees/committee-1", () =>
      jsonResponse(committeeDetail),
    ),
  ]);
}

describe("committee console", () => {
  beforeEach(() => {
    localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("lists runs and committees and reviews their details", async () => {
    installFetchMock(baseRoutes(clerkSession()));
    renderRoute("/committees");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText(/Tina Teacher/)).toBeInTheDocument();
    const runsHeading = await screen.findByRole("heading", {
      level: 2,
      name: "Committee runs",
    });
    const runsLine = runsHeading.closest(".title-with-count");
    expect(runsLine).not.toBeNull();
    expect(within(runsLine as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    const committeesHeading = screen
      .getAllByRole("heading", { level: 2, name: "Committees" })
      .find((heading) => heading.closest(".title-with-count"));
    expect(committeesHeading).toBeDefined();
    const committeesLine = committeesHeading?.closest(".title-with-count");
    expect(committeesLine).not.toBeNull();
    expect(within(committeesLine as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    expect(
      screen.getByRole("button", { name: "Run committee assignment" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Open thesis for Reliable systems" }),
    ).toHaveAttribute("href", "/theses/thesis-1?from=committees");

    const runRow = screen.getByText("Call").closest("tr");
    expect(runRow).not.toBeNull();
    fireEvent.click(
      within(runRow as HTMLElement).getByRole("button", { name: "Review" }),
    );
    let dialog = await screen.findByRole("dialog");
    expect(
      await within(dialog).findByText("This run has no diagnostics."),
    ).toBeInTheDocument();
    fireEvent.click(
      within(dialog).getAllByRole("button", { name: "Close" })[0],
    );

    const committeeRow = screen.getByText("Reliable systems").closest("tr");
    expect(committeeRow).not.toBeNull();
    fireEvent.click(
      within(committeeRow as HTMLElement).getByRole("button", {
        name: "Review",
      }),
    );
    dialog = await screen.findByRole("dialog");
    expect((await within(dialog).findAllByText("Rule trace")).length).toBe(3);
    expect(
      await within(dialog).findByText(/Tina Teacher/),
    ).toBeInTheDocument();
  });

  it("starts a call-scoped committee run with confirmation", async () => {
    let runBody: unknown = null;
    installFetchMock(
      baseRoutes(clerkSession(), [
        route("POST", "/api/v1/defence-calls/call-1/committee-runs", async (request) => {
          runBody = await request.clone().json();
          return jsonResponse(runDetail, 201);
        }),
        route("GET", "/api/v1/defence-calls/call-1/committee-runs", () =>
          jsonResponse({
            items: [runSummary],
            total: 1,
            limit: 25,
            offset: 0,
          }),
        ),
      ]),
    );
    renderRoute("/committees");

    const runButton = await screen.findByRole("button", {
      name: "Run committee assignment",
    });
    await waitFor(() => expect(runButton).toBeEnabled());
    fireEvent.click(runButton);
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Run committee assignment" }),
    );
    await waitFor(() =>
      expect(runBody).toEqual({ scope: "CALL", trigger: "MAIN" }),
    );
    expect(
      await screen.findByText("Committee run completed."),
    ).toBeInTheDocument();
  });

  it("denies the committee console to a coordinator", async () => {
    installFetchMock(baseRoutes(coordinatorSession()));
    renderRoute("/committees");
    expect(
      await screen.findByRole("heading", {
        name: "Not available for this account",
      }),
    ).toBeInTheDocument();
  });
  it("does not expose the console to teachers", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(appRoutes(session));
    renderRoute("/committees");
    expect(
      await screen.findByText("Not available for this account"),
    ).toBeInTheDocument();
  });
  it("pages committee runs and committees on the server", async () => {
    const runCalls: URLSearchParams[] = [];
    const committeeCalls: URLSearchParams[] = [];
    installFetchMock(
      baseRoutes(clerkSession(), [
        route("GET", "/api/v1/committee-console", () =>
          jsonResponse({
            calls: {
              items: [
                {
                  id: "call-1",
                  code: "T1-ORD",
                  name: "Ordinary call",
                  term_id: "term-1",
                  status: "ACTIVE",
                },
              ],
            },
            default_call_id: "call-1",
            runs: {
              items: [runSummary],
              total: 26,
              limit: 25,
              offset: 0,
            },
            committees: {
              items: [committeeSummary],
              total: 51,
              limit: 50,
              offset: 0,
            },
          }),
        ),
        route(
          "GET",
          "/api/v1/defence-calls/call-1/committee-runs",
          (request) => {
            const params = new URL(request.url).searchParams;
            runCalls.push(params);
            const offset = Number(params.get("offset") ?? 0);
            return jsonResponse({
              items:
                offset === 0
                  ? [runSummary]
                  : [{ ...runSummary, id: "run-2", status: "FAILED" }],
              total: 26,
              limit: 25,
              offset,
            });
          },
        ),
        route("GET", "/api/v1/defence-calls/call-1/committees", (request) => {
          const params = new URL(request.url).searchParams;
          committeeCalls.push(params);
          const offset = Number(params.get("offset") ?? 0);
          return jsonResponse({
            items:
              offset === 0
                ? [committeeSummary]
                : [
                    {
                      ...committeeSummary,
                      id: "committee-2",
                      thesis_id: "thesis-2",
                      thesis_title: "Second thesis",
                      student_name: "Bea Student",
                    },
                  ],
            total: 51,
            limit: 50,
            offset,
          });
        }),
      ]),
    );
    renderRoute("/committees");

    expect(await screen.findByText("1–25 of 26")).toBeInTheDocument();
    expect(await screen.findByText("1–50 of 51")).toBeInTheDocument();
    const nextButtons = screen.getAllByRole("button", { name: "Next" });
    fireEvent.click(nextButtons[1]);
    await waitFor(() =>
      expect(committeeCalls.at(-1)?.get("offset")).toBe("50"),
    );
    expect(await screen.findByText("51–51 of 51")).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole("button", { name: "Next" })[0]);
    await waitFor(() => expect(runCalls.at(-1)?.get("offset")).toBe("25"));
    expect(await screen.findByText("26–26 of 26")).toBeInTheDocument();
  });

});
